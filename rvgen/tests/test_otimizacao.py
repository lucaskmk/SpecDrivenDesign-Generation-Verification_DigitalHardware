"""Testes unitários da etapa de otimização PPA (rvgen.otimizacao + telemetria Quartus)."""
from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from rvgen.executor import Execucao
from rvgen.llm import Resposta
from rvgen.otimizacao import (
    extrair_metricas_ppa,
    formatar_pacote_ppa,
    melhorou_ppa,
    otimizar_cpu,
)
from rvgen.quartus import parse_alertas_estruturais, parse_recursos_por_entidade


SAMPLE_FIT_RPT = """
; Fitter Resource Utilization by Entity ;
+-------------------------+-----------------+--------+-----+-----+-----+--------+----------+-----+-----+------+-------+------+------+--------------+-----------+---------+
; Compilation Hierarchy   ; ALMs needed     ; [A]    ; [B] ; [C] ; Mem ; ALUTs  ; Regs     ; I/O ; Bit ; M10K ; DSP   ; Pins ; Virt ; Full         ; Entity    ; Library ;
+-------------------------+-----------------+--------+-----+-----+-----+--------+----------+-----+-----+------+-------+------+------+--------------+-----------+---------+
; |cpu                    ; 6823.6 (1935.1) ; 7443.0 ; 0.0 ; 0.0 ; 0.0 ; 9415 (2806) ; 3731 (620) ; 0 ; 0 ; 0 ; 10 ; 165 ; 0 ; |cpu ; cpu ; work ;
;    |fpu_fma:u_fpu_fma|  ; 1869.1 (1869.1) ; 1898.5 ; 0.0 ; 0.0 ; 0.0 ; 2551 (2551) ; 0 (0) ; 0 ; 0 ; 0 ; 1 ; 0 ; 0 ; |cpu|fpu_fma ; fpu_fma ; work ;
+-------------------------+-----------------+--------+-----+-----+-----+--------+----------+-----+-----+------+-------+------+------+--------------+-----------+---------+
"""


class TestOtimizacaoPPA(unittest.TestCase):
    def test_parse_recursos_e_alertas_quartus(self):
        ents = parse_recursos_por_entidade(SAMPLE_FIT_RPT)
        self.assertEqual(len(ents), 2)
        self.assertEqual(ents[0]["entity"], "cpu")
        self.assertEqual(ents[0]["alms_self"], 1935.1)
        self.assertEqual(ents[1]["entity"], "fpu_fma")
        self.assertEqual(ents[1]["alms_self"], 1869.1)
        self.assertEqual(ents[1]["dsp_blocks"], 1)

        alertas = parse_alertas_estruturais(
            'Warning (10631): VHDL Process Statement warning at fpu_fma.vhd(81): inferring latch(es) for "exp_c"',
            'Info (13166): Latch fpu_fma:u_fpu_fma|exp_c[9] is being clocked by frm_reg[0]',
        )
        self.assertEqual(len(alertas), 2)
        self.assertEqual(alertas[0]["tipo"], "latch")

    def test_melhorou_ppa_objetivos_e_antigaming(self):
        base = {"fmax_mhz": 20.0, "alms": 6800, "latches": 2, "total_mw": 450.0, "coremark_at_fmax": 55.5}
        # Ganho real de CoreMark@Fmax
        ok, _ = melhorou_ppa("coremark", {**base, "fmax_mhz": 45.0, "coremark_at_fmax": 125.0}, base)
        self.assertTrue(ok)
        # Anti-gaming: subiu Fmax inserindo stalls, mas CoreMark@Fmax caiu!
        ok_fake, _ = melhorou_ppa("fmax", {**base, "fmax_mhz": 35.0, "coremark_at_fmax": 48.0}, base)
        self.assertFalse(ok_fake)
        # Eliminacao de latches mantendo CoreMark@Fmax
        ok_latch, _ = melhorou_ppa("coremark", {**base, "latches": 0}, base)
        self.assertTrue(ok_latch)
        # Area
        ok_area, _ = melhorou_ppa("area", {**base, "alms": 5500, "fmax_mhz": 19.0}, base)
        self.assertTrue(ok_area)
        # Eficiencia
        ok_eff, _ = melhorou_ppa("eficiencia", {**base, "total_mw": 350.0}, base)
        self.assertTrue(ok_eff)

    def test_otimizar_cpu_rollback_act4_e_aceita_melhoria(self):
        class _ClienteOpt:
            provedor = "openrouter"
            modelo = "stub-opt"
            def __init__(self):
                self.rodada = 0

            def conversar(self, mensagens, *, schema=None, temperatura=None):
                if schema is not None:
                    self.rodada += 1
                    return Resposta(
                        texto=json.dumps({
                            "strategy": f"Pipeline fpu_fma (try {self.rodada})",
                            "rationale": "Break 42-level combinational FMA path and remove latches",
                            "target_files": ["src/fpu_fma.vhd", "src/cpu.vhd"],
                            "expected_effect": "Double Fmax preserving integer CoreMark/MHz",
                        }),
                        provedor="openrouter", modelo="stub-opt",
                        tokens_entrada=10, tokens_saida=10, segundos=0.01,
                    )
                prompt = mensagens[-1]["content"]
                tag = "-- bad_act4" if self.rodada == 1 else "-- pipelined_ok"
                if "Rewrite `src/fpu_fma.vhd`" in prompt:
                    vhdl = f"```vhdl\nentity fpu_fma is end entity fpu_fma;\narchitecture rtl of fpu_fma is begin\n{tag}\nend architecture rtl;\n```"
                else:
                    vhdl = f"```vhdl\nentity cpu is end entity cpu;\narchitecture rtl of cpu is begin\n{tag}\nend architecture rtl;\n```"
                return Resposta(texto=vhdl, provedor="openrouter", modelo="stub-opt",
                                tokens_entrada=10, tokens_saida=10, segundos=0.01)

        class _ExecOpt:
            nome = "local"
            def rodar(self, pasta, *, json_saida, workdir, build_root, casos=None, etapa="rv32i", **kw):
                json_saida.parent.mkdir(parents=True, exist_ok=True)
                rel = {"status": "passed", "executed": 48, "passed": 48, "failed": 0, "results": []}
                json_saida.write_text(json.dumps(rel), encoding="utf-8")
                return Execucao(comando=["spec-riscv-test"], codigo=0, relatorio=rel,
                                saida="", segundos=0.1, json_path=json_saida)

            def rodar_act(self, pasta, *, act_elfs, json_saida, workdir, build_root, extensoes=None, **kw):
                src = (Path(pasta) / "src/fpu_fma.vhd").read_text(encoding="utf-8")
                ok = "-- bad_act4" not in src
                json_saida.parent.mkdir(parents=True, exist_ok=True)
                rel = {
                    "status": "passed" if ok else "failed",
                    "executed": 10, "passed": 10 if ok else 9, "failed": 0 if ok else 1,
                    "results": [] if ok else [{"test": "rv32i__F__F-fmadd.s-00", "status": "failed",
                                               "act_failure": {"observed": "0x0", "expected": "0x1"}}],
                }
                json_saida.write_text(json.dumps(rel), encoding="utf-8")
                return Execucao(comando=["spec-riscv-act"], codigo=0 if ok else 1, relatorio=rel,
                                saida="", segundos=0.1, json_path=json_saida)

            def rodar_quartus(self, pasta, *, saida_dir, dispositivo="5CEBA4F23C7", **kw):
                src = (Path(pasta) / "src/fpu_fma.vhd").read_text(encoding="utf-8")
                opt = "-- pipelined_ok" in src
                saida_dir.mkdir(parents=True, exist_ok=True)
                rpt = saida_dir / "report.json"
                rel = {
                    "status": "passed", "compiles": True, "device": dispositivo, "elapsed_s": 0.2,
                    "fmax_mhz": 48.0 if opt else 19.76,
                    "worst_setup_slack_ns": -0.8 if opt else -30.606,
                    "alms": 6100 if opt else 6824, "alms_percent": 33.0 if opt else 37.0,
                    "registers": 3950 if opt else 3731, "dsp_blocks": 10,
                    "total_mw": 410.0 if opt else 456.54, "core_dynamic_mw": 190.0 if opt else 233.86,
                    "critical_paths": [{"slack_ns": -30.606, "data_delay_ns": 50.38, "logic_levels": 42,
                                        "entities": ["fpu_fma"], "from_node": "a", "to_node": "b"}],
                    "resources_by_entity": [{"entity": "fpu_fma", "alms_self": 1869.1,
                                             "aluts_self": 2551, "registers_self": 0, "dsp_blocks": 1, "m10k": 0}],
                    "structural_warnings": [] if opt else [{"tipo": "latch", "id": "10631", "mensagem": "latch exp_c"}],
                    "errors": [], "report": str(rpt),
                }
                rpt.write_text(json.dumps(rel), encoding="utf-8")
                return rel

        def _cm_stub(pasta, elf, out_dir, fmax_mhz):
            return {"status": "passed", "coremark_per_mhz": 2.7778, "elapsed_cycles": 359998}

        with tempfile.TemporaryDirectory() as d:
            orig = Path(d) / "cpu_orig"
            dest = Path(d) / "cpu_opt"
            (orig / "src").mkdir(parents=True)
            (orig / "src/cpu.vhd").write_text("entity cpu is end entity cpu;\n", encoding="utf-8")
            (orig / "src/fpu_fma.vhd").write_text("entity fpu_fma is end entity fpu_fma;\n", encoding="utf-8")

            res = otimizar_cpu(
                pasta_origem=orig, pasta_destino=dest,
                cliente=_ClienteOpt(), executor=_ExecOpt(),
                isa="rv32i", microarquitetura="pipeline",
                objetivo="coremark", iteracoes=2,
                act_elfs=Path(d), coremark_elf=Path(d) / "cm.elf",
                relatar=lambda _: None, rodar_coremark_fn=_cm_stub,
            )
            self.assertEqual(res.aceitas, 1)
            self.assertEqual(res.baseline["fmax_mhz"], 19.76)
            self.assertEqual(res.melhor["fmax_mhz"], 48.0)
            self.assertEqual(res.baseline["latches"], 1)
            self.assertEqual(res.melhor["latches"], 0)
            self.assertGreater(res.melhor["coremark_at_fmax"], res.baseline["coremark_at_fmax"])
            self.assertEqual(res.historico[0]["status"], "rollback_act4")
            self.assertEqual(res.historico[1]["status"], "aceito")
            # Original CPU untouched!
            self.assertNotIn("-- pipelined_ok", (orig / "src/fpu_fma.vhd").read_text(encoding="utf-8"))
            self.assertIn("-- pipelined_ok", (dest / "src/fpu_fma.vhd").read_text(encoding="utf-8"))
            self.assertTrue(res.relatorio_md.is_file())
            self.assertTrue(res.historico_json.is_file())


if __name__ == "__main__":
    unittest.main()
