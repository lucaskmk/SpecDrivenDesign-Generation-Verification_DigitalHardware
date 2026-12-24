#!/usr/bin/env python3
"""Cliente unico de LLM: Ollama (local) e OpenRouter (externo).

Os provedores sao intercambiaveis por configuracao, so com a biblioteca
padrao, e cada chamada devolve tokens e duracao para o registro da sessao.

Os dois clientes tem a mesma forma -- `conversar(mensagens, schema=None)`
devolve uma `Resposta` -- e o agente nao sabe qual deles esta usando. As
diferencas ficam aqui dentro:

  * `ClienteOllama` fala a API NATIVA (`/api/chat`), e nao a compativel com
    OpenAI, por dois motivos: so a nativa aceita `options.num_ctx` (o padrao
    do Ollama e pequeno demais para contrato + arquivo + diagnostico), e so
    ela restringe a saida a um JSON Schema (`format`), o que faz um modelo
    local de 7B devolver JSON valido sempre. A resposta vem em streaming,
    para a tela nao ficar muda durante minutos.

    O servidor do Ollama 0.32.1 ENCERRA o streaming, sem `done` e sem erro,
    quando o modelo repete o mesmo token por muito tempo -- visto de verdade
    num literal VHDL de 32 bits, "000...0001", em que cada `0` e um token
    (numa execucao real). A regra no prompt nao evita isso: o modelo de 14B a ignora.
    Por isso um corte com texto ja recebido e RETOMADO: o pedido e reenviado
    com o texto parcial como inicio da resposta do assistente, e o modelo
    continua exatamente de onde parou (conferido: a emenda sai sem costura).
    O numero de cortes vai na `Resposta`, para a sessao registrar.
  * `ClienteOpenAI` fala Chat Completions (`/chat/completions`) -- o formato
    do OpenRouter e de qualquer servidor compativel, incluindo o vLLM. No
    vLLM o provedor e local: a chave e opcional (quando ausente, o header
    `Authorization` nao e enviado) e o `X-Title` e omitido, porque nao ha
    rotulador externo por atraz. O schema, quando pedido, vai no texto do
    prompt pelo agente; aqui ele nao e enviado, porque nem todo modelo
    roteado pelo OpenRouter aceita `response_format`.

Nenhuma dependência: só `urllib`. Isso substitui
o SDK `openrouter` no gerador.
"""

from __future__ import annotations

import json
import re
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterator

__all__ = [
    "ErroLLM",
    "Resposta",
    "ClienteOllama",
    "ClienteOpenAI",
    "ClienteAzure",
    "ClienteGemini",
    "ClienteBedrock",
    "ClienteClaudeCode",
    "extrair_json",
    "extrair_vhdl",
    "extrair_python",
]

Mensagens = list[dict[str, str]]
Progresso = Callable[[int], None]


class ErroLLM(RuntimeError):
    """A chamada ao modelo falhou, ou a resposta nao tem o formato pedido."""


@dataclass(frozen=True)
class Resposta:
    """Uma resposta do modelo, com o que for medido pelo provedor."""

    texto: str
    provedor: str
    modelo: str
    tokens_entrada: int | None
    tokens_saida: int | None
    segundos: float
    cortes: int = 0          # vezes que o servidor encerrou o streaming e ele foi retomado
    motivo_finalizacao: str | None = None  # ex.: "stop" ou "length" (vLLM/OpenAI)
    repeticoes_rede: int = 0  # pedidos HTTP repetidos por falha transitoria antes desta resposta
    tokens_raciocinio: int | None = None  # reasoning_tokens / thoughtsTokenCount, quando informado


# --------------------------------------------------------------------------
# HTTP
# --------------------------------------------------------------------------

def _mensagem_de_erro(e: urllib.error.HTTPError) -> str:
    """O motivo que o SERVIDOR deu, nao so o codigo HTTP."""
    try:
        corpo = e.read().decode("utf-8", errors="replace")
    except Exception:                                      # noqa: BLE001
        corpo = ""
    finally:
        e.close()
    try:
        dados = json.loads(corpo)
        erro = dados.get("error", dados)
        if isinstance(erro, dict):
            erro = erro.get("message") or json.dumps(erro, ensure_ascii=False)
        return f"HTTP {e.code}: {erro}"
    except (ValueError, AttributeError):
        return f"HTTP {e.code}: {corpo.strip()[:300] or e.reason}"


def _requisicao(url: str, corpo: dict, headers: dict[str, str] | None) -> urllib.request.Request:
    dados = json.dumps(corpo).encode("utf-8")
    cabecalhos = {"Content-Type": "application/json"}
    cabecalhos.update(headers or {})
    return urllib.request.Request(url, data=dados, headers=cabecalhos, method="POST")


# Falhas HTTP que costumam passar sozinhas: pedido expirado, limite de taxa e
# erro do servidor (o OpenRouter devolve 502/503 quando o provedor de tras cai).
_HTTP_TRANSITORIOS = frozenset({408, 425, 429, 500, 502, 503, 504})
_ESPERA_MAXIMA_S = 30.0


def _espera_pedida(e: urllib.error.HTTPError) -> float | None:
    """Segundos pedidos pelo servidor em `Retry-After`, se vieram como numero."""
    try:
        return float(e.headers.get("Retry-After", ""))
    except (TypeError, ValueError, AttributeError):
        return None


def post_json(url: str, corpo: dict, *, headers: dict[str, str] | None = None,
              timeout: float = 60.0, tentativas: int = 3, base_s: float = 2.0,
              pausar: Callable[[float], None] | None = None,
              repeticoes: list[str] | None = None) -> dict:
    """POST com corpo JSON, resposta JSON.

    Falha transitoria (HTTP 408/425/429/5xx, conexao recusada ou interrompida)
    e repetida ate `tentativas` vezes, esperando `base_s`, `2*base_s`, ... ou o
    `Retry-After` do servidor, no maximo 30 s. Erro definitivo (chave recusada,
    pedido invalido, resposta que nao e JSON) e uma chamada so. O estouro do
    `timeout` tambem nao e repetido: o pedido pode ja ter sido cobrado.
    Cada repeticao acrescenta o erro que a causou a `repeticoes`, quando dada
    (a telemetria conta essas repeticoes por fase).
    """
    total = max(1, tentativas)
    for numero in range(1, total + 1):
        pedida = None
        try:
            with urllib.request.urlopen(_requisicao(url, corpo, headers),
                                        timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            pedida = _espera_pedida(e)
            erro, transitorio = (ErroLLM(f"{url}: {_mensagem_de_erro(e)}"),
                                 e.code in _HTTP_TRANSITORIOS)
        except urllib.error.URLError as e:
            erro, transitorio = ErroLLM(f"{url}: sem conexao ({e.reason})"), True
        except TimeoutError as e:
            erro, transitorio = ErroLLM(f"{url}: {e}"), False
        except OSError as e:
            erro, transitorio = ErroLLM(f"{url}: {e}"), True
        except ValueError as e:
            raise ErroLLM(f"{url}: resposta nao e JSON ({e})") from None
        if not transitorio:
            raise erro from None
        if numero == total:
            raise ErroLLM(f"{erro} (depois de {numero} tentativa"
                          f"{'s' if numero > 1 else ''})") from None
        if repeticoes is not None:
            repeticoes.append(str(erro))
        # `time.sleep` e resolvido na hora da espera (e nao como valor padrao do
        # parametro) para que um teste possa substitui-lo.
        (pausar or time.sleep)(min(_ESPERA_MAXIMA_S,
                                   pedida if pedida is not None
                                   else base_s * 2 ** (numero - 1)))
    raise AssertionError("inalcancavel")                     # pragma: no cover


def post_linhas_json(url: str, corpo: dict, *, timeout: float = 60.0) -> Iterator[dict]:
    """POST cuja resposta e JSON Lines (o streaming do Ollama)."""
    try:
        with urllib.request.urlopen(_requisicao(url, corpo, None),
                                    timeout=timeout) as r:
            for bruta in r:
                linha = bruta.decode("utf-8").strip()
                if linha:
                    yield json.loads(linha)
    except urllib.error.HTTPError as e:
        raise ErroLLM(f"{url}: {_mensagem_de_erro(e)}") from None
    except urllib.error.URLError as e:
        raise ErroLLM(f"{url}: sem conexao ({e.reason})") from None
    except (TimeoutError, OSError) as e:
        raise ErroLLM(f"{url}: {e}") from None
    except ValueError as e:
        raise ErroLLM(f"{url}: linha de resposta nao e JSON ({e})") from None


# --------------------------------------------------------------------------
# clientes
# --------------------------------------------------------------------------

class ClienteOllama:
    """Modelo local servido pelo Ollama."""

    provedor = "ollama"

    def __init__(self, base: str, modelo: str, *, num_ctx: int = 16384,
                 temperatura: float = 0.2, timeout: float = 900.0,
                 ao_progredir: Progresso | None = None,
                 max_cortes: int = 8) -> None:
        self.base = base.rstrip("/")
        self.modelo = modelo
        self.num_ctx = num_ctx
        self.temperatura = temperatura
        self.timeout = timeout
        self.ao_progredir = ao_progredir
        self.max_cortes = max_cortes

    def _um_trecho(self, corpo: dict, ja_recebido: int) -> tuple[str, dict, int]:
        """Um streaming: (texto, evento final ou {} se cortado, linhas recebidas)."""
        partes: list[str] = []
        final: dict = {}
        linhas = 0
        for evento in post_linhas_json(f"{self.base}/api/chat", corpo,
                                       timeout=self.timeout):
            if evento.get("error"):
                raise ErroLLM(f"ollama ({self.modelo}): {evento['error']}")
            linhas += 1
            pedaco = (evento.get("message") or {}).get("content") or ""
            if pedaco:
                partes.append(pedaco)
                ja_recebido += len(pedaco)
                if self.ao_progredir:
                    self.ao_progredir(ja_recebido)
            if evento.get("done"):
                final = evento
        return "".join(partes), final, linhas

    def conversar(self, mensagens: Mensagens, *, schema: dict | None = None,
                   temperatura: float | None = None) -> Resposta:
        corpo: dict[str, Any] = {
            "model": self.modelo,
            "messages": list(mensagens),
            "stream": True,
            "options": {"num_ctx": self.num_ctx,
                        "temperature": self.temperatura if temperatura is None
                        else temperatura},
        }
        if schema is not None:
            corpo["format"] = schema
        inicio = time.monotonic()
        texto = ""
        cortes = 0
        tokens_cortados = 0      # cada linha do streaming e um token gerado
        while True:
            pedaco, final, linhas = self._um_trecho(corpo, len(texto))
            texto += pedaco
            if final:
                break
            # cortado pelo servidor (ver a docstring do modulo): retoma
            if not pedaco:
                raise ErroLLM(f"ollama ({self.modelo}): o servidor encerrou a resposta "
                              f"sem `done` e sem texto novo.")
            cortes += 1
            tokens_cortados += linhas
            if cortes > self.max_cortes:
                raise ErroLLM(f"ollama ({self.modelo}): a resposta foi cortada pelo "
                              f"servidor {cortes} vezes seguidas (texto repetitivo?).")
            corpo = dict(corpo, messages=list(mensagens) +
                         [{"role": "assistant", "content": texto}])
        saida = final.get("eval_count")
        return Resposta(
            texto=texto,
            provedor=self.provedor,
            modelo=self.modelo,
            tokens_entrada=final.get("prompt_eval_count"),
            tokens_saida=None if saida is None else saida + tokens_cortados,
            segundos=round(time.monotonic() - inicio, 2),
            cortes=cortes,
            motivo_finalizacao=final.get("done_reason"),
        )


class ClienteOpenAI:
    """Modelo por Chat Completions -- OpenRouter ou vLLM, conforme a chave."""

    provedor = "openrouter"

    def __init__(self, base_url: str, chave: str | None, modelo: str, *,
                 provedor: str = "openrouter",
                 temperatura: float = 0.2, timeout: float = 900.0,
                 reasoning_effort: str | None = None) -> None:
        self.base_url = base_url.rstrip("/")
        self.chave = chave
        self.modelo = modelo
        self.provedor = provedor
        self.temperatura = temperatura
        self.timeout = timeout
        self.reasoning_effort = reasoning_effort

    # Ganchos que `ClienteAzure` sobrescreve; aqui ficam o OpenRouter e o vLLM.
    def _url(self) -> str:
        return f"{self.base_url}/chat/completions"

    def _cabecalhos(self) -> dict[str, str]:
        headers: dict[str, str] = {}
        if self.chave:
            headers["Authorization"] = f"Bearer {self.chave}"
            # identificacao opcional pedida pelo OpenRouter
            headers["X-Title"] = "rvgen"
        else:
            # provedor local (vLLM): nao ha chave, nem rotulador externo
            if self.provedor == "openrouter":
                raise ErroLLM(
                    "OPENROUTER_API_KEY nao definida. Copie .env.example para .env "
                    "e preencha a chave, ou use --provedor ollama ou --provedor vllm."
                )
        return headers

    def _corpo(self, mensagens: Mensagens, temperatura: float | None) -> dict:
        corpo: dict[str, Any] = {
            "model": self.modelo, "messages": mensagens,
            "temperature": self.temperatura if temperatura is None else temperatura}
        if self.reasoning_effort:
            corpo["reasoning_effort"] = self.reasoning_effort
        return corpo

    def conversar(self, mensagens: Mensagens, *, schema: dict | None = None,
                   temperatura: float | None = None) -> Resposta:
        del schema  # ver a docstring do modulo: vai no prompt, nao na API
        headers = self._cabecalhos()
        corpo = self._corpo(mensagens, temperatura)
        inicio = time.monotonic()
        repeticoes: list[str] = []
        dados = post_json(self._url(), corpo,
                          headers=headers, timeout=self.timeout, repeticoes=repeticoes)
        if dados.get("error"):
            erro = dados["error"]
            raise ErroLLM(f"{self.provedor} ({self.modelo}): "
                          f"{erro.get('message') if isinstance(erro, dict) else erro}")
        try:
            escolha = dados["choices"][0]
            texto = escolha["message"]["content"] or ""
        except (KeyError, IndexError, TypeError):
            raise ErroLLM(f"{self.provedor} ({self.modelo}): resposta sem "
                          f"choices[0].message.content") from None
        uso = dados.get("usage") or {}
        detalhes_saida = uso.get("completion_tokens_details") or {}
        return Resposta(
            texto=texto,
            provedor=self.provedor,
            modelo=dados.get("model") or self.modelo,
            tokens_entrada=uso.get("prompt_tokens"),
            tokens_saida=uso.get("completion_tokens"),
            segundos=round(time.monotonic() - inicio, 2),
            motivo_finalizacao=escolha.get("finish_reason"),
            repeticoes_rede=len(repeticoes),
            tokens_raciocinio=(detalhes_saida.get("reasoning_tokens")
                               if isinstance(detalhes_saida, dict) else None),
        )


class ClienteAzure(ClienteOpenAI):
    """Deployment do Azure OpenAI atras do APIM (ex.: gpt-6-luna).

    Mesmo Chat Completions, com quatro diferencas: a URL carrega o nome do
    deployment e `api-version`; a chave vai no header `api-key`; o limite de
    saida e `max_completion_tokens`; e modelos de raciocinio so aceitam a
    temperatura padrao, entao ela so e enviada quando `enviar_temperatura`.
    """

    def __init__(self, endpoint: str, chave: str | None, deployment: str,
                 api_version: str, *, temperatura: float = 0.2,
                 timeout: float = 900.0, enviar_temperatura: bool = False,
                 max_completion_tokens: int | None = None) -> None:
        super().__init__(endpoint, chave, deployment, provedor="azure",
                         temperatura=temperatura, timeout=timeout)
        self.api_version = api_version
        self.enviar_temperatura = enviar_temperatura
        self.max_completion_tokens = max_completion_tokens

    def _url(self) -> str:
        return (f"{self.base_url}/openai/deployments/{self.modelo}"
                f"/chat/completions?api-version={self.api_version}")

    def _cabecalhos(self) -> dict[str, str]:
        if not self.chave:
            raise ErroLLM("LUNA6_API_KEY nao definida (.env ou ambiente).")
        return {"api-key": self.chave}

    def _corpo(self, mensagens: Mensagens, temperatura: float | None) -> dict:
        corpo: dict[str, Any] = {"messages": mensagens}
        if self.enviar_temperatura:
            corpo["temperature"] = self.temperatura if temperatura is None else temperatura
        if self.max_completion_tokens:
            corpo["max_completion_tokens"] = self.max_completion_tokens
        return corpo


class ClienteGemini:
    """Cliente REST da Gemini API, sem depender do SDK Google.

    A API usa ``generateContent`` e ``x-goog-api-key``; mensagens ``system``
    tornam-se ``systemInstruction`` e mensagens do assistente usam o papel
    ``model``. Ver https://ai.google.dev/api/generate-content.
    """

    provedor = "google"

    def __init__(self, chave: str | None, modelo: str, *,
                 base_url: str = "https://generativelanguage.googleapis.com/v1beta",
                 temperatura: float = 0.2, timeout: float = 900.0) -> None:
        self.chave, self.modelo = chave, modelo.removeprefix("models/")
        self.base_url, self.temperatura, self.timeout = base_url.rstrip("/"), temperatura, timeout

    def conversar(self, mensagens: Mensagens, *, schema: dict | None = None,
                   temperatura: float | None = None) -> Resposta:
        if not self.chave:
            raise ErroLLM("GEMINI_API_KEY nao definida (.env ou ambiente).")
        sistema = "\n\n".join(m["content"] for m in mensagens if m["role"] == "system")
        conteudos = [{"role": "model" if m["role"] == "assistant" else "user",
                      "parts": [{"text": m["content"]}]}
                     for m in mensagens if m["role"] != "system"]
        corpo: dict[str, Any] = {"contents": conteudos,
                                 "generationConfig": {"temperature": self.temperatura if temperatura is None else temperatura}}
        if sistema:
            corpo["systemInstruction"] = {"parts": [{"text": sistema}]}
        if schema is not None:
            corpo["generationConfig"].update({"responseMimeType": "application/json",
                                                "responseJsonSchema": schema})
        inicio = time.monotonic()
        repeticoes: list[str] = []
        dados = post_json(f"{self.base_url}/models/{self.modelo}:generateContent", corpo,
                          headers={"x-goog-api-key": self.chave}, timeout=self.timeout,
                          repeticoes=repeticoes)
        try:
            candidato = dados["candidates"][0]
            texto = "".join(p.get("text", "") for p in candidato["content"]["parts"])
        except (KeyError, IndexError, TypeError):
            raise ErroLLM(f"google ({self.modelo}): resposta sem candidates[0].content.parts") from None
        uso = dados.get("usageMetadata") or {}
        return Resposta(texto=texto, provedor=self.provedor, modelo=self.modelo,
                        tokens_entrada=uso.get("promptTokenCount"), tokens_saida=uso.get("candidatesTokenCount"),
                        segundos=round(time.monotonic() - inicio, 2), motivo_finalizacao=candidato.get("finishReason"),
                        repeticoes_rede=len(repeticoes),
                        tokens_raciocinio=uso.get("thoughtsTokenCount"))


class ClienteBedrock:
    """Modelo via AWS Bedrock Converse API (Claude, DeepSeek, Llama, Nova, etc.).

    Usa as credenciais padrao da cadeia do boto3 (variaveis AWS_ACCESS_KEY_ID /
    AWS_SECRET_ACCESS_KEY / AWS_SESSION_TOKEN, AWS_PROFILE ou IAM role).
    """

    provedor = "bedrock"

    def __init__(self, modelo: str, *, region: str = "us-east-1",
                 temperatura: float = 0.2, timeout: float = 900.0,
                 max_tokens: int = 16384, tentativas: int = 3) -> None:
        self.modelo = modelo
        self.region = region
        self.temperatura = temperatura
        self.timeout = timeout
        self.max_tokens = max_tokens
        self.tentativas = max(1, tentativas)
        self._client: Any = None

    def _get_client(self) -> Any:
        if self._client is None:
            try:
                import boto3
                from botocore.config import Config as BotoConfig
            except ImportError as e:
                raise ErroLLM(
                    "boto3 nao esta instalado neste ambiente. "
                    "Instale com `.venv/bin/python -m pip install boto3`."
                ) from e
            cfg = BotoConfig(
                read_timeout=self.timeout,
                connect_timeout=30,
                retries={"max_attempts": self.tentativas, "mode": "standard"},
            )
            self._client = boto3.client("bedrock-runtime", region_name=self.region, config=cfg)
        return self._client

    def conversar(self, mensagens: Mensagens, *, schema: dict | None = None,
                   temperatura: float | None = None) -> Resposta:
        del schema  # vai no prompt pelo agente
        sistema: list[dict[str, str]] = []
        conversa: list[dict[str, Any]] = []
        for m in mensagens:
            role = m.get("role", "user")
            content = m.get("content", "")
            if role == "system":
                sistema.append({"text": content})
            else:
                b_role = "assistant" if role == "assistant" else "user"
                conversa.append({"role": b_role, "content": [{"text": content}]})
        if not conversa:
            conversa.append({"role": "user", "content": [{"text": ""}]})

        inference_cfg: dict[str, Any] = {"maxTokens": self.max_tokens}
        # Reasoning models (e.g. gpt-6-luna, gpt-6.1-terra) reject the temperature parameter.
        modelo_l = self.modelo.lower()
        if not any(k in modelo_l for k in ("luna", "terra", "sol", "astra")):
            inference_cfg["temperature"] = self.temperatura if temperatura is None else temperatura
        kwargs: dict[str, Any] = {
            "modelId": self.modelo,
            "messages": conversa,
            "inferenceConfig": inference_cfg,
        }
        if sistema:
            kwargs["system"] = sistema

        inicio = time.monotonic()
        client = self._get_client()
        try:
            dados = client.converse(**kwargs)
        except Exception as e:  # noqa: BLE001
            raise ErroLLM(f"bedrock ({self.modelo}): {e}") from e

        try:
            blocos = dados["output"]["message"]["content"]
            texto = "".join(b.get("text", "") for b in blocos if isinstance(b, dict))
        except (KeyError, TypeError):
            raise ErroLLM(f"bedrock ({self.modelo}): resposta sem output.message.content") from None

        uso = dados.get("usage") or {}
        in_tok = uso.get("inputTokens")
        cache_r = uso.get("cacheReadInputTokens") or 0
        cache_w = uso.get("cacheWriteInputTokens") or 0
        tokens_entrada = (in_tok + cache_r + cache_w) if in_tok is not None else None
        return Resposta(
            texto=texto,
            provedor=self.provedor,
            modelo=self.modelo,
            tokens_entrada=tokens_entrada,
            tokens_saida=uso.get("outputTokens"),
            segundos=round(time.monotonic() - inicio, 2),
            motivo_finalizacao=dados.get("stopReason"),
        )


class ClienteClaudeCode:
    """Claude pelo Claude Code sem interface (`claude -p`), com o login da maquina.

    Roda sem ferramentas e sem personalizacao (CLAUDE.md, skills, hooks, MCP),
    numa pasta vazia: o modelo so responde texto, como nos outros provedores.
    O Claude Code ainda acrescenta cerca de 1 mil tokens de contexto proprio.
    Ele nao aceita temperatura nem turnos `assistant` prontos: a conversa com
    mais de um turno vai num texto so, com o papel de cada turno marcado.
    """

    provedor = "claude-code"

    def __init__(self, modelo: str, *, binario: str = "claude", effort: str = "medium",
                 timeout: float = 900.0) -> None:
        self.modelo = modelo
        self.binario = binario
        self.effort = effort
        self.timeout = timeout

    def _caminho(self, arquivo: Path) -> str:
        """No WSL, o claude.exe so entende caminho do Windows."""
        if arquivo.as_posix().startswith("/") and self.binario.lower().endswith(".exe"):
            return subprocess.run(["wslpath", "-w", str(arquivo)], check=True,
                                  capture_output=True, text=True).stdout.strip()
        return str(arquivo)

    def conversar(self, mensagens: Mensagens, *, schema: dict | None = None,
                  temperatura: float | None = None) -> Resposta:
        del schema, temperatura  # o schema vai no prompt pelo agente
        sistema = "\n\n".join(m["content"] for m in mensagens if m["role"] == "system")
        turnos = [m for m in mensagens if m["role"] != "system"]
        pedido = (turnos[0]["content"] if len(turnos) == 1 else
                  "\n\n".join(f'<turn role="{m["role"]}">\n{m["content"]}\n</turn>' for m in turnos)
                  + "\n\nReply to the last user turn.")
        inicio = time.monotonic()
        try:
            with tempfile.TemporaryDirectory() as pasta:
                comando = [self.binario, "-p", "--safe-mode", "--model", self.modelo,
                           "--effort", self.effort, "--tools", "", "--strict-mcp-config",
                           "--disable-slash-commands", "--no-session-persistence",
                           "--output-format", "json"]
                if sistema:
                    arquivo = Path(pasta) / "sistema.txt"
                    arquivo.write_text(sistema, encoding="utf-8")
                    comando += ["--system-prompt-file", self._caminho(arquivo)]
                saida = subprocess.run(comando, input=pedido, capture_output=True, cwd=pasta,
                                       encoding="utf-8", errors="replace", timeout=self.timeout)
        except (OSError, subprocess.SubprocessError) as e:
            raise ErroLLM(f"claude-code ({self.modelo}): {e}") from None
        try:
            dados = json.loads(saida.stdout)
        except ValueError:
            raise ErroLLM(f"claude-code ({self.modelo}): saida nao e JSON "
                          f"({(saida.stderr or saida.stdout).strip()[:300]})") from None
        if dados.get("is_error") or not isinstance(dados.get("result"), str):
            raise ErroLLM(f"claude-code ({self.modelo}): "
                          f"{dados.get('result') or dados.get('subtype')}")
        uso = dados.get("usage") or {}
        # Sem ferramentas, mais de um turno quer dizer que a resposta bateu no limite de
        # saida e o Claude Code pediu a continuacao: `result` traz so o ultimo pedaco.
        cortada = dados.get("stop_reason") == "max_tokens" or (dados.get("num_turns") or 1) > 1
        return Resposta(
            texto=dados["result"],
            provedor=self.provedor,
            # quem respondeu de verdade, para uma troca de modelo aparecer na sessao
            modelo="+".join(dados.get("modelUsage") or {}) or self.modelo,
            tokens_entrada=sum(uso.get(c) or 0 for c in (
                "input_tokens", "cache_creation_input_tokens", "cache_read_input_tokens")),
            tokens_saida=uso.get("output_tokens"),
            segundos=round(time.monotonic() - inicio, 2),
            motivo_finalizacao="length" if cortada else dados.get("stop_reason"),
            tokens_raciocinio=(uso.get("output_tokens_details") or {}).get("thinking_tokens"),
        )


# --------------------------------------------------------------------------
# extracao do que interessa numa resposta
# --------------------------------------------------------------------------

_CERCA_RE = re.compile(r"```[ \t]*([A-Za-z0-9_+-]*)[^\n]*\n(.*?)```", re.DOTALL)


def _json_com_fecho_final(texto: str) -> Any:
    """Carrega JSON e recupera somente um ``}`` externo ausente.

    Alguns servidores de modelo encerram a resposta imediatamente apos a
    ultima lista de um objeto, apesar de sinalizarem ``stop``. A recuperacao e
    propositalmente estreita: nao tenta adivinhar strings, virgulas ou partes
    internas faltantes; aceita apenas ``{... ]`` cuja unica abertura restante
    seja o objeto externo.
    """
    try:
        return json.loads(texto)
    except ValueError:
        pass
    bruto = texto.rstrip()
    if not bruto.endswith("]"):
        raise ErroLLM("JSON invalido")
    pilha: list[str] = []
    em_string = False
    escape = False
    for c in bruto:
        if em_string:
            if escape:
                escape = False
            elif c == "\\":
                escape = True
            elif c == '"':
                em_string = False
        elif c == '"':
            em_string = True
        elif c in "{[":
            pilha.append(c)
        elif c in "}]":
            if not pilha or {"}": "{", "]": "["}[c] != pilha.pop():
                raise ErroLLM("JSON invalido")
    if not em_string and pilha == ["{"]:
        try:
            return json.loads(bruto + "}")
        except ValueError:
            pass
    raise ErroLLM("JSON invalido")


def extrair_json(texto: str) -> Any:
    """O JSON de uma resposta, mesmo com texto ou cerca de codigo em volta."""
    bruto = texto.strip()
    try:
        return _json_com_fecho_final(bruto)
    except ErroLLM:
        pass
    for linguagem, corpo in _CERCA_RE.findall(bruto):
        if linguagem.lower() in ("json", ""):
            try:
                return _json_com_fecho_final(corpo)
            except ErroLLM:
                continue
    inicio, fim = bruto.find("{"), bruto.rfind("}")
    if 0 <= inicio < fim:
        try:
            return _json_com_fecho_final(bruto[inicio:fim + 1])
        except ErroLLM:
            pass
    raise ErroLLM("a resposta do modelo nao contem JSON valido.")


def extrair_vhdl(texto: str) -> str | None:
    """O arquivo VHDL de uma resposta: o maior bloco cercado como vhdl.

    Sem cerca nenhuma, aceita a resposta inteira se ela parecer um arquivo
    VHDL (tem `entity` e `architecture`). Devolve None quando nao ha VHDL.
    """
    blocos = [corpo for linguagem, corpo in _CERCA_RE.findall(texto)
              if linguagem.lower() in ("vhdl", "vhd", "")]
    candidatos = [b for b in blocos if re.search(r"\bentity\b", b, re.IGNORECASE)]
    if candidatos:
        return max(candidatos, key=len).strip() + "\n"
    if "```" not in texto and re.search(r"\bentity\b", texto, re.IGNORECASE) \
            and re.search(r"\barchitecture\b", texto, re.IGNORECASE):
        return texto.strip() + "\n"
    return None


def extrair_python(texto: str) -> str | None:
    """Extrai um testbench Python cercado e que declara ao menos um teste."""
    blocos = [corpo for linguagem, corpo in _CERCA_RE.findall(texto)
              if linguagem.lower() in ("python", "py")]
    candidatos = [b for b in blocos if "@cocotb.test" in b]
    return max(candidatos, key=len).strip() + "\n" if candidatos else None
