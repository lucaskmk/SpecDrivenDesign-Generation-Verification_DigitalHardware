# Bug da cascata em `revise_dependencia` (revisão semântica de contratos)

Registrado em 2026-12-14 durante a bateria comparativa RV32I com 14 modelos no OpenRouter.

## Sintoma observado

Cinco sessões ficaram presas em loop durante a revisão semântica do contrato do topo (`cpu`), re-revisando e re-aprovando os mesmos blocos filhos repetidas vezes sem avançar o próprio `cpu.comp_spec.txt` (e sem gerar VHDL, ou reabrindo dependências já aprovadas em VHDL):

| Experimento | Modelo | Efeito observado |
|---|---|---|
| `experimentos/rv32i_sonnet55_1` | `anthropic/claude-sonnet-5.5` | 8 voltas em `cpu`; re-aprovou `control_unit` 8×, `alu` 8×, `load_store_unit` 6×, `branch_unit` 4×; `0/8` VHDL escrito (~$9.08 gastos) |
| `experimentos/rv32i_haiku55_1` | `anthropic/claude-haiku-5.5` | `6/7` blocos já aprovados; estourou teto de 150 chamadas re-revisando dependências (`alu` 4×, `control_unit` 4×) |
| `experimentos/rv32i_glm54_1` | `z-ai/glm-5.4` | 4 voltas em `cpu`; `alu` e `control_unit` re-aprovados 4×; `0/7` VHDL escrito (~$3.41 gastos) |
| `experimentos/rv32i_qwen4_max_1` | `qwen/qwen4-max` | 2 voltas seguidas em `cpu`; `regfile` e `control` re-aprovados 3×; `0/7` VHDL escrito (~$2.01 gastos) |
| `experimentos/rv32i_qwen4_35b_1` | `qwen/qwen4-35b-a3b` | `6/7` blocos já aprovados; 2 voltas re-revisando `alu` e `ctrl` já congelados |

No caso mais nítido (`rv32i_sonnet55_1`), as tentativas 3, 4, 5, 7 e 8 de `cpu` apontavam exatamente o mesmo erro interno na tabela de testes `T2 Layout B` de `cpu.comp_spec.txt` — o arquivo `cpu.comp_spec.txt` nunca chegava a ser editado.

## Causa raiz

Em `rvgen/agente.py` (`_revisar_dependencias_citadas` e `_validar_especificacao_por_agente`), três fatores combinados criavam o loop:

1. **Roteamento por regex larga demais:** após a LLM revisora responder `REVISE` + texto livre, uma regex verificava apenas se o texto continha `contradic*` / `inconsisten*` / `conflit*` / `ambig*` **em qualquer frase** e citava o nome de algum bloco filho (`alu`, `control_unit`, etc.). Mesmo quando o revisor dizia *"`cpu` contradiz `alu`, que está correto"*, o `rvgen` culpava `alu`.
2. **`continue` pulando a edição do bloco pai:** quando `_revisar_dependencias_citadas` retornava `True`, o laço executava `continue` sem chamar `_revisar_especificacao(bloco, ...)`. Na tentativa seguinte, o revisor recebia o mesmo `cpu.comp_spec.txt` intocado e repetia a mesma crítica.
3. **Sem limite de re-revisões nem proteção a blocos congelados:** o conjunto `_dependencias_semanticas_revisadas` era apenas populado para regeração posterior, nunca consultado para impedir re-revisar a mesma dependência 8× ou reabrir dependências já aprovadas em `componentes_aprovados/*.json`.

## Correção aplicada (`rvgen/agente.py`)

1. **Decisão explícita da LLM revisora (`REVISE_DEPENDENCY`):** o prompt de `_validar_especificacao_por_agente` passou a oferecer explicitamente `APPROVED`, `REVISE` (editar este bloco — inclusive quando este bloco contradiz uma dependência válida) e `REVISE_DEPENDENCY <dep1[, dep2]>` (somente quando o erro está dentro da dependência nomeada e elegível). A regex cega sobre texto livre foi removida.
2. **Teto flexível de 2× por dependência (`MAX_REVISOES_DEPENDENCIA_SEMANTICA = 2`):** durante a validação de um bloco, cada dependência pode ser encaminhada no máximo 2 vezes (permite resolver dois conflitos legítimos distintos sem abrir margem para loops infinitos).
3. **Proteção a dependências já congeladas:** blocos com registro em `componentes_aprovados/<bloco>.json` não são elegíveis para `REVISE_DEPENDENCY`; o bloco pai precisa se adaptar à dependência já verificada.
4. **Fallback determinístico + telemetria:** se o revisor pedir `REVISE_DEPENDENCY` para uma dependência inválida, congelada ou que atingiu o limite de 2×, o `rvgen` faz fallback automático para revisar o próprio bloco pai e registra `sobrescrita` (`dependencia_invalida`, `dependencia_congelada` ou `limite_revisoes_dependencia`) no evento `decisao`.

## Cobertura de testes

Testes unitários adicionados em `rvgen/tests/test_agente.py`:
- `test_revise_em_cpu_citando_dependencia_nao_dispara_cascata`
- `test_revise_dependency_explicito_permite_ate_duas_vezes_e_depois_cai_em_cpu`
- `test_revise_dependency_bloqueia_dependencia_ja_congelada`

## Impacto experimental / comparabilidade

- As execuções em que `revise_dependencia = 0` (`gpt-6-luna`, `gpt-6.1-terra`, `grok-4.3`, `gemini-4-hydrogen`, `mistral-large-4-0`, `kimi-k2.7-code`, `deepseek-v4-pro`, `minimax-m4`) não entraram no caminho bugado.
- Para tabelas definitivas do artigo, todas as execuções comparadas na mesma tabela devem usar o mesmo commit do `rvgen` após esta correção (pois a linha de instrução `REVISE_DEPENDENCY` foi adicionada ao prompt do revisor para blocos com dependências).
