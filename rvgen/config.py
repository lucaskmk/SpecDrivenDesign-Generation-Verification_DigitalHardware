#!/usr/bin/env python3
"""Configuracao do gerador: arquivo `.env`, variaveis de ambiente e defaults.

Provedor e modelo sao escolhidos por configuracao, sem mudar codigo. Tudo o
que muda de uma maquina para outra entra por variavel de ambiente, e o
`.env` da raiz (o mesmo da trilha A, ver `.env.example`) so preenche o que
o ambiente ainda nao definiu -- o ambiente sempre vence o arquivo.

    RVGEN_PROVEDOR       ollama | openrouter | vllm | google | azure | bedrock | claude-code
                         (padrao: openrouter se OPENROUTER_API_KEY estiver definida, senao ollama)
    RVGEN_MODELO         nome do modelo                  (padrao: perfil pela VRAM)
    OLLAMA_HOST          endereco do servidor Ollama     (padrao: candidatos)
    OPENROUTER_API_KEY   chave do provedor externo
    SPECHDL_LLM_MODEL    modelo externo padrao           (o mesmo da trilha A)
    RVGEN_VLLM_BASE_URL  base URL do vLLM                (padrao: http://localhost:8000/v1)
    RVGEN_VLLM_API_KEY   chave do vLLM                   (opcional; vLLM nao exige)
    RVGEN_VLLM_REASONING_EFFORT  low | medium | high, mandado como `reasoning_effort`
                         ao vLLM (opcional; sem ela, o padrao do modelo)
    LUNA6_AZURE_ENDPOINT / LUNA6_DEPLOYMENT_NAME / LUNA6_API_VERSION / LUNA6_API_KEY
                         deployment Azure OpenAI (APIM) da Luna, com --provedor azure
    BEDROCK_MODEL_ID     modelId/inference profile do AWS Bedrock (padrao: us.anthropic.claude-sonnet-4-5-20250929-v1:0)
    AWS_REGION           regiao AWS do Bedrock (padrao: us-east-1)
    RVGEN_CLAUDE_BIN     executavel do Claude Code, com --provedor claude-code (padrao: claude);
                         no WSL pode ser o claude.exe do Windows
    RVGEN_CLAUDE_EFFORT  low | medium | high | xhigh | max (padrao: medium)
    GEMINI_API_KEY        chave da Gemini API
    RVGEN_GEMINI_MODEL    modelo Gemini (padrao: gemini-2.5-flash)
    RVGEN_NUM_CTX        janela de contexto no Ollama    (padrao: 16384)
    RVGEN_TIMEOUT        segundos por chamada ao modelo  (padrao: 900)
    RVGEN_EXECUTOR       auto | local | docker           (padrao: auto; final local)
    RVGEN_SPEC_RISCV_TEST executável spec-riscv-test     (padrão: projeto anexo)
    RVGEN_RISCV_TESTS    clone upstream riscv-tests      (padrão: ../riscv-tests)
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import MutableMapping

__all__ = [
    "Config",
    "ErroConfig",
    "carregar_env",
    "ler_config",
    "REPO_ROOT",
    "PROVEDORES",
    "EXECUTORES",
    "OPENROUTER_URL",
    "VLLM_URL_PADRAO",
    "GEMINI_URL",
    "MODELO_EXTERNO_PADRAO",
    "IMAGEM_DOCKER_PADRAO",
]

REPO_ROOT = Path(__file__).resolve().parent.parent

PROVEDORES = ("ollama", "openrouter", "vllm", "google", "azure", "bedrock", "claude-code")
EXECUTORES = ("auto", "local", "docker")

OPENROUTER_URL = "https://openrouter.ai/api/v1"
# vLLM expoe a API Chat Completions em `<host>:8000/v1`; o mesmo formato que o
# OpenRouter, sem chave obrigatoria.
VLLM_URL_PADRAO = "http://localhost:8000/v1"
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta"
# O mesmo default de `.env.example`; e o modelo do experimento
# experimentos/luna6_prof_3 (ver docs/artigo.md, secao 3).
MODELO_EXTERNO_PADRAO = "openai/gpt-6-luna"
IMAGEM_DOCKER_PADRAO = "spechdl-toolchain"


class ErroConfig(ValueError):
    """Valor de configuracao invalido, com o nome da variavel que o trouxe."""


def carregar_env(caminho: Path | None = None,
                 ambiente: MutableMapping[str, str] | None = None) -> list[str]:
    """Le `KEY=VALUE` de um `.env` sem sobrescrever o que ja esta definido.

    Devolve as chaves que o arquivo efetivamente preencheu. Linhas vazias,
    comentarios (`#`) e o prefixo `export ` sao aceitos; aspas simples ou
    duplas em volta do valor sao removidas.
    """
    alvo = os.environ if ambiente is None else ambiente
    arquivo = caminho if caminho is not None else REPO_ROOT / ".env"
    if not arquivo.is_file():
        return []
    carregadas: list[str] = []
    for linha in arquivo.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if not linha or linha.startswith("#") or "=" not in linha:
            continue
        if linha.startswith("export "):
            linha = linha[len("export "):]
        chave, _, valor = linha.partition("=")
        chave = chave.strip()
        valor = valor.strip()
        if len(valor) >= 2 and valor[0] == valor[-1] and valor[0] in "\"'":
            valor = valor[1:-1]
        if chave and chave not in alvo and valor:
            alvo[chave] = valor
            carregadas.append(chave)
    return carregadas


@dataclass(frozen=True)
class Config:
    """A configuracao efetiva de uma execucao do gerador."""

    provedor: str
    modelo: str | None            # None => perfil pela VRAM (ollama) ou padrao externo
    ollama_host: str | None
    openrouter_key: str | None
    openrouter_url: str
    modelo_externo: str
    vllm_url: str
    vllm_key: str | None
    gemini_key: str | None
    gemini_modelo: str
    num_ctx: int
    temperatura: float
    timeout_s: float
    executor: str
    imagem_docker: str
    vllm_reasoning_effort: str | None = None
    azure_endpoint: str | None = None
    azure_deployment: str | None = None
    azure_api_version: str = "2024-12-01-preview"
    azure_key: str | None = None
    bedrock_region: str = "us-east-1"
    bedrock_model: str = "us.anthropic.claude-sonnet-4-5-20250929-v1:0"
    bedrock_max_tokens: int = 16384
    claude_bin: str = "claude"
    claude_effort: str = "medium"


def _int(ambiente: MutableMapping[str, str], nome: str, padrao: int) -> int:
    texto = ambiente.get(nome)
    if not texto:
        return padrao
    try:
        valor = int(texto)
    except ValueError:
        raise ErroConfig(f"{nome}={texto!r} deveria ser um inteiro.") from None
    if valor <= 0:
        raise ErroConfig(f"{nome}={valor} deveria ser positivo.")
    return valor


def _escolha(ambiente: MutableMapping[str, str], nome: str, padrao: str,
             aceitos: tuple[str, ...]) -> str:
    valor = (ambiente.get(nome) or padrao).strip().lower()
    if valor not in aceitos:
        raise ErroConfig(
            f"{nome}={valor!r} nao e reconhecido; valores aceitos: "
            f"{', '.join(aceitos)}."
        )
    return valor


def ler_config(ambiente: MutableMapping[str, str] | None = None,
               *, usar_env_arquivo: bool = True) -> Config:
    """Monta a `Config` a partir do ambiente (e do `.env`, se houver)."""
    amb = os.environ if ambiente is None else ambiente
    if usar_env_arquivo:
        carregar_env(ambiente=amb)
    chave_openrouter = (amb.get("OPENROUTER_API_KEY") or "").strip() or None
    return Config(
        # Com a chave do OpenRouter definida, o padrao e o modelo externo
        # (SPECHDL_LLM_MODEL); sem ela, continua o Ollama local.
        provedor=_escolha(amb, "RVGEN_PROVEDOR",
                          "openrouter" if chave_openrouter else "ollama", PROVEDORES),
        modelo=(amb.get("RVGEN_MODELO") or "").strip() or None,
        ollama_host=(amb.get("OLLAMA_HOST") or "").strip() or None,
        openrouter_key=chave_openrouter,
        openrouter_url=(amb.get("RVGEN_OPENROUTER_URL") or OPENROUTER_URL).rstrip("/"),
        modelo_externo=(amb.get("SPECHDL_LLM_MODEL") or "").strip()
        or MODELO_EXTERNO_PADRAO,
        vllm_url=(amb.get("RVGEN_VLLM_BASE_URL") or VLLM_URL_PADRAO).rstrip("/"),
        vllm_key=(amb.get("RVGEN_VLLM_API_KEY") or "").strip() or None,
        gemini_key=(amb.get("GEMINI_API_KEY") or "").strip() or None,
        gemini_modelo=(amb.get("RVGEN_GEMINI_MODEL") or "gemini-2.5-flash").strip(),
        num_ctx=_int(amb, "RVGEN_NUM_CTX", 16384),
        temperatura=0.2,
        timeout_s=float(_int(amb, "RVGEN_TIMEOUT", 900)),
        executor=_escolha(amb, "RVGEN_EXECUTOR", "auto", EXECUTORES),
        imagem_docker=(amb.get("RVGEN_IMAGEM_DOCKER") or "").strip()
        or IMAGEM_DOCKER_PADRAO,
        vllm_reasoning_effort=(amb.get("RVGEN_VLLM_REASONING_EFFORT") or "").strip().lower()
        or None,
        azure_endpoint=(amb.get("LUNA6_AZURE_ENDPOINT") or "").strip().rstrip("/") or None,
        azure_deployment=(amb.get("LUNA6_DEPLOYMENT_NAME") or "").strip() or None,
        azure_api_version=(amb.get("LUNA6_API_VERSION") or "").strip() or "2024-12-01-preview",
        azure_key=(amb.get("LUNA6_API_KEY") or "").strip() or None,
        bedrock_region=(amb.get("AWS_REGION") or amb.get("AWS_DEFAULT_REGION") or "us-east-1").strip(),
        bedrock_model=(amb.get("BEDROCK_MODEL_ID") or "us.anthropic.claude-sonnet-4-5-20250929-v1:0").strip(),
        bedrock_max_tokens=_int(amb, "BEDROCK_MAX_TOKENS", 16384),
        claude_bin=(amb.get("RVGEN_CLAUDE_BIN") or "claude").strip(),
        claude_effort=_escolha(amb, "RVGEN_CLAUDE_EFFORT", "medium",
                               ("low", "medium", "high", "xhigh", "max")),
    )
