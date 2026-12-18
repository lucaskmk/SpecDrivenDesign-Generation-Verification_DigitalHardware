# Camada de Síntese FPGA e Laço de Correção Quartus (`--quartus`)

## Motivação

A aprovação funcional completa (`48/48` no `spec-riscv-test` + `194/194` no ACT4 +
CoreMark) não garante, por si só, **sintetizabilidade física em FPGA**. Na Etapa 5
(`RV32IMFCB + Zicond + Zicsr`), `openai/gpt-6.1-terra` atingiu `194/194` no ACT4
implementando FMA com um acumulador combinacional exato de **556 bits**
(`fp_arithmetic.vhd`), o que falhou no *Fitter* da Cyclone V (`5CEBA4F23C7`) com
`Error (170065)` (cadeia de carry maior que a altura de uma coluna de LABs).

A opção opt-in `--quartus` adiciona a compilação nativa no **Quartus Prime Lite
25.1** (Síntese + Fitter + Timing Analyzer + Power Analyzer) após a aprovação
funcional, com laço fechado de correção para transformar RTL "de simulação" em
RTL fisicamente sintetizável sem perder conformidade funcional.

---

## Como funciona

1. **Rodada 0 (`quartus`):** compila `src/*.vhd` no Quartus nativo
   ([`rvgen/quartus.py`](../rvgen/quartus.py)) visando Cyclone V (`5CEBA4F23C7`,
   clock alvo 50 MHz, VHDL-2008) — ou reutiliza um relatório JSON pré-existente
   via `--quartus-relatorio-inicial`.
2. **Laço de correção (`--quartus`, até `--quartus-iteracoes`, padrão 6):**
   - Extrai erros estruturados do `compile.log` (`Analysis & Synthesis`, `Fitter`,
     `Timing Analyzer`), identifica a entidade citada e anexa orientação de
     hardware FPGA para erros de cadeia de carry/recursos (`170065` / `11802`).
   - Escolhe o arquivo VHDL alvo e reescreve o bloco preservando portas.
   - **Quatro portões em cascata com rollback automático:**
     1. Testes Cocotb existentes do bloco modificado + integração da CPU.
     2. `spec-riscv-test` (`48/48`, zero regressão).
     3. **Quartus Prime Lite** (Síntese + Fitter + Timing/Power).
     4. **ACT4 completo (`194/194`, quando `--act-elfs` está ativo):** se o novo
        RTL já cabe na FPGA mas apresenta divergências de canto no ACT4, o laço
        acessa automaticamente o polimento `_corrigir_act` sobre o RTL sintetizável
        e re-confirma o Quartus ao final.
3. **Retomada pós-aprovação funcional:** `rvgen retomar ... --quartus` permite
   retomar uma sessão que já terminou como `aprovado` (ou `reprovado_quartus`),
   preservando o resultado anterior em `resultado_pre_quartus.json`.

---

## Uso via CLI

```bash
# Retomar uma CPU aprovada no ACT4 que falhou no Fitter do Quartus
RVGEN_SPECS_DIR=iteracoes/etapa-5-rv32imfcb/specs \
python -m rvgen retomar experimentos/pipe5_rv32imfcb_from_pipe5_gpt61_terra_1 \
  sessao-20261216-194635 \
  --provedor openrouter --modelo openai/gpt-6.1-terra \
  --quartus \
  --quartus-relatorio-inicial out/quartus_etapa5_rv32imfcb/pipe5_rv32imfcb_from_pipe5_gpt61_terra_1.json \
  --contratos-dependencias-na-correcao
```

Flags disponíveis:
- `--quartus`: ativa validação + laço de correção Quartus (opt-in; desligado por padrão).
- `--quartus-blind`: apenas valida no Quartus sem laço de correção.
- `--quartus-dispositivo PART`: dispositivo alvo (padrão `5CEBA4F23C7`).
- `--quartus-iteracoes N`: limite de rodadas Quartus (padrão `6`).
- `--quartus-relatorio-inicial JSON`: reutiliza um relatório JSON Quartus já gerado na rodada 0.
