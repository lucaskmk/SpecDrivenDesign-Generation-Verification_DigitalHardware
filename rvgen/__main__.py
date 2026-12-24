#!/usr/bin/env python3
"""Gerador de CPUs RISC-V por agente -- ponto de entrada.

    python -m rvgen preparar              confere Ollama, modelo e executor;
                                          oferece instalar/baixar o que faltar
    python -m rvgen preparar --verificar  so confere, nao muda nada
    python -m rvgen preparar --sim        responde "sim" a toda confirmacao
    python -m rvgen gerar entregas/<nome>
                                          gera, valida e corrige ate o veredito
    python -m rvgen gerar ... --provedor openrouter
                                          o mesmo, com um modelo externo
    python -m rvgen gerar ia_mono ...     so um nome: grava em experimentos/ia_mono
    python -m rvgen comparar              experimentos lado a lado
    python -m rvgen telemetria            chamadas, tokens, tempo e falhas por fase
    python -m rvgen interfaces [cpu...]   codigos combinados entre blocos (sem IA)
    python -m rvgen oraculo-m <cpu...>    as 8 operacoes do M em 256 pares de borda (GHDL)
    python -m rvgen act <cpu...>          ultima camada ACT4 (riscv-arch-test, sem IA)
    python -m rvgen mutacao <cpu> --bloco muldiv
                                          mutation score dos testes gerados (GHDL)

Codigo de saida: 0 quando tudo esta pronto (preparar) ou a CPU atingiu o
objetivo (gerar), 1 com pendencia ou CPU reprovada, 2 com erro de uso, de
configuracao ou de ambiente.
"""

from __future__ import annotations

import argparse
import json
import os
import shlex
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

from . import comparar as cmp
from . import telemetria as tel
from . import interfaces as itf
from . import mutacao as mut
from . import rotulos as rot
from . import contrato as ct
from . import evolucao as evo
from . import executor as ex
from . import ollama as ol
from .agente import (PAPEIS_ORQUESTRADOR, Agente, ErroGeracao, ErroIntegridade,
                     placar_de)
from .config import GEMINI_URL, PROVEDORES, REPO_ROOT, ErroConfig, ler_config
from .llm import ClienteAzure, ClienteBedrock, ClienteClaudeCode, ClienteGemini, ClienteOllama, ClienteOpenAI, ErroLLM

VERDE = "\033[32m"
VERMELHO = "\033[31m"
AMARELO = "\033[33m"
CINZA = "\033[90m"
FIM = "\033[0m"


class Tela:
    """Uma linha por item, no estilo do relatório do validador."""

    def __init__(self, cor: bool) -> None:
        self.cor = cor

    def _c(self, texto: str, tom: str) -> str:
        return f"{tom}{texto}{FIM}" if self.cor else texto

    def ok(self, texto: str) -> None:
        print(f"  {self._c('ok   ', VERDE)}  {texto}", flush=True)

    def falta(self, texto: str, resolver: str | None = None) -> None:
        print(f"  {self._c('FALTA', VERMELHO)}  {texto}", flush=True)
        if resolver:
            print(f"         {self._c('resolver: ' + resolver, CINZA)}", flush=True)

    def info(self, texto: str) -> None:
        print(f"  {self._c('info ', AMARELO)}  {texto}", flush=True)


def _tamanho(n: int) -> str:
    """Bytes na unidade que faz sentido: uma camada de 400 bytes nao e 0.00 GB."""
    if n >= 1e9:
        return f"{n / 1e9:.2f} GB"
    if n >= 1e6:
        return f"{n / 1e6:.1f} MB"
    return f"{max(n, 1) / 1e3:.1f} KB"


def _progresso_download(interativo: bool):
    """Uma linha por etapa do download; no terminal, reescrita no lugar.

    O Ollama anuncia cada camada (`pulling <digest>`) antes de mandar o
    progresso dela, com o MESMO status: por isso a linha so muda quando o
    status muda, e cada camada ocupa uma linha so.
    """
    ultimo: dict = {"status": None, "decil": None}

    def mostrar(status: str, feito: int | None, total: int | None) -> None:
        numeros, decil = "", None
        if feito is not None and total:
            pct = int(100 * feito / total)
            decil = pct // 10
            numeros = f"{pct:3d}%  ({_tamanho(feito)} de {_tamanho(total)})"
        novo = status != ultimo["status"]
        texto = f"         {status[:28]:<28} {numeros}"
        if interativo:
            if novo and ultimo["status"] is not None:
                print()
            print(f"\r{texto:<78}", end="", flush=True)
        elif novo or decil != ultimo["decil"]:
            print(texto.rstrip(), flush=True)
        ultimo["status"], ultimo["decil"] = status, decil
    return mostrar


def _interativo() -> bool:
    """Ha alguem no terminal para responder uma confirmacao?"""
    return sys.stdin is not None and sys.stdin.isatty()


def cmd_preparar(args: argparse.Namespace) -> int:
    try:
        cfg = ler_config()
    except ErroConfig as e:
        print(f"ERRO: {e}", file=sys.stderr)
        return 2
    interativo = _interativo()
    tela = Tela(cor=not args.sem_cor and sys.stdout.isatty())

    def confirmar(pergunta: str) -> bool:
        """Nada e instalado nem baixado sem um sim explicito."""
        if args.verificar:
            return False
        if args.sim:
            return True
        if not interativo:
            tela.info("sem terminal interativo e sem --sim: nada sera instalado")
            return False
        resposta = input(f"         {pergunta} [s/N] ").strip().lower()
        return resposta in ("s", "sim", "y", "yes")

    modo = "so verificacao, nada sera alterado" if args.verificar else \
        "pergunta antes de instalar ou baixar"
    print(f"rvgen preparar -- o que o gerador precisa para rodar local ({modo})\n")
    pendencias = 0
    servidor = None   # base + versao do Ollama; None quando o provedor nao e ollama

    if cfg.provedor == "ollama":
        # -- 1. Ollama: servidor, executavel, instalacao -------------------
        candidatos = ol.hosts_candidatos()
        servidor = ol.localizar_servidor(candidatos)
        binario = ol.localizar_binario()
        if servidor is None and binario is None:
            plano = ol.plano_de_instalacao()
            tela.falta("Ollama nao esta instalado", plano.manual or plano.descricao)
            if plano.manual is None and confirmar(f"Instalar o Ollama agora ({plano.descricao})?"):
                try:
                    codigo = ol.executar_plano(plano)
                except ol.ErroOllama as e:
                    codigo = 1
                    tela.falta(f"a instalacao falhou: {e}")
                binario = ol.localizar_binario()
                if codigo == 0 and binario:
                    tela.ok(f"Ollama instalado em {binario}")
                    servidor = ol.localizar_servidor(candidatos)
                else:
                    tela.falta(f"o instalador terminou com codigo {codigo} e o "
                               f"executavel nao foi encontrado", ol.URL_DOWNLOAD)
                    pendencias += 1
            else:
                pendencias += 1
        elif binario is not None:
            tela.ok(f"Ollama instalado em {binario}")

        if servidor is None and binario is not None:
            # o `ollama serve` escuta em OLLAMA_HOST, se definido -- o primeiro candidato
            base_local = candidatos[0]
            if args.verificar:
                tela.falta("o servidor Ollama nao responde",
                           f'"{binario}" serve   (ou abra o app do Ollama)')
                pendencias += 1
            else:
                log = Path(tempfile.gettempdir()) / "rvgen-ollama-serve.log"
                tela.info(f"iniciando `ollama serve` em segundo plano (log: {log})")
                v = ol.iniciar_servidor(binario, log, base=base_local)
                if v:
                    servidor = (base_local, v)
                else:
                    tela.falta("o servidor nao respondeu em 30 s", f"veja o log {log}")
                    pendencias += 1
        if servidor is not None:
            base, versao = servidor
            tela.ok(f"servidor Ollama {versao} em {base}")

        # -- 2. modelo -----------------------------------------------------
        try:
            modelo, origem = ol.resolver_modelo(args.modelo, args.perfil, cfg.modelo)
        except ol.ErroOllama as e:
            print(f"ERRO: {e}", file=sys.stderr)
            return 2
        if servidor is None:
            tela.falta(f"modelo {modelo} ({origem}): nao verificado, sem servidor Ollama")
            pendencias += 1
        else:
            base = servidor[0]
            try:
                instalados = ol.modelos_instalados(base)
            except ol.ErroOllama as e:
                instalados = []
                tela.falta(str(e))
            if ol.tem_modelo(instalados, modelo):
                tela.ok(f"modelo {modelo} ({origem})")
            else:
                tamanho = ol.tamanho_remoto(modelo)
                txt = f"{tamanho / 1e9:.2f} GB" if tamanho else "tamanho desconhecido"
                tela.falta(f"modelo {modelo} nao esta baixado ({origem})",
                           f"python -m rvgen preparar --modelo {modelo}   ({txt})")
                if confirmar(f"Baixar {modelo} agora ({txt}, de registry.ollama.ai)?"):
                    try:
                        ol.baixar_modelo(base, modelo, _progresso_download(interativo))
                        if interativo:
                            print()
                        tela.ok(f"modelo {modelo} baixado")
                    except ol.ErroOllama as e:
                        print()
                        tela.falta(str(e))
                        pendencias += 1
                else:
                    pendencias += 1

    elif cfg.provedor == "vllm":
        # -- vllm: so verifica se o servidor responde ----------------------
        req = urllib.request.Request(f"{cfg.vllm_url}/models")
        if cfg.vllm_key:
            req.add_header("Authorization", f"Bearer {cfg.vllm_key}")
        try:
            with urllib.request.urlopen(req, timeout=5) as r:
                r.read()
            tela.ok(f"vLLM respondendo em {cfg.vllm_url}")
        except urllib.error.HTTPError as e:
            # o servidor respondeu mas recusou: chave ausente ou errada
            if e.code in (401, 403):
                tela.falta(f"vLLM em {cfg.vllm_url} exige autenticacao (HTTP {e.code})",
                           "defina RVGEN_VLLM_API_KEY com a chave do servidor")
            else:
                tela.falta(f"vLLM respondeu HTTP {e.code} em {cfg.vllm_url}",
                           "verifique a URL e a configuracao do vLLM")
            pendencias += 1
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            motivo = e.reason if hasattr(e, "reason") else e
            tela.falta(f"vLLM nao responde em {cfg.vllm_url}",
                       f"verifique se o vLLM esta em execucao ({motivo})")
            pendencias += 1

    # -- 3. onde o spec-riscv-test roda -----------------------------------
    pref = args.executor or cfg.executor
    checagens = []
    if pref in ("auto", "local"):
        checagens.append(("local", ex.checar_local()))
    elif pref == "docker":
        checagens.append(("docker", ex.Disponibilidade(
            False, "spec-riscv-test nao esta instalado na imagem Docker",
            "use --executor local; o veredito final requer o ambiente local")))
    prontos = [(n, d) for n, d in checagens if d.pronto]
    if prontos:
        nome, d = prontos[0]
        tela.ok(f"executor do spec-riscv-test: {nome} -- {d.detalhe}")
    else:
        for nome, d in checagens:
            tela.falta(f"executor {nome} do spec-riscv-test: {d.detalhe}", d.como_resolver)
        pendencias += 1

    # -- 4. provedores alternativos (so informacao) -----------------------
    if cfg.openrouter_key:
        tela.info(f"OPENROUTER_API_KEY definida: --provedor openrouter disponivel "
                  f"(modelo padrao {cfg.modelo_externo})")
    else:
        tela.info("OPENROUTER_API_KEY nao definida: so necessaria com --provedor openrouter")
    if cfg.provedor == "vllm":
        tela.info(f"vLLM em {cfg.vllm_url} "
                  f"(chave: {'definida' if cfg.vllm_key else 'nao definida, ok para uso local'})")

    print()
    if pendencias:
        print(f"{pendencias} pendencia(s). Resolva as linhas FALTA acima e rode de novo.")
        return 1
    print("Tudo pronto. Proximo passo:\n"
          "  python -m rvgen gerar entregas/<nome>")
    return 0


class Relator:
    """A tela do `gerar`: cada linha com o tempo decorrido e, enquanto o
    agente espera (o modelo responder, o spec-riscv-test rodar), um contador vivo.

    O agente marca uma espera terminando a linha em "...". No terminal, um
    relogio de fundo reescreve a linha seguinte a cada segundo com os
    segundos de espera e, quando o modelo ja esta respondendo, os caracteres
    recebidos -- assim da para distinguir "o Ollama ainda nem comecou" (fila,
    modelo carregando) de "esta gerando". Fora de terminal, so as linhas.
    """

    def __init__(self, interativo: bool, relogio=None) -> None:
        import os
        import sys
        import threading
        import time

        self.interativo = interativo
        self.colorido = interativo and sys.stdout.isatty() and not os.environ.get("NO_COLOR")
        self._relogio = relogio or time.monotonic
        self.inicio = self._relogio()
        self._trava = threading.Lock()
        self._parar = threading.Event()
        self._thread: threading.Thread | None = None
        self._espera_desde = 0.0
        self._caracteres = 0
        self._viva = False

    def decorrido(self) -> str:
        s = int(self._relogio() - self.inicio)
        return f"{s // 60:02d}:{s % 60:02d}"

    def progresso(self, caracteres: int) -> None:
        self._caracteres = caracteres

    def _tique(self) -> None:
        while not self._parar.wait(1.0):
            with self._trava:
                s = int(self._relogio() - self._espera_desde)
                estado = (f"{self._caracteres} caracteres recebidos" if self._caracteres
                          else "aguardando")
                print(f"\r           {estado}, {s} s", end="   ", flush=True)
                self._viva = True

    def _parar_relogio(self) -> None:
        if self._thread is not None:
            self._parar.set()
            self._thread.join()
            self._thread = None
        if self._viva:
            print("\r" + " " * 60 + "\r", end="", flush=True)
            self._viva = False

    def linha(self, texto: str) -> None:
        import threading

        self._parar_relogio()
        print(f"[{self.decorrido()}] {self._colorir(texto)}", flush=True)
        if self.interativo and texto.rstrip().endswith("..."):
            self._espera_desde = self._relogio()
            self._caracteres = 0
            self._parar = threading.Event()
            self._thread = threading.Thread(target=self._tique, daemon=True)
            self._thread.start()

    def _colorir(self, texto: str) -> str:
        """Cores apenas para resultados e decisões, nunca para logs não-TTY."""
        if not self.colorido:
            return texto
        if texto.startswith("  fluxo:"):
            return (texto.replace("✓", "\033[32m✓\033[0m")
                    .replace("●", "\033[33m●\033[0m"))
        if any(palavra in texto for palavra in ("FALHOU", "ERRO", "piorou", "reprovado")):
            cor = "\033[31m"       # vermelho: falha observada
        elif any(palavra in texto for palavra in ("triagem", "iteracao ", "revisando contrato",
                                                   "corrigindo ", "reversao")):
            cor = "\033[33m"       # amarelo: precisa de nova interação
        elif any(palavra in texto for palavra in (" ok", "escrito  ", "documentadas",
                                                   "aprovado", "PASSOU")):
            cor = "\033[32m"       # verde: etapa concluída
        else:
            return texto
        return f"{cor}{texto}\033[0m"

    def fechar(self) -> None:
        self._parar_relogio()


def resolver_pasta(texto: str) -> Path:
    """Um nome sem diretório vira `experimentos/<nome>`."""
    p = Path(texto)
    if not p.is_absolute() and len(p.parts) == 1:
        p = cmp.PASTA_PADRAO / p
    return p.resolve()


def cmd_comparar(args: argparse.Namespace) -> int:
    alvos = [Path(a) for a in args.pastas] or [cmp.PASTA_PADRAO]
    sessoes = cmp.sessoes(alvos, todas=args.todas)
    if not sessoes:
        onde = ", ".join(str(a) for a in alvos)
        print(f"Nenhuma sessao com resultado em {onde}. Gere uma CPU com "
               f"`python -m rvgen gerar <nome>`.", file=sys.stderr)
        return 1
    # so vai a rede buscar preco se houver algum experimento com modelo
    # EXTERNO: vllm, como ollama, e local e sai como 0
    externos = any(cmp.provedor_de(s) not in ("ollama", "vllm") for s in sessoes)
    precos = None if (args.sem_rede or not externos) else cmp.precos_openrouter()
    linhas = [cmp.linha_de(s, precos) for s in sessoes]
    precos_ok = precos is not None or not externos
    print(cmp.tabela_texto(linhas, precos_ok), end="")
    if args.markdown:
        destino = Path(args.markdown)
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(cmp.tabela_markdown(linhas, precos_ok), encoding="utf-8")
        print(f"\ntabela em Markdown: {destino}")
    return 0


def cmd_telemetria(args: argparse.Namespace) -> int:
    alvos = [Path(a) for a in args.pastas] or [cmp.PASTA_PADRAO]
    sessoes = tel.sessoes(alvos, todas=args.todas)
    if not sessoes:
        onde = ", ".join(str(a) for a in alvos)
        print(f"Nenhuma sessao com sessao.jsonl em {onde}.", file=sys.stderr)
        return 1
    externos = any(cmp.provedor_de(s) not in ("ollama", "vllm") for s in sessoes)
    precos = None if (args.sem_rede or not externos) else cmp.precos_openrouter()
    tels = [tel.telemetria_de(s, precos) for s in sessoes]
    precos_ok = precos is not None or not externos
    print(tel.tabela_texto(tels, precos_ok, detalhado=args.detalhado,
                           decisoes=args.decisoes), end="")
    if args.markdown:
        destino = Path(args.markdown)
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(tel.tabela_markdown(tels, precos_ok, detalhado=args.detalhado,
                                               decisoes=args.decisoes),
                           encoding="utf-8")
        print(f"\ntabela em Markdown: {destino}")
    if args.json:
        destino_json = Path(args.json)
        destino_json.parent.mkdir(parents=True, exist_ok=True)
        destino_json.write_text(json.dumps(tel.como_json(tels), indent=2,
                                           ensure_ascii=False) + "\n",
                                encoding="utf-8")
        print(f"\ntelemetria em JSON: {destino_json}")
    return 0


def cmd_interfaces(args: argparse.Namespace) -> int:
    alvos = [Path(a) for a in args.pastas] or [cmp.PASTA_PADRAO]
    pastas: list[Path] = []
    for alvo in alvos:
        if (alvo / "src").is_dir():
            pastas.append(alvo)
        elif alvo.is_dir():
            pastas += sorted(p for p in alvo.iterdir() if (p / "src").is_dir())
    if not pastas:
        print("Nenhuma CPU com src/ em " + ", ".join(map(str, alvos)), file=sys.stderr)
        return 2
    total = 0
    for pasta in pastas:
        ligacoes = itf.checar_cpu(pasta)
        total += len(itf.problemas(ligacoes))
        print(itf.texto_relatorio(pasta, ligacoes), end="")
        if args.json:
            (pasta / "interfaces.json").write_text(itf.como_json(pasta, ligacoes), encoding="utf-8")
    return 1 if total else 0


def cmd_oraculo_m(args: argparse.Namespace) -> int:
    """Roda rvgen/oraculo_m_cpu.py na entidade `cpu` de cada CPU (sem IA)."""
    executor = ex.ExecutorLocal()
    teste = REPO_ROOT / "rvgen" / "oraculo_m_cpu.py"
    reprovadas = 0
    for nome in args.cpus:
        cpu = resolver_pasta(nome)
        trabalho = REPO_ROOT / "out" / "oraculo_m" / cpu.name
        r = executor.rodar_componente(
            cpu, componente="cpu", teste=teste, json_saida=trabalho / "resultado.json",
            workdir=trabalho / "sim", build_root=trabalho / "build",
            fontes=[cpu / f for f in mut.fontes_da_cpu(cpu)], timeout=900)
        rel = r.relatorio or {}
        passou = bool(rel.get("passed"))
        reprovadas += not passou
        detalhe = "" if passou else " " + str(rel.get("diagnostico") or rel.get("detail") or r.saida)[-400:]
        print(f"{cpu.name}: {'PASSOU' if passou else 'REPROVOU'} ({r.segundos:.0f} s){detalhe}")
    return 1 if reprovadas else 0


def _resolver_act(args: argparse.Namespace) -> tuple[Path | None, list[str] | None, Path | None, bool]:
    act_blind = bool(getattr(args, "act_blind", False))
    act_no_loop_flag = bool(getattr(args, "act_no_loop", False))
    if act_blind and act_no_loop_flag:
        raise ErroConfig("--act-blind e --act-no-loop sao mutuamente exclusivos.")
    ativado = bool(getattr(args, "act", False) or act_no_loop_flag or act_blind)
    bruto = getattr(args, "act_elfs", None) or (
        os.environ.get("RVGEN_ACT_ELFS") if ativado else None
    )
    if ativado and not bruto:
        flag = "--act-blind" if act_blind else ("--act-no-loop" if act_no_loop_flag else "--act")
        raise ErroConfig(f"{flag} exige --act-elfs DIR ou a variavel de ambiente RVGEN_ACT_ELFS.")
    act_elfs = Path(bruto).resolve() if bruto else None
    ext_csv = getattr(args, "act_extensoes", None)
    extensoes = ([x.strip() for x in ext_csv.split(",") if x.strip()]
                 if ext_csv else None)
    ref_raw = getattr(args, "act_referencias", None)
    referencias = Path(ref_raw).resolve() if ref_raw else None
    act_no_loop = (not act_blind) if act_elfs is not None else False
    return act_elfs, extensoes, referencias, act_no_loop


def cmd_act(args: argparse.Namespace) -> int:
    """Roda a ultima camada ACT4 (spec-riscv-act) sobre uma ou mais CPUs, sem IA."""
    act_elfs = Path(args.act_elfs or os.environ.get("RVGEN_ACT_ELFS") or "").resolve() \
        if (args.act_elfs or os.environ.get("RVGEN_ACT_ELFS")) else None
    if act_elfs is None:
        print("ERRO: informe --act-elfs DIR ou defina RVGEN_ACT_ELFS.", file=sys.stderr)
        return 2
    extensoes = [x.strip() for x in args.extensoes.split(",") if x.strip()] if args.extensoes else None
    casos = [x.strip() for x in args.testes.split(",") if x.strip()] if args.testes else None
    referencias = Path(args.referencias).resolve() if args.referencias else None
    executor = ex.ExecutorLocal()
    reprovadas = 0
    for nome in args.cpus:
        cpu = resolver_pasta(nome)
        out_dir = Path(args.out).resolve() if args.out else (REPO_ROOT / "out" / "act4" / cpu.name)
        r = executor.rodar_act(
            cpu, act_elfs=act_elfs, json_saida=out_dir / "report.json",
            workdir=out_dir / "sim", build_root=out_dir / "build",
            extensoes=extensoes, casos=casos, referencias=referencias,
            max_ciclos=args.max_ciclos, ondas=args.waves,
            traco_completo=args.full_trace)
        p = placar_de(r)
        passou = p.veredito == "aprovado"
        reprovadas += not passou
        veredito_txt = (p.veredito or "erro").upper()
        print(f"{cpu.name}: {veredito_txt} ({p.texto()}, {r.segundos:.1f} s) -> {r.json_path}")
    return 1 if reprovadas else 0


def cmd_mutacao(args: argparse.Namespace) -> int:
    cpu = resolver_pasta(args.cpu)
    try:
        sessao = mut.sessao_aprovada(cpu)
    except ValueError as e:
        print(str(e), file=sys.stderr)
        return 2
    isa = args.isa or json.loads((sessao / "resultado.json").read_text(encoding="utf-8")).get("isa", "rv32i")
    trabalho = Path(args.trabalho or REPO_ROOT / "out" / "mutacao" / cpu.name / args.bloco).resolve()
    juiz = [t.strip() for t in args.juiz_testes.split(",") if t.strip()] if args.juiz_testes else None
    oraculo = Path(args.oraculo) if args.oraculo else None
    if args.reaproveitar:
        # so o oraculo, sobre os mutantes ja rodados em `trabalho`
        anterior = trabalho / "resultado.json"
        if not anterior.is_file() or oraculo is None:
            print("--reaproveitar exige --oraculo e um resultado.json anterior em "
                  f"{trabalho}", file=sys.stderr)
            return 2
        resumo = json.loads(anterior.read_text(encoding="utf-8"))
        mut.aplicar_oraculo(resumo, trabalho, ex.ExecutorLocal(), oraculo)
        anterior.write_text(json.dumps(resumo, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    else:
        resumo = mut.rodar(cpu, args.bloco, isa=isa, trabalho=trabalho, executor=ex.ExecutorLocal(),
                           juiz_testes=juiz, paralelo=args.paralelo, limite=args.limite,
                           oraculo=oraculo)
    print(mut.resumo_texto(resumo), end="")
    destino = Path(args.saida) if args.saida else cpu / "mutacao" / f"{args.bloco}.json"
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(resumo, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"resumo em {destino}")
    return 0


def cmd_gerar(args: argparse.Namespace) -> int:
    def erro(texto: str) -> int:
        print(f"ERRO: {texto}", file=sys.stderr)
        return 2

    # no `retomar`, limites nao informados vem da sessao original (abaixo)
    herdar = {nome: getattr(args, nome, None) is None
              for nome in ("max_casos_teste", "max_casos_internos")}
    args.max_casos_teste = 32 if args.max_casos_teste is None else args.max_casos_teste
    args.max_casos_internos = 8 if args.max_casos_internos is None else args.max_casos_internos
    if args.max_casos_teste < 1:
        return erro("--max-casos-teste deve ser maior que zero")
    if args.max_casos_internos < 1:
        return erro("--max-casos-internos deve ser maior que zero")
    if args.parallel_testes < 1:
        return erro("--parallel-testes deve ser maior que zero")
    if args.tentativas_revisao_semantica < 1:
        return erro("--tentativas-revisao-semantica deve ser maior que zero")
    for flag, valor in (("--max-chamadas", getattr(args, "max_chamadas", None)),
                        ("--max-tokens", getattr(args, "max_tokens", None))):
        if valor is not None and valor < 1:
            return erro(f"{flag} deve ser maior que zero")

    try:
        cfg = ler_config()
        cpu = ct.ler_configuracao_cpu()
        ct.validar_isa(cpu["isa"])  # antes de qualquer modelo
        # o Agente monta o contrato com todos os .md; falta de um deles
        # (RVGEN_SPECS_DIR parcial) vira ERRO aqui, nao traceback depois
        ct.texto_do_contrato(cpu["microarquitetura"], cpu["isa"])
        ct.texto_de_testes()
    except (ErroConfig, ct.ErroContrato) as e:
        return erro(str(e))
    pasta = resolver_pasta(args.pasta)
    sessao_existente = None
    if args.retomar:
        nome = args.retomar.removeprefix("sessao-")
        sessao_existente = pasta / ".rvgen" / f"sessao-{nome}"
        try:
            eventos = [json.loads(linha) for linha in
                       (sessao_existente / "sessao.jsonl").read_text(encoding="utf-8").splitlines()]
            inicio_sessao = next(e for e in eventos if e.get("evento") == "inicio")
        except (OSError, json.JSONDecodeError, StopIteration) as e:
            return erro(f"--retomar {args.retomar}: sessao invalida ou sem evento inicial: {e}")
        # a retomada usa as mesmas specs da sessao (sessoes antigas: specs/)
        specs_sessao = inicio_sessao.get("specs") or "specs"
        specs_agora = ct.descrever_pasta_specs()
        if specs_sessao != specs_agora:
            como = (f"remova {ct.VAR_SPECS} (Remove-Item Env:{ct.VAR_SPECS} no PowerShell)"
                    if specs_sessao == "specs" else f"defina {ct.VAR_SPECS}={specs_sessao}")
            return erro(f"--retomar {args.retomar}: a sessao foi criada com as specs de "
                        f"{specs_sessao}, mas agora o rvgen le {specs_agora}; {como} "
                        f"e rode de novo.")
        args.testes_componentes = bool(inicio_sessao.get("testes_componentes"))
        args.testes_internos = bool(args.testes_internos or inicio_sessao.get("testes_internos"))
        args.regressoes_componentes = bool(inicio_sessao.get("regressoes_componentes"))
        args.gates_componentes = bool(inicio_sessao.get("gates_componentes"))
        args.exemplo = inicio_sessao.get("exemplo")
        args.rotulos = bool(inicio_sessao.get("rotulos"))
        if not getattr(args, "act_elfs", None) and inicio_sessao.get("act_elfs"):
            args.act_elfs = inicio_sessao["act_elfs"]
        if not getattr(args, "act_extensoes", None) and inicio_sessao.get("act_extensoes"):
            ext_ini = inicio_sessao["act_extensoes"]
            args.act_extensoes = ",".join(ext_ini) if isinstance(ext_ini, list) else str(ext_ini)
        args.forcar = True
        for nome, herdado in herdar.items():
            if herdado and isinstance(inicio_sessao.get(nome), int):
                setattr(args, nome, inicio_sessao[nome])
    if args.regressoes_componentes and not args.testes_componentes:
        return erro("--regressoes-componentes exige --testes-componentes.")
    if args.gates_componentes and not args.testes_componentes:
        return erro("--gates-componentes exige --testes-componentes.")
    try:
        pasta.relative_to(REPO_ROOT)
    except ValueError:
        return erro(f"{pasta} esta fora do repositorio; use entregas/<nome>.")
    evoluir_de = getattr(args, "evoluir_de", None)
    if getattr(args, "rotulos", False):
        if evoluir_de:
            return erro("--rotulos ainda nao vale com --evoluir-de; gere do zero.")
        try:
            rot.carregar(ct._arquivo_spec(rot.ARQUIVO, None))
        except rot.ErroRotulos as e:
            return erro(f"--rotulos: {e}")
    max_blocos = getattr(args, "max_blocos", None)
    if max_blocos is not None and max_blocos < 2:
        return erro("--max-blocos deve ser pelo menos 2 (um bloco e o topo cpu).")
    if max_blocos is None:
        max_blocos = 16 if evoluir_de else 8
    if evoluir_de:
        if sessao_existente:
            return erro("--evoluir-de nao combina com --retomar.")
        if not (args.testes_componentes and args.gates_componentes):
            return erro("--evoluir-de exige --testes-componentes e --gates-componentes.")
        origem = Path(evoluir_de)
        origem = (origem if origem.is_absolute() else REPO_ROOT / origem).resolve()
        if not (origem / "architecture.json").is_file() or not any(origem.glob("src/*.vhd")):
            return erro(f"--evoluir-de {evoluir_de}: falta architecture.json ou src/*.vhd.")
        try:
            sessao_origem = evo.sessao_aprovada(origem)
        except ErroGeracao as e:
            return erro(str(e))
    if args.exemplo and not any(Path(args.exemplo).glob("src/*.vhd")):
        return erro(f"--exemplo {args.exemplo}: nenhum src/*.vhd ali.")
    descricao = (inicio_sessao.get("descricao") if sessao_existente else
                 args.descricao if args.descricao is not None else cpu["descricao"])
    if args.descricao_arquivo:
        try:
            descricao = Path(args.descricao_arquivo).read_text(encoding="utf-8-sig")
        except OSError as e:
            return erro(f"--descricao-arquivo {args.descricao_arquivo}: {e}")
    if descricao is not None and not descricao.strip():
        return erro("a descricao esta vazia.")
    try:
        executor = ex.escolher_executor(args.executor or cfg.executor, cfg.imagem_docker)
    except ex.ErroExecutor as e:
        return erro(f"{e}\nRode `python -m rvgen preparar` para ver o que falta.")

    relator = Relator(sys.stdout.isatty())
    provedor = args.provedor or cfg.provedor

    def _construir_cliente(modelo_arg: str | None, *, usar_perfil: bool = False):
        if provedor == "ollama":
            servidor = ol.localizar_servidor(ol.hosts_candidatos())
            if servidor is None:
                raise ErroConfig("nenhum servidor Ollama respondeu. Rode `python -m rvgen preparar`.")
            try:
                m, orig = ol.resolver_modelo(modelo_arg, args.perfil if usar_perfil else None, cfg.modelo)
                instalados = ol.modelos_instalados(servidor[0])
            except ol.ErroOllama as e:
                raise ErroConfig(str(e)) from e
            if not ol.tem_modelo(instalados, m):
                raise ErroConfig(f"o modelo {m} ({orig}) nao esta baixado. Rode "
                                 f"`python -m rvgen preparar --modelo {m}`.")
            cli = ClienteOllama(servidor[0], m, num_ctx=cfg.num_ctx,
                                temperatura=cfg.temperatura, timeout=cfg.timeout_s,
                                ao_progredir=relator.progresso)
            return cli, m, f"ollama {m} ({orig}) em {servidor[0]}, num_ctx {cfg.num_ctx}"
        if provedor == "vllm":
            m = modelo_arg or cfg.modelo_externo
            cli = ClienteOpenAI(cfg.vllm_url, cfg.vllm_key, m,
                                provedor="vllm",
                                temperatura=cfg.temperatura, timeout=cfg.timeout_s,
                                reasoning_effort=cfg.vllm_reasoning_effort)
            desc = f"vllm {m} em {cfg.vllm_url}"
            if cfg.vllm_reasoning_effort:
                desc += f", reasoning_effort {cfg.vllm_reasoning_effort}"
            return cli, m, desc
        if provedor == "bedrock":
            m = modelo_arg or cfg.bedrock_model
            cli = ClienteBedrock(m, region=cfg.bedrock_region,
                                 temperatura=cfg.temperatura, timeout=cfg.timeout_s,
                                 max_tokens=cfg.bedrock_max_tokens)
            return cli, m, f"bedrock {m} ({cfg.bedrock_region})"
        if provedor == "claude-code":
            m = modelo_arg or "claude-opus-5-6"
            cli = ClienteClaudeCode(m, binario=cfg.claude_bin, effort=cfg.claude_effort,
                                    timeout=cfg.timeout_s)
            return cli, m, f"claude-code {m} (effort {cfg.claude_effort})"
        if provedor == "azure":
            if not (cfg.azure_endpoint and cfg.azure_deployment and cfg.azure_key):
                raise ErroConfig("LUNA6_AZURE_ENDPOINT, LUNA6_DEPLOYMENT_NAME e "
                                 "LUNA6_API_KEY devem estar definidas (.env ou ambiente).")
            m = cfg.azure_deployment
            cli = ClienteAzure(cfg.azure_endpoint, cfg.azure_key, m, cfg.azure_api_version,
                               temperatura=cfg.temperatura, timeout=cfg.timeout_s)
            return cli, m, f"azure {m} (api-version {cfg.azure_api_version})"
        if provedor == "google":
            if not cfg.gemini_key:
                raise ErroConfig("GEMINI_API_KEY nao definida (.env ou ambiente).")
            m = modelo_arg or cfg.gemini_modelo
            cli = ClienteGemini(cfg.gemini_key, m, temperatura=cfg.temperatura, timeout=cfg.timeout_s)
            return cli, m, f"google Gemini {m}"
        if not cfg.openrouter_key:
            raise ErroConfig("OPENROUTER_API_KEY nao definida (.env ou ambiente).")
        m = modelo_arg or cfg.modelo_externo
        cli = ClienteOpenAI(cfg.openrouter_url, cfg.openrouter_key, m,
                            temperatura=cfg.temperatura, timeout=cfg.timeout_s)
        return cli, m, f"openrouter {m}"

    try:
        cliente, modelo, onde = _construir_cliente(args.modelo, usar_perfil=True)
        cache_clientes = {modelo: cliente}
        clientes_por_papel: dict[str, object] = {}

        def _cliente_de(nome_modelo: str):
            if nome_modelo not in cache_clientes:
                cli_extra, _, _ = _construir_cliente(nome_modelo)
                cache_clientes[nome_modelo] = cli_extra
            return cache_clientes[nome_modelo]

        orq_modelo = getattr(args, "modelo_orquestrador", None)
        if orq_modelo:
            cli_orq = _cliente_de(orq_modelo)
            for papel in PAPEIS_ORQUESTRADOR:
                clientes_por_papel[papel] = cli_orq
        for papel, flag_attr in (
            ("arquiteto", "modelo_arquiteto"),
            ("revisor", "modelo_revisor"),
            ("orquestrador_testes", "modelo_orquestrador_testes"),
            ("testes", "modelo_testes"),
            ("depurador", "modelo_depurador"),
            ("rtl", "modelo_rtl"),
        ):
            m_papel = getattr(args, flag_attr, None)
            if m_papel:
                clientes_por_papel[papel] = _cliente_de(m_papel)
    except ErroConfig as e:
        return erro(str(e))

    rel_pasta = pasta.relative_to(REPO_ROOT).as_posix()
    acao = "retomar" if sessao_existente else "gerar"
    origem_cpu = (f"{ct.descrever_pasta_specs()}/cpu.md" if ct.pasta_specs_alterada()
                  else "specs/cpu.md")
    print(f"rvgen {acao} -> {rel_pasta}  ({cpu['microarquitetura']}, {cpu['isa']}, de {origem_cpu})")
    print(f"  ISA     : {ct.descrever_isa(cpu['isa'])}")
    if evoluir_de:
        print(f"  evoluir : a partir de {evoluir_de} ({sessao_origem.name}); roda os testes "
              "dela, planeja a mudanca e altera so os blocos necessarios")
    if ct.pasta_specs_alterada():
        print(f"  specs   : {ct.descrever_pasta_specs()}  ({ct.VAR_SPECS})")
    print(f"  modelo  : {onde}")
    if clientes_por_papel:
        resumo_rot = ", ".join(f"{p}={c.modelo}" for p, c in sorted(clientes_por_papel.items()))
        print(f"  hibrido : {resumo_rot}")
    print(f"  executor: {executor.nome}; ate {args.iteracoes} iteracoes de correcao"
          + (f"; exemplo: {args.exemplo}" if args.exemplo else ""))
    print(f"  revisao : ate {args.tentativas_revisao_semantica} tentativas semanticas por componente")
    max_chamadas = getattr(args, "max_chamadas", None)
    max_tokens = getattr(args, "max_tokens", None)
    if max_chamadas or max_tokens:
        tetos = [f"{max_chamadas} chamadas" if max_chamadas else "",
                 f"{max_tokens} tokens" if max_tokens else ""]
        print(f"  teto    : para depois de {' ou '.join(t for t in tetos if t)}"
              " (a sessao fica no disco e pode ser retomada)")
    if args.testes_componentes:
        print(f"  expansao: ate {args.max_casos_teste} casos incrementais por componente")
        if args.parallel_testes > 1:
            print(f"  lote    : ate {args.parallel_testes} candidatos gerados em paralelo; simulacao sequencial")
    if args.testes_componentes:
        print("  testes  : componentes VHDL com cocotb antes do spec-riscv-test")
    if args.testes_internos:
        print("  internos: camada Cocotb de integracao via hierarquia inventariada; "
              f"ate {args.max_casos_internos} casos")
    if args.regressoes_componentes:
        print("  regress.: falhas de componente geram testes de regressao permanentes na sessao")
    if args.gates_componentes:
        print("  portoes : cada bloco compila e passa testes antes do proximo")
    if descricao:
        print(f"  descricao: {len(descricao.strip())} caracteres, orienta o modelo abaixo "
               f"do contrato; NAO verificada pelo spec-riscv-test (vai para descricao.md)")
    try:
        act_elfs, act_extensoes, act_referencias, act_no_loop = _resolver_act(args)
    except ErroConfig as e:
        return erro(str(e))
    if act_elfs is not None:
        ext_txt = ",".join(act_extensoes) if act_extensoes else "todas"
        modo_act = ("realimentacao no loop apos spec-riscv-test (padrao; --act-blind desativa)"
                    if act_no_loop else "ultima camada cega apos spec-riscv-test (--act-blind)")
        print(f"  ACT4    : {modo_act} ({act_elfs}, extensoes: {ext_txt})")
    quartus_ativo = bool(getattr(args, "quartus", False) or getattr(args, "quartus_blind", False))
    quartus_no_loop = not bool(getattr(args, "quartus_blind", False))
    quartus_disp = getattr(args, "quartus_dispositivo", None) or "5CEBA4F23C7"
    quartus_iters = int(getattr(args, "quartus_iteracoes", None) or 6)
    quartus_rel_ini = getattr(args, "quartus_relatorio_inicial", None)
    if quartus_ativo:
        modo_q = ("sintese + Fitter + loop de correcao" if quartus_no_loop else "sintese + Fitter (blind)")
        print(f"  Quartus : {modo_q} (Cyclone V {quartus_disp}, ate {quartus_iters} it.)")
    print("  fases    : [1/5] decomposicao  [2/5] escrita"
          + ("  [3/5] testbenches" if args.testes_componentes else "")
          + "  [4/5] validacao e correcao  [5/5] veredito"
          + (" + ACT4" if act_elfs is not None else "")
          + (" + Quartus" if quartus_ativo else ""))
    if provedor == "ollama":
        # tempos medidos nas execucoes reais (16,9, 17,0 e 18,3 min)
        print("  duracao  : com modelo local de 14B, as execucoes reais levaram de 17 a 18 min;"
              " outro pedido no mesmo Ollama entra na fila")
    elif provedor == "vllm":
        print("  duracao  : depende do modelo servido e da GPU do vLLM; "
              "outros pedidos no mesmo vLLM sao enfileirados por ele")
    elif provedor == "google":
        print("  duracao  : depende do modelo Gemini e da fila da API Google")
    print()
    agente = Agente(cliente=cliente, executor=executor, pasta=pasta,
                       microarquitetura=cpu["microarquitetura"],
                         isa=cpu["isa"], iteracoes=args.iteracoes,
                         tentativas_revisao_semantica=args.tentativas_revisao_semantica,
                         max_casos_teste=args.max_casos_teste,
                        max_casos_internos=args.max_casos_internos,
                        max_regressoes_oficiais=getattr(args, "max_regressoes_oficiais", None),
                        parallel_testes=args.parallel_testes,
                     exemplo=Path(args.exemplo) if args.exemplo else None,
                     descricao=descricao, forcar=args.forcar,
                       testes_componentes=args.testes_componentes,
                       testes_internos=args.testes_internos,
                      regressoes_componentes=args.regressoes_componentes,
                       gates_componentes=args.gates_componentes,
                       sessao_existente=sessao_existente,
                       max_chamadas=max_chamadas, max_tokens=max_tokens,
                       max_blocos=max_blocos,
                       topo_sem_conta=bool(getattr(args, "proibir_conta_no_topo", False)),
                       rotulos=bool(getattr(args, "rotulos", False)),
                       act_elfs=act_elfs,
                       act_extensoes=act_extensoes,
                       act_referencias=act_referencias,
                       act_no_loop=act_no_loop,
                       quartus=quartus_ativo,
                       quartus_no_loop=quartus_no_loop,
                       quartus_dispositivo=quartus_disp,
                       quartus_max_iteracoes=quartus_iters,
                       quartus_relatorio_inicial=quartus_rel_ini,
                       clientes_por_papel=clientes_por_papel or None,
                       contratos_dependencias_na_correcao=bool(
                           getattr(args, "contratos_dependencias_na_correcao", True)
                       ),
                       interface=getattr(args, "interface", "legacy") or "legacy",
                       relatar=relator.linha)
    try:
        if sessao_existente:
            r = agente.retomar()
        elif evoluir_de:
            r = evo.evoluir(agente, origem)
        else:
            r = agente.gerar()
    except KeyboardInterrupt:
        relator.fechar()
        if agente.sessao.exists():
            identificador = agente.sessao.name.removeprefix("sessao-")
            comando = shlex.join(["python", "-m", "rvgen", "retomar", rel_pasta,
                                  identificador, "--provedor", provedor, "--modelo", modelo])
            print("\nInterrompido por Ctrl-C. A sessao foi preservada.", file=sys.stderr)
            print(f"Para retomar: {comando}", file=sys.stderr)
        else:
            print("\nInterrompido por Ctrl-C antes de criar uma sessao.", file=sys.stderr)
        return 130
    except ErroIntegridade as e:
        relator.fechar()
        print(f"\nVEREDITO RECUSADO: {e}", file=sys.stderr)
        return 1
    except (ErroGeracao, ErroLLM, ex.ErroExecutor) as e:
        relator.fechar()
        # a pasta da sessao so existe se a geracao chegou a comecar
        onde = f"\n(sessao em {agente.sessao})" if agente.sessao.exists() else ""
        return erro(f"{e}{onde}")

    relator.fechar()
    selo = "OBJETIVO ATINGIDO" if r.objetivo_atingido else "OBJETIVO NAO ATINGIDO"
    print(f"\n{'=' * 66}")
    print(f"{rel_pasta}   {r.veredito.upper()}   ({selo})")
    print("=" * 66)
    print(f"  placar final   : {r.placar.texto()}")
    if r.act is not None:
        modo = r.act.get("modo") or "blind"
        if modo == "closed_loop":
            print(f"  ACT4 (loop)    : {r.act['veredito'].upper()} (blind {r.act.get('placar_blind', '?')} -> "
                  f"{r.act['placar']}, {r.act.get('iteracoes_act', 0)} it. ACT4, "
                  f"{r.act['segundos']:.1f} s) -> {r.act['relatorio']}")
        else:
            print(f"  ACT4 (ultima)  : {r.act['veredito'].upper()} ({r.act['placar']}, "
                  f"{r.act['segundos']:.1f} s) -> {r.act['relatorio']}")
    if r.quartus is not None:
        q = r.quartus
        if q.get("aprovado"):
            print(f"  Quartus FPGA   : APROVADO (Fmax={q.get('fmax_mhz')} MHz, "
                  f"ALMs={q.get('alms')} [{q.get('alms_percent')}%], Regs={q.get('registers')}, "
                  f"DSPs={q.get('dsp_blocks')}, {q.get('iteracoes_quartus', 0)} it. Quartus, "
                  f"{q.get('segundos', 0.0):.1f} s) -> {q.get('relatorio')}")
        else:
            print(f"  Quartus FPGA   : REPROVADO ({q.get('iteracoes_quartus', 0)} it. Quartus, "
                  f"{q.get('segundos', 0.0):.1f} s) -> {q.get('relatorio')}")
    print(f"  iteracoes      : {r.iteracoes} de correcao, {r.chamadas} chamadas ao modelo")
    print(f"  tokens         : {r.tokens_entrada} de entrada, {r.tokens_saida} de saida")
    print(f"  tempo          : {r.segundos / 60:.1f} min")
    t = r.totais_sessao
    if t:
        # os numeros acima sao desta execucao; numa retomada a sessao soma mais
        print(f"  sessao inteira : {t['execucoes']} execucao(oes), {t['chamadas']} chamadas, "
              f"{t['tokens_entrada']} + {t['tokens_saida']} tokens, "
              f"{t['segundos_modelo'] / 60:.1f} min de modelo")
    print(f"  sessao         : {r.sessao.relative_to(REPO_ROOT).as_posix()}")
    print(f"  relatorio JSON : {r.relatorio.relative_to(REPO_ROOT).as_posix()}")
    print(f"  validar de novo: spec-riscv-test --cpu {rel_pasta} --riscv-tests riscv-tests --out out")
    return 0 if r.objetivo_atingido else 1


def cmd_retomar(args: argparse.Namespace) -> int:
    """Alias enxuto para ``gerar --retomar``, sem permitir trocar a sessão."""
    args.retomar = args.sessao
    args.exemplo = None
    args.forcar = True
    args.descricao = None
    args.descricao_arquivo = None
    args.testes_componentes = False
    args.regressoes_componentes = False
    args.gates_componentes = False
    return cmd_gerar(args)


def _ler_cpu_da_sessao(origem: Path) -> dict[str, str] | None:
    """Le `isa` e `microarquitetura` do evento `inicio` da sessao mais recente."""
    rvgen_dir = origem / ".rvgen"
    if not rvgen_dir.is_dir():
        return None
    sessoes = sorted(rvgen_dir.glob("sessao-*"), reverse=True)
    for sessao in sessoes:
        registro = sessao / "sessao.jsonl"
        if not registro.is_file():
            continue
        try:
            for linha in registro.read_text(encoding="utf-8", errors="replace").splitlines():
                try:
                    ev = json.loads(linha)
                except ValueError:
                    continue
                if ev.get("evento") == "inicio" and ev.get("isa") and ev.get("microarquitetura"):
                    return {
                        "isa": str(ev["isa"]),
                        "microarquitetura": str(ev["microarquitetura"]),
                        "fonte": registro.relative_to(origem).as_posix(),
                    }
        except OSError:
            continue
    return None


def cmd_otimizar(args: argparse.Namespace) -> int:
    """Etapa de otimizacao PPA (Performance, Power, Area) guiada por Quartus STA + CoreMark."""
    from . import otimizacao as opt

    def erro(msg: str) -> int:
        print(f"ERRO: {msg}", file=sys.stderr)
        return 2

    origem = resolver_pasta(args.cpu)
    destino = (origem if args.in_place else
               resolver_pasta(args.saida) if args.saida else
               origem.parent / f"{origem.name}_opt")

    try:
        cfg = ler_config()
        cpu = _ler_cpu_da_sessao(origem)
        fonte_cpu = cpu.pop("fonte") if cpu else "specs/cpu.md"
        if cpu is None:
            cpu = ct.ler_configuracao_cpu()
        ct.validar_isa(cpu["isa"])
        executor = ex.escolher_executor("local", cfg.imagem_docker)
    except (ErroConfig, ct.ErroContrato, ex.ErroExecutor) as e:
        return erro(str(e))

    provedor = args.provedor or cfg.provedor
    if provedor == "openrouter":
        if not cfg.openrouter_key:
            return erro("OPENROUTER_API_KEY nao definida (.env ou ambiente).")
        modelo = args.modelo or cfg.modelo_externo
        cliente = ClienteOpenAI(cfg.openrouter_url, cfg.openrouter_key, modelo,
                                temperatura=cfg.temperatura, timeout=cfg.timeout_s)
    elif provedor == "google":
        if not cfg.gemini_key:
            return erro("GEMINI_API_KEY nao definida (.env ou ambiente).")
        modelo = args.modelo or cfg.gemini_modelo
        cliente = ClienteGemini(cfg.gemini_key, modelo, temperatura=cfg.temperatura, timeout=cfg.timeout_s)
    elif provedor == "vllm":
        modelo = args.modelo or cfg.modelo_externo
        cliente = ClienteOpenAI(cfg.vllm_url, cfg.vllm_key, modelo, provedor="vllm",
                                temperatura=cfg.temperatura, timeout=cfg.timeout_s,
                                reasoning_effort=cfg.vllm_reasoning_effort)
    elif provedor == "bedrock":
        modelo = args.modelo or cfg.bedrock_model
        cliente = ClienteBedrock(modelo, region=cfg.bedrock_region,
                                 temperatura=cfg.temperatura, timeout=cfg.timeout_s,
                                 max_tokens=cfg.bedrock_max_tokens)
    elif provedor == "claude-code":
        modelo = args.modelo or "claude-opus-5-6"
        cliente = ClienteClaudeCode(modelo, binario=cfg.claude_bin, effort=cfg.claude_effort,
                                    timeout=cfg.timeout_s)
    elif provedor == "azure":
        if not (cfg.azure_endpoint and cfg.azure_deployment and cfg.azure_key):
            return erro("LUNA6_AZURE_ENDPOINT, LUNA6_DEPLOYMENT_NAME e LUNA6_API_KEY devem estar definidas (.env ou ambiente).")
        modelo = cfg.azure_deployment
        cliente = ClienteAzure(cfg.azure_endpoint, cfg.azure_key, modelo, cfg.azure_api_version,
                               temperatura=cfg.temperatura, timeout=cfg.timeout_s)
    else:
        return erro(f"provedor {provedor!r} nao suportado em otimizar; use openrouter, google, vllm, azure, bedrock ou claude-code.")

    act_elfs = Path(args.act_elfs).resolve() if args.act_elfs else None
    act_ext = [x.strip() for x in args.act_extensoes.split(",") if x.strip()] if args.act_extensoes else None
    coremark_elf = Path(args.coremark_elf).resolve() if args.coremark_elf else None
    objetivo = args.objetivo or ("coremark" if coremark_elf else "fmax")

    print(f"rvgen otimizar -> {destino.relative_to(REPO_ROOT).as_posix()}  (de {origem.name})")
    print(f"  ISA/arch : {cpu['isa']} / {cpu['microarquitetura']}  (de {fonte_cpu})")
    print(f"  objetivo : {objetivo} | dispositivo: Cyclone V {args.dispositivo} | rodadas: {args.iteracoes}")
    print(f"  modelo   : {provedor} {modelo}")
    if act_elfs:
        print(f"  ACT4     : {act_elfs} (extensoes: {','.join(act_ext or ['todas'])})")
    if coremark_elf:
        print(f"  CoreMark : {coremark_elf}")

    relator = Relator(sys.stdout.isatty())
    try:
        r = opt.otimizar_cpu(
            pasta_origem=origem,
            pasta_destino=destino,
            cliente=cliente,
            executor=executor,
            isa=cpu["isa"],
            microarquitetura=cpu["microarquitetura"],
            objetivo=objetivo,
            iteracoes=args.iteracoes,
            dispositivo=args.dispositivo,
            act_elfs=act_elfs,
            act_extensoes=act_ext,
            coremark_elf=coremark_elf,
            in_place=args.in_place,
            relatar=relator.linha,
        )
    except (ErroGeracao, ErroLLM, ErroConfig, RuntimeError) as e:
        relator.fechar()
        return erro(str(e))
    relator.fechar()
    print(f"\n{'=' * 66}")
    print(f"{destino.relative_to(REPO_ROOT).as_posix()}   OTIMIZACAO CONCLUIDA ({r.aceitas}/{r.iteracoes_executadas} aceitas)")
    print("=" * 66)
    print(f"  Fmax           : {r.baseline.get('fmax_mhz')} -> {r.melhor.get('fmax_mhz')} MHz")
    print(f"  ALMs / Latches : {r.baseline.get('alms')} ({r.baseline.get('latches')} latches) -> "
          f"{r.melhor.get('alms')} ({r.melhor.get('latches')} latches)")
    if r.melhor.get("coremark_at_fmax") is not None:
        print(f"  CoreMark@Fmax  : {r.baseline.get('coremark_at_fmax')} -> {r.melhor.get('coremark_at_fmax')}")
    print(f"  relatorio MD   : {r.relatorio_md.relative_to(REPO_ROOT).as_posix()}")
    print(f"  historico JSON : {r.historico_json.relative_to(REPO_ROOT).as_posix()}")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        prog="python -m rvgen",
        description="Gera CPUs RISC-V com um agente de IA local (Ollama) ou "
                     "externo (OpenRouter) e as valida com spec-riscv-test.",
    )
    sub = ap.add_subparsers(dest="comando", required=True)

    p = sub.add_parser("preparar", help="confere e prepara Ollama, modelo e executor")
    p.add_argument("--verificar", action="store_true",
                   help="so confere; nao instala, nao baixa, nao inicia nada")
    p.add_argument("--sim", action="store_true",
                   help="responde sim a toda confirmacao (para scripts)")
    p.add_argument("--modelo", help="modelo do Ollama (padrao: perfil pela VRAM)")
    p.add_argument("--perfil", choices=["auto", *ol.PERFIS], default=None,
                   help="perfil de modelo local (padrao: auto)")
    p.add_argument("--executor", choices=["auto", "local", "docker"], default=None,
                    help="onde rodar o spec-riscv-test (padrao: auto). O veredito exige "
                         "'local' (Linux/WSL2)")
    p.add_argument("--sem-cor", action="store_true", help="saida sem cor ANSI")
    p.set_defaults(func=cmd_preparar)


    g = sub.add_parser("gerar", help="gera uma CPU, valida no spec-riscv-test e corrige")
    g.add_argument("pasta", help="nome do experimento (grava em experimentos/<nome>) "
                                 "ou uma pasta dentro do repositorio")
    g.add_argument("--provedor", choices=list(PROVEDORES), default=None,
                   help="ollama (local), vllm (local, API OpenAI), openrouter, google (Gemini) "
                        "ou claude-code (login do Claude Code)")
    g.add_argument("--modelo", help="modelo (padrao: perfil pela VRAM, SPECHDL_LLM_MODEL "
                                    "ou RVGEN_MODELO)")
    g.add_argument("--modelo-orquestrador", default=None, metavar="ID",
                   help="hibrido: modelo para arquiteto, revisor, testes e depurador (tudo exceto RTL)")
    g.add_argument("--modelo-rtl", default=None, metavar="ID",
                   help="hibrido: modelo dedicado a escrita e correcao de VHDL (src/*.vhd)")
    g.add_argument("--modelo-arquiteto", default=None, metavar="ID",
                   help="hibrido: modelo para decomposicao, plano de evolucao e especificacoes")
    g.add_argument("--modelo-revisor", default=None, metavar="ID",
                   help="hibrido: modelo para revisao estrutural e semantica de contratos")
    g.add_argument("--modelo-orquestrador-testes", default=None, metavar="ID",
                   help="hibrido: modelo para planejamento/orquestracao de expansao dos testbenches")
    g.add_argument("--modelo-testes", default=None, metavar="ID",
                   help="hibrido: modelo para escrita e correcao de codigo Cocotb")
    g.add_argument("--modelo-depurador", default=None, metavar="ID",
                   help="hibrido: modelo para triagem, diagnostico e selecao de causa raiz")
    g.add_argument("--perfil", choices=["auto", *ol.PERFIS], default=None,
                   help="perfil de modelo local")
    g.add_argument("--iteracoes", type=int, default=12,
                    help="maximo de correcoes antes do veredito (padrao: 12)")
    g.add_argument("--tentativas-revisao-semantica", type=int, default=3,
                   help="maximo de revisoes semanticas por componente (padrao: 3)")
    g.add_argument("--max-chamadas", type=int, default=None, metavar="N",
                   help="para depois de N chamadas ao modelo (padrao: sem teto); a sessao "
                        "fica no disco e pode ser retomada com `rvgen retomar`")
    g.add_argument("--max-tokens", type=int, default=None, metavar="N",
                   help="para quando entrada+saida somarem N tokens (padrao: sem teto); "
                        "pode passar do teto por uma chamada")
    g.add_argument("--rotulos", action="store_true",
                   help="rastreabilidade: contratos e testes citam os rotulos CK-* de "
                        "specs/rotulos.md, conferidos sem IA; mede a cobertura de rotulos")
    g.add_argument("--act", action="store_true",
                   help="ativa ACT4 (riscv-arch-test) como ultima camada apos spec-riscv-test "
                        "(usa --act-elfs ou RVGEN_ACT_ELFS)")
    g.add_argument("--act-elfs", metavar="DIR", default=None,
                   help="diretorio com ELFs compilados do ACT4; ativa a ultima camada ACT4")
    g.add_argument("--act-extensoes", metavar="CSV", default=None,
                   help="filtra extensoes ACT4 (ex.: I,M)")
    g.add_argument("--act-referencias", metavar="DIR", default=None,
                   help="diretorio opcional com assinaturas de referencia Sail para o ACT4")
    g.add_argument("--act-no-loop", action="store_true",
                   help="padrao quando --act/--act-elfs esta ativo: realimenta falhas do ACT4 "
                        "no laco de correcao (preserva placar blind inicial e usa foco rapido)")
    g.add_argument("--interface", choices=ct.INTERFACES, default="legacy",
                   help="perfil de interface de memoria da CPU: legacy (padrao) ou avalon_mm")
    g.add_argument("--act-blind", action="store_true",
                   help="desativa a realimentacao do ACT4: executa ACT4 apenas como camada "
                        "cega ao final, sem corrigir falhas do ACT4")
    g.add_argument("--quartus", action="store_true",
                   help="ativa validacao nativa Quartus Prime Lite (Sintese + Fitter + Timing/Power) "
                        "com laco de correcao apos spec-riscv-test/ACT4")
    g.add_argument("--quartus-blind", action="store_true",
                   help="ativa Quartus apenas como verificacao final, sem laco de correcao")
    g.add_argument("--quartus-dispositivo", metavar="PART", default="5CEBA4F23C7",
                   help="dispositivo Cyclone V alvo do Quartus (padrao: 5CEBA4F23C7)")
    g.add_argument("--quartus-iteracoes", type=int, default=6, metavar="N",
                   help="maximo de iteracoes de correcao guiadas pelo Quartus (padrao: 6)")
    g.add_argument("--quartus-relatorio-inicial", metavar="JSON", default=None,
                   help="opcional: reutiliza um relatorio JSON Quartus ja existente na rodada 0")
    g.add_argument("--proibir-conta-no-topo", action="store_true",
                   help="recusa multiplicacao, divisao e resto (*, /, rem, mod) no topo cpu "
                        "(padrao: permite; a decomposicao livre ja levou o M para um bloco "
                        "proprio sem essa regra)")
    g.add_argument("--contratos-dependencias-na-correcao", action="store_true",
                   default=True,
                   help="padrao: inclui os contratos semanticos das dependencias diretas "
                        "ao corrigir um arquivo VHDL pai")
    g.add_argument("--sem-contratos-dependencias-na-correcao",
                   dest="contratos_dependencias_na_correcao", action="store_false",
                   help="desativa a inclusao dos contratos semanticos das dependencias "
                        "diretas ao corrigir um arquivo VHDL pai")
    # aceito para reproduzir o comando de luna6_evolui_im_5; hoje e o padrao
    g.add_argument("--permitir-conta-no-topo", action="store_true", help=argparse.SUPPRESS)
    g.add_argument("--max-blocos", type=int, default=None, metavar="N",
                   help="maximo de blocos da decomposicao (padrao: 8 no gerar, 16 com "
                        "--evoluir-de)")
    g.add_argument("--max-casos-teste", type=int, default=32,
                    help="maximo de casos Cocotb incrementais por componente (padrao: 32)")
    g.add_argument("--max-casos-internos", type=int, default=8,
                   help="maximo de diagnósticos Cocotb internos por componente (padrao: 8)")
    g.add_argument("--max-regressoes-oficiais", type=int, default=None, metavar="N",
                   help="maximo de regressoes Cocotb focadas geradas por rodada apos falhas "
                        "do spec-riscv-test (padrao: sem limite; 0 pula a geracao)")
    g.add_argument("--parallel-testes", type=int, default=1,
                   help="candidatos incrementais independentes por lote (padrao: 1)")
    g.add_argument("--testes-componentes", action="store_true",
                     help="gera e roda um testbench cocotb por VHDL antes do spec-riscv-test")
    g.add_argument("--testes-internos", action="store_true",
                    help="para blocos com dependencias, executa camada interna antes da publica")
    g.add_argument("--regressoes-componentes", action="store_true",
                    help="ao corrigir falha de componente, cria casos de regressao e similares "
                          "(exige --testes-componentes)")
    g.add_argument("--gates-componentes", action="store_true",
                   help="gera, compila e testa cada bloco antes do proximo "
                        "(exige --testes-componentes)")
    g.add_argument("--executor", choices=["auto", "local", "docker"], default=None,
                    help="onde rodar o spec-riscv-test (padrao: auto). O veredito exige "
                         "'local' (Linux/WSL2); 'docker' so roda testes de componente")
    g.add_argument("--exemplo", metavar="DIR",
                   help="CPU de referencia cujo src/*.vhd entra no prompt "
                        "(ex.: cpus/rv32i_monociclo); fica registrado na sessao")
    g.add_argument("--forcar", action="store_true",
                    help="sobrescreve os arquivos gerados numa pasta que ja existe")
    g.add_argument("--evoluir-de", metavar="DIR", dest="evoluir_de",
                   help="em vez de gerar do zero, evolui a CPU aprovada em DIR para as specs "
                        "atuais (ex.: experimentos/luna6_prof_3 de RV32I para RV32IM): roda os "
                        "testes dela, planeja a mudanca e altera so os blocos necessarios; "
                        "exige --testes-componentes e --gates-componentes")
    g.add_argument("--retomar", metavar="SESSAO",
                   help="retoma sessao interrompida (ex.: 20261002-152036); reutiliza blocos aprovados")
    d = g.add_mutually_exclusive_group()
    d.add_argument("--descricao", metavar="TEXTO",
                   help="descricao da CPU em texto livre; orienta o modelo abaixo do "
                         "contrato e NAO e verificada pelo spec-riscv-test")
    d.add_argument("--descricao-arquivo", metavar="ARQUIVO",
                   help="o mesmo, lido de um arquivo de texto (UTF-8)")
    g.set_defaults(func=cmd_gerar)

    r = sub.add_parser("retomar", help="retoma uma sessao interrompida com checkpoints de componentes")
    r.add_argument("pasta", help="pasta do experimento dentro do repositorio")
    r.add_argument("sessao", help="id da sessao, com ou sem o prefixo sessao-")
    r.add_argument("--provedor", choices=list(PROVEDORES), default=None)
    r.add_argument("--modelo", help="modelo a usar nas novas chamadas")
    r.add_argument("--modelo-orquestrador", default=None, metavar="ID",
                   help="hibrido: modelo para arquiteto, revisor, testes e depurador (tudo exceto RTL)")
    r.add_argument("--modelo-rtl", default=None, metavar="ID",
                   help="hibrido: modelo dedicado a escrita e correcao de VHDL (src/*.vhd)")
    r.add_argument("--modelo-arquiteto", default=None, metavar="ID",
                   help="hibrido: modelo para decomposicao, plano de evolucao e especificacoes")
    r.add_argument("--modelo-revisor", default=None, metavar="ID",
                   help="hibrido: modelo para revisao estrutural e semantica de contratos")
    r.add_argument("--modelo-orquestrador-testes", default=None, metavar="ID",
                   help="hibrido: modelo para planejamento/orquestracao de expansao dos testbenches")
    r.add_argument("--modelo-testes", default=None, metavar="ID",
                   help="hibrido: modelo para escrita e correcao de codigo Cocotb")
    r.add_argument("--modelo-depurador", default=None, metavar="ID",
                   help="hibrido: modelo para triagem, diagnostico e selecao de causa raiz")
    r.add_argument("--perfil", choices=["auto", *ol.PERFIS], default=None)
    r.add_argument("--iteracoes", type=int, default=12,
                    help="maximo de correcoes restantes (padrao: 12)")
    r.add_argument("--tentativas-revisao-semantica", type=int, default=3,
                   help="maximo de revisoes semanticas por componente (padrao: 3)")
    r.add_argument("--max-chamadas", type=int, default=None, metavar="N",
                   help="para depois de N chamadas desta execucao (padrao: sem teto)")
    r.add_argument("--max-tokens", type=int, default=None, metavar="N",
                   help="para quando entrada+saida desta execucao somarem N tokens")
    r.add_argument("--testes-internos", action="store_true",
                   help="executa camada interna para blocos com dependencias")
    r.add_argument("--max-casos-teste", type=int, default=None,
                   help="maximo de casos Cocotb incrementais por componente "
                        "(padrao: o da sessao original, ou 32)")
    r.add_argument("--max-casos-internos", type=int, default=None,
                   help="maximo de diagnosticos Cocotb internos por componente "
                        "(padrao: o da sessao original, ou 8)")
    r.add_argument("--max-regressoes-oficiais", type=int, default=None, metavar="N",
                   help="maximo de regressoes Cocotb focadas geradas por rodada apos falhas "
                        "do spec-riscv-test (padrao: sem limite; 0 pula a geracao)")
    r.add_argument("--parallel-testes", type=int, default=1,
                   help="candidatos incrementais independentes por lote (padrao: 1)")
    r.add_argument("--executor", choices=["auto", "local", "docker"], default=None)
    r.add_argument("--act", action="store_true",
                   help="ativa ACT4 (riscv-arch-test) como ultima camada apos spec-riscv-test")
    r.add_argument("--act-elfs", metavar="DIR", default=None,
                   help="diretorio com ELFs compilados do ACT4; ativa a ultima camada ACT4")
    r.add_argument("--act-extensoes", metavar="CSV", default=None,
                   help="filtra extensoes ACT4 (ex.: I,M)")
    r.add_argument("--act-referencias", metavar="DIR", default=None,
                   help="diretorio opcional com assinaturas de referencia Sail para o ACT4")
    r.add_argument("--act-no-loop", action="store_true",
                   help="padrao quando --act/--act-elfs esta ativo: realimenta falhas do ACT4 "
                        "no laco de correcao (permite retomar sessao reprovada no ACT4)")
    r.add_argument("--interface", choices=ct.INTERFACES, default="legacy",
                   help="perfil de interface de memoria da CPU: legacy (padrao) ou avalon_mm")
    r.add_argument("--act-blind", action="store_true",
                   help="desativa a realimentacao do ACT4 na retomada (apenas camada cega)")
    r.add_argument("--quartus", action="store_true",
                   help="ativa validacao/correcao Quartus FPGA (permite retomar sessao ja aprovada "
                        "no ACT4 ou reprovada no Quartus)")
    r.add_argument("--quartus-blind", action="store_true",
                   help="ativa Quartus apenas como verificacao final na retomada, sem correcao")
    r.add_argument("--quartus-dispositivo", metavar="PART", default="5CEBA4F23C7",
                   help="dispositivo Cyclone V alvo do Quartus (padrao: 5CEBA4F23C7)")
    r.add_argument("--quartus-iteracoes", type=int, default=6, metavar="N",
                   help="maximo de iteracoes de correcao guiadas pelo Quartus (padrao: 6)")
    r.add_argument("--quartus-relatorio-inicial", metavar="JSON", default=None,
                   help="opcional: reutiliza um relatorio JSON Quartus ja existente na rodada 0")
    r.add_argument("--contratos-dependencias-na-correcao", action="store_true",
                   default=True,
                   help="padrao: inclui os contratos semanticos das dependencias diretas "
                        "ao corrigir um arquivo VHDL pai")
    r.add_argument("--sem-contratos-dependencias-na-correcao",
                   dest="contratos_dependencias_na_correcao", action="store_false",
                   help="desativa a inclusao dos contratos semanticos das dependencias "
                        "diretas ao corrigir um arquivo VHDL pai")
    r.set_defaults(func=cmd_retomar)

    c = sub.add_parser("comparar", help="experimentos lado a lado: veredito, custo, tokens")
    c.add_argument("pastas", nargs="*",
                   help="experimentos ou pastas de experimentos (padrao: experimentos/)")
    c.add_argument("--todas", action="store_true",
                   help="todas as sessoes de cada experimento, nao so a mais recente")
    c.add_argument("--markdown", metavar="ARQUIVO",
                   help="grava a mesma tabela em Markdown (ex.: experimentos/COMPARACAO.md)")
    c.add_argument("--sem-rede", action="store_true",
                   help="nao busca precos no OpenRouter; custo externo sai como ?")
    c.set_defaults(func=cmd_comparar)

    t = sub.add_parser("telemetria",
                       help="por fase: chamadas, tokens, tempo, falhas, recusas e repeticoes")
    t.add_argument("pastas", nargs="*",
                   help="experimentos ou pastas de experimentos (padrao: experimentos/)")
    t.add_argument("--todas", action="store_true",
                   help="todas as sessoes de cada experimento, nao so a mais recente")
    t.add_argument("--detalhado", action="store_true",
                   help="uma linha por fase do rvgen em vez de grupos de fases")
    t.add_argument("--decisoes", action="store_true",
                   help="inclui tabela de decisores, desvios e sobrescritas deterministicas")
    t.add_argument("--markdown", metavar="ARQUIVO",
                   help="grava as mesmas tabelas em Markdown")
    t.add_argument("--json", metavar="ARQUIVO",
                   help="exporta telemetria completa (fases, decisoes e transicoes) em JSON")
    t.add_argument("--sem-rede", action="store_true",
                   help="nao busca precos no OpenRouter; custo externo sai como ?")
    t.set_defaults(func=cmd_telemetria)

    i = sub.add_parser("interfaces",
                       help="codigos de selecao combinados entre blocos (sem IA)")
    i.add_argument("pastas", nargs="*", help="CPUs ou pastas de CPUs (padrao: experimentos/)")
    i.add_argument("--json", action="store_true", help="grava <cpu>/interfaces.json")
    i.set_defaults(func=cmd_interfaces)

    o = sub.add_parser("oraculo-m",
                       help="as 8 operacoes do M nos 256 pares de borda, na entidade cpu (sem IA)")
    o.add_argument("cpus", nargs="+", help="CPUs RV32IM (pasta ou nome em experimentos/)")
    o.set_defaults(func=cmd_oraculo_m)

    a = sub.add_parser("act",
                       help="roda a ultima camada ACT4 (riscv-arch-test) sobre CPUs, sem IA")
    a.add_argument("cpus", nargs="+", help="CPUs (pasta ou nome em experimentos/)")
    a.add_argument("--act-elfs", default=None, metavar="DIR",
                   help="diretorio com ELFs compilados do ACT4 (ou RVGEN_ACT_ELFS)")
    a.add_argument("--extensoes", default=None, metavar="CSV",
                   help="lista CSV de extensoes para filtrar (ex.: I,M)")
    a.add_argument("--testes", default=None, metavar="CSV",
                   help="lista CSV de nomes/stems de ELFs especificos")
    a.add_argument("--referencias", default=None, metavar="DIR",
                   help="diretorio opcional com assinaturas Sail (.reference_output/.sig)")
    a.add_argument("--max-ciclos", type=int, default=100_000,
                   help="limite de ciclos por ELF (padrao: 100000)")
    a.add_argument("--out", default=None, help="diretorio de saida (padrao: out/act4/<cpu>)")
    a.add_argument("--waves", action="store_true", help="grava VCD")
    a.add_argument("--full-trace", action="store_true", help="grava traco completo")
    a.set_defaults(func=cmd_act)

    op = sub.add_parser("otimizar",
                        help="otimizacao PPA guiada por Quartus STA (caminhos criticos/ALMs/latches) + CoreMark")
    op.add_argument("cpu", help="CPU ja aprovada (pasta ou nome em experimentos/)")
    op.add_argument("--saida", default=None, metavar="PASTA",
                    help="pasta destino para a CPU otimizada (padrao: <cpu>_opt)")
    op.add_argument("--in-place", action="store_true",
                    help="edita a CPU diretamente no lugar (sem copiar para <cpu>_opt)")
    op.add_argument("--provedor", choices=list(PROVEDORES), default=None)
    op.add_argument("--modelo", default=None, help="modelo LLM para planejar e reescrever RTL")
    op.add_argument("--objetivo", choices=["coremark", "fmax", "area", "eficiencia"], default=None,
                    help="alvo PPA (padrao: coremark se --coremark-elf informado, senao fmax)")
    op.add_argument("--iteracoes", type=int, default=5,
                    help="numero de rodadas de otimizacao hill-climbing (padrao: 5)")
    op.add_argument("--dispositivo", default="5CEBA4F23C7", metavar="PART",
                    help="dispositivo Cyclone V do Quartus (padrao: 5CEBA4F23C7)")
    op.add_argument("--act-elfs", default=None, metavar="DIR",
                    help="ELFs ACT4 para certificar zero regressao ISA em cada rodada")
    op.add_argument("--act-extensoes", default=None, metavar="CSV",
                    help="extensoes ACT4 (ex.: I,M,F,Zca,Zcf,Zba,Zbb,Zbs,Zicond,Zicsr)")
    op.add_argument("--coremark-elf", default=None, metavar="ELF",
                    help="ELF CoreMark para medir CoreMark/MHz e CoreMark@Fmax em cada rodada")
    op.set_defaults(func=cmd_otimizar)

    m = sub.add_parser("mutacao",
                       help="mutantes de um bloco: quantos os testes de componente e o juiz pegam")
    m.add_argument("cpu", help="CPU aprovada (pasta ou nome em experimentos/)")
    m.add_argument("--bloco", required=True, help="bloco a mutar (ex.: muldiv)")
    m.add_argument("--isa", choices=["rv32i", "rv32im"], default=None,
                   help="ISA do juiz (padrao: a da sessao aprovada)")
    m.add_argument("--juiz-testes", default=None, metavar="LISTA",
                   help="programas do juiz separados por virgula (padrao: a suite inteira)")
    m.add_argument("--paralelo", type=int, default=2, help="mutantes ao mesmo tempo (padrao: 2)")
    m.add_argument("--limite", type=int, default=None, help="so os N primeiros mutantes")
    m.add_argument("--oraculo", default=None, metavar="ARQ",
                   help="teste de referencia sem IA que classifica os sobreviventes "
                        "(ex.: rvgen/oraculo_m.py para blocos do M)")
    m.add_argument("--reaproveitar", action="store_true",
                   help="nao roda os mutantes de novo: aplica --oraculo ao resultado da pasta "
                        "de trabalho")
    m.add_argument("--trabalho", default=None,
                   help="pasta de trabalho (padrao: out/mutacao/<cpu>/<bloco>)")
    m.add_argument("--saida", default=None,
                   help="resumo JSON (padrao: <cpu>/mutacao/<bloco>.json)")
    m.set_defaults(func=cmd_mutacao)

    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
