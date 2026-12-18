# Realimentação do ACT4 no laço de correção (padrão com `--act` / `--act-elfs`)

## Motivação

No protocolo original do `rvgen`, o `spec-riscv-test` (`rv32ui + rv32um`, 48 programas)
era o único juiz com laço de correção, enquanto o **ACT4 (`spec-riscv-act`)** rodava
apenas uma vez ao final como camada **cega (*blind*)** sem retroalimentação.

Esse modo *blind* é valioso cientificamente porque mede a conformidade ISA obtida
unicamente a partir da especificação Markdown + testes unitários Cocotb + suíte
base `I+M` (por exemplo, na Etapa 5 `RV32IMFCB+Zicond+Zicsr`, `google/gemini-4-hydrogen`
atingiu **194/194 ACT4 *blind***).

Porém, conforme a ISA cresce além de `I+M` (`F`, `Zca`, `Zcf`, `Zba`, `Zbb`, `Zbs`,
`Zicond`, `Zicsr`), o modo exclusivamente *blind* cria uma assimetria: o agente
recebe feedback determinístico de CPU inteira para `I+M`, mas não tem nenhuma
oportunidade de correção para bugs pontuais nas demais extensões (como os 9 cantos
de FMA no `gpt-6.1-terra` — corrigidos de `185/194` para **`194/194`** em 1 iteração
e `$0,13` — ou os bugs isolados no `gpt-6-luna`).

Para unir rigor experimental (preservar sempre a métrica *blind* na rodada 0) com
o fluxo realista de verificação em hardware (*closed-loop*), a **realimentação do
ACT4 agora é o padrão** sempre que `--act` ou `--act-elfs` está ativo. Para rodar
no modo estritamente *blind* (sem correção pós-ACT4), basta passar `--act-blind`
(`--act-no-loop` permanece aceito como alias explícito).

---

## Como funciona

### 1. Diagnóstico estruturado do ACT4 (sem recompilar ELFs)

Os ELFs auto-verificáveis gerados pelo framework ACT4 já gravam os detalhes da
primeira falha na RAM virtual, a partir do símbolo `begin_failure_scratch`
(rotina `failedtest_saveresults_common`).

Quando `tohost != 1` (FAIL), o testbench [`tb_riscv.py`](../spec-riscv-test/spec_riscv_test/tb_riscv.py)
extrai automaticamente o bloco `act_failure` para o `report.json`:

- `kind`: categoria da divergência (`int`, `fp`, `fflags` ou `trap`);
- `pc`: endereço exato da instrução sob teste que falhou;
- `instruction`: palavra de instrução (16 ou 32 bits);
- `reg`: registrador de destino (quando `kind` é `int` ou `fp`);
- `observed` e `expected`: valores hexadecimal observado vs. esperado;
- `case`: identificador textual do coverpoint/bin do ACT4 (ex.: `"test: 6446; cg: F_fmadd.s_cg; cp: cr_fs1_fs3_edges_frm4; bin: ..."`).

Em seguida, [`act.py`](../spec-riscv-test/spec_riscv_test/act.py) anexa um trecho
curto de disassembly ao redor de `act_failure.pc` (`act_failure.disasm`) usando
`riscv64-unknown-elf-objdump` (se disponível no ambiente). Quando a falha ocorre por
erro de runtime do simulador (ex.: `ghdl:error: bound check failure` sem escrita em
`tohost`), `_evidencia_act` extrai automaticamente essas linhas de `sim.log`.

### 2. Fluxo do laço ACT4 (padrão)

Ativo por padrão sempre que `--act-elfs` (ou `--act` com `RVGEN_ACT_ELFS`) é passado
em `rvgen gerar` ou `rvgen retomar` (desativável com `--act-blind`):

1. **Linha de base *blind* (rodada 0):** roda o ACT4 completo (ou reutiliza o
   `report.json` *blind* existente em uma retomada pós-ACT4) e registra
   `placar_blind` antes de qualquer intervenção.
2. **Seleção focada (feedback rápido):** em vez de re-simular os 194 ELFs a cada
   rodada (~5–30 min), seleciona até **3 testes representativos** (priorizando 1
   por extensão com falha e, em seguida, famílias distintas de instrução),
   reduzindo cada ciclo de feedback para poucos segundos.
3. **Localização e reescrita:** fornece ao depurador/RTL o resumo por extensão
   + `act_failure` + disassembly + contratos de interface, escolhe o arquivo
   VHDL alvo e reescreve o bloco.
4. **Três portões pós-edição com rollback automático:**
   - **(a) Testes de componente e integração:** re-executa a suíte Cocotb do
     bloco modificado e da CPU; qualquer regressão desfaz a alteração.
   - **(b) Re-execução focada do ACT4:** se o placar nos testes focados piorar
     (ou falhar compilação), desfaz a alteração.
   - **(c) Zero regressão no `spec-riscv-test`:** sempre que o foco melhorar ou
     passar, valida a suíte oficial `I+M` (`48/48`); se regredir, desfaz.
5. **Escalonamento para certificação completa:**
   - Quando todos os testes focados passam, roda as demais falhas ACT4 pendentes.
   - Somente quando todas as falhas anteriores forem zeradas, executa a **suíte
     ACT4 completa** (ex.: `194/194`) para certificar ausência de regressões.

### 3. Retomada de sessões já encerradas como `reprovado_act`

Por segurança, `rvgen retomar` normalmente recusa sessões que já possuem
`resultado.json`. Quando `--act-no-loop` é passado explicitamente sobre uma
sessão com `"veredito": "reprovado_act"`:

1. O `resultado.json` original (*blind*) é copiado para `resultado_blind.json`
   para preservar permanentemente a medição *blind*.
2. Os blocos aprovados e o `spec-riscv-test` (`48/48`) são reutilizados sem
   reexecução desnecessária.
3. O laço ACT4 inicia imediatamente sobre a lista de falhas do relatório *blind*.

---

## Uso via CLI

### Geração nova com ACT4 no loop (padrão)

```bash
RVGEN_SPECS_DIR=iteracoes/etapa-5-rv32imfcb/specs \
python -m rvgen gerar minha_cpu \
  --provedor openrouter --modelo openai/gpt-6.1-terra \
  --testes-componentes --gates-componentes --regressoes-componentes \
  --act-elfs .venv/opt/riscv-arch-test/work/spechdl_rv32imfcb_zicond_zicsr/elfs \
  --act-extensoes I,M,F,Zca,Zcf,Zba,Zbb,Zbs,Zicond,Zicsr
```

*(Para rodar apenas a avaliação cega sem correção pós-ACT4, acrescente `--act-blind`.)*

### Retomada de uma sessão `reprovado_act`

```bash
RVGEN_SPECS_DIR=iteracoes/etapa-5-rv32imfcb/specs \
python -m rvgen retomar experimentos/pipe5_rv32imfcb_from_pipe5_gpt61_terra_1 \
  sessao-20261216-194635 \
  --provedor openrouter --modelo openai/gpt-6.1-terra \
  --contratos-dependencias-na-correcao
```

---

## Campos registrados no `resultado.json`

Em `resultado.json`, o bloco `act` passa a registrar:

```json
"act": {
  "modo": "closed_loop",
  "veredito": "aprovado",
  "aprovado": true,
  "placar_blind": "185/194 casos",
  "placar": "194/194 casos",
  "iteracoes_act": 2,
  "segundos": 412.5,
  "extensoes": ["I", "M", "F", "Zca", "Zcf", "Zba", "Zbb", "Zbs", "Zicond", "Zicsr"],
  "relatorio": ".rvgen/sessao-.../spec-riscv-act/act4-it02-completa/report.json"
}
```

Com `--act-blind`, `"modo"` permanece `"blind"`, `"iteracoes_act"` é `0` e o
ACT4 roda apenas uma vez ao final sem realimentação.
