"""Cocotb microbenchmark suite to probe 5-stage pipeline microarchitecture via public `cpu` ports.

Measures exact cycle counts, PC stall patterns, forwarding paths (EX/MEM->EX, MEM/WB->EX,
WB->ID, store-data forwarding), load-use stall cycles, branch/jump flush penalty,
speculative-store suppression, and iterative divider latency — without inspecting internal signals.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, ReadWrite, RisingEdge, Timer

from rvgen.riscv_asm import assemble_rv32imb_zicond

MASK32 = 0xFFFFFFFF
TOHOST = 0x00001000
SENTINEL = 0x00001004
DATA_ADDR = 0x00001020


def _word(mem: dict[int, int], addr: int) -> int:
    return sum(mem.get(addr + i, 0) << (8 * i) for i in range(4))


def _store(mem: dict[int, int], addr: int, width: int, val: int) -> None:
    count = (1, 2, 4)[width] if width in (0, 1, 2) else 4
    for i in range(count):
        mem[addr + i] = (val >> (8 * i)) & 0xFF


def _init_mem(rom: dict[int, int], data_words: dict[int, int] | None = None) -> dict[int, int]:
    mem: dict[int, int] = {}
    for pc, word in rom.items():
        for i in range(4):
            mem[pc + i] = (word >> (8 * i)) & 0xFF
    for addr, word in (data_words or {}).items():
        for i in range(4):
            mem[addr + i] = (word >> (8 * i)) & 0xFF
    return mem


async def _run_program(
    dut,
    asm: str,
    *,
    data_words: dict[int, int] | None = None,
    max_cycles: int = 500,
) -> dict:
    rom = assemble_rv32imb_zicond(asm, exigir_labels_controle=True)
    mem = _init_mem(rom, data_words)

    dut.rst.value = 1
    dut.instr_data.value = 0
    dut.data_read_data.value = 0
    await Timer(1, unit="ns")
    for _ in range(3):
        await RisingEdge(dut.clk)
    dut.rst.value = 0

    pcs: list[int] = []
    stalls = 0
    prev_pc: int | None = None
    sentinel_written = False
    tohost_val: int | None = None
    tohost_cycle: int | None = None
    n_insns_rom = len(rom)

    for cycle in range(1, max_cycles + 1):
        await FallingEdge(dut.clk)
        pc = int(dut.instr_addr.value) & MASK32
        dut.instr_data.value = _word(mem, pc)

        await ReadWrite()
        addr = int(dut.data_addr.value) & MASK32
        dut.data_read_data.value = _word(mem, addr & ~3)

        await ReadWrite()
        wr = int(dut.data_write.value)
        width = int(dut.data_width.value)
        waddr = int(dut.data_addr.value) & MASK32
        wval = int(dut.data_write_data.value) & MASK32

        await RisingEdge(dut.clk)
        if prev_pc is not None and pc == prev_pc:
            stalls += 1
        prev_pc = pc
        pcs.append(pc)

        if wr:
            _store(mem, waddr, width, wval)
            if waddr == SENTINEL:
                sentinel_written = True
            if waddr == TOHOST:
                tohost_val = wval
                tohost_cycle = cycle
                break

    return {
        "cycles": tohost_cycle,
        "tohost_val": tohost_val,
        "stalls": stalls,
        "sentinel_written": sentinel_written,
        "rom_insns": n_insns_rom,
        "pcs_sample": [hex(p) for p in pcs[:24]],
        "timed_out": tohost_cycle is None,
    }


def _build_probes() -> list[tuple[str, str, int, dict[int, int] | None]]:
    """Return list of (name, asm, expected_tohost, init_data_words).

    Every probe finishes by storing its computed checksum into TOHOST (0x1000)
    followed by `halt: jal x0, halt` and NOPs so speculative fetches are harmless.
    """
    footer = """
        lui x31, 1
        sw x10, 0(x31)
    halt:
        jal x0, halt
        addi x0, x0, 0
        addi x0, x0, 0
        addi x0, x0, 0
    """

    # 1. Baseline: 16 independent ADDIs (tests steady-state CPI and pipeline fill latency)
    indep_body = "\n".join(f"addi x{(i % 20) + 1}, x0, {i + 1}" for i in range(16))
    p_indep = indep_body + "\naddi x10, x0, 42\n" + footer

    # 2. EX/MEM -> EX forwarding on rs1: 16 back-to-back dependent ADDs (x10 = 16)
    ex_rs1_body = "addi x10, x0, 0\naddi x1, x0, 1\n" + "\n".join("add x10, x10, x1" for _ in range(16))
    p_ex_rs1 = ex_rs1_body + footer

    # 3. EX/MEM -> EX forwarding on rs2: 16 back-to-back dependent ADDs using rs2 (x10 = 16)
    ex_rs2_body = "addi x10, x0, 0\naddi x1, x0, 1\n" + "\n".join("add x10, x1, x10" for _ in range(16))
    p_ex_rs2 = ex_rs2_body + footer

    # 4. MEM/WB -> EX forwarding (1 independent insn gap) + priority (EX/MEM beats MEM/WB)
    # 8 pairs: x1 = 10; x1 = 20; add x10, x10, x1 -> must add 20 each time -> x10 = 160
    mem_wb_prio = "addi x10, x0, 0\n"
    for _ in range(8):
        mem_wb_prio += (
            "addi x1, x0, 10\n"
            "addi x1, x0, 20\n"
            "add x10, x10, x1\n"
        )
    p_mem_wb_prio = mem_wb_prio + footer

    # 5. WB -> ID register-file bypass (2 independent insns between producer and consumer)
    # 8 blocks: producer writes x1, 2 independent ops, consumer reads x1 in ID while WB writes x1
    wb_id = "addi x10, x0, 0\n"
    for k in range(1, 9):
        wb_id += (
            f"addi x1, x0, {k}\n"
            "addi x2, x0, 1\n"
            "addi x3, x0, 2\n"
            "add x10, x10, x1\n"
        )
    p_wb_id = wb_id + footer  # sum 1..8 = 36

    # 6. Store-data forwarding (producer immediately before SW)
    p_store_fwd = """
        lui x31, 1
        addi x10, x0, 0x123
        sw x10, 0(x31)
    halt:
        jal x0, halt
        addi x0, x0, 0
        addi x0, x0, 0
    """

    # 7. Load-Use hazard: 8 consecutive (LW x1, 0x20(x31); ADD x10, x10, x1)
    # Initial RAM[0x1020] = 7 -> expected x10 = 56.
    lu_body = "lui x31, 1\naddi x10, x0, 0\n"
    for _ in range(8):
        lu_body += "lw x1, 32(x31)\nadd x10, x10, x1\n"
    p_load_use = lu_body + "sw x10, 0(x31)\nhalt:\njal x0, halt\naddi x0, x0, 0\naddi x0, x0, 0\n"

    # 8. Branch flush + speculative store suppression: 8 taken BEQs, each followed by SW to SENTINEL (0x1004)
    br_body = "lui x31, 1\naddi x10, x0, 0\naddi x2, x0, 0x55\n"
    for k in range(8):
        br_body += (
            f"beq x0, x0, tgt_{k}\n"
            "sw x2, 4(x31)\n"
            "sw x2, 4(x31)\n"
            f"tgt_{k}:\n"
            "addi x10, x10, 1\n"
        )
    p_branch = br_body + "sw x10, 0(x31)\nhalt:\njal x0, halt\naddi x0, x0, 0\naddi x0, x0, 0\n"

    # 9. Iterative divider latency: 4 back-to-back DIV / REM operations
    # 100 / 7 = 14, 100 % 7 = 2, -100 / 7 = -14, -100 % 7 = -2
    # sum = 14 + 2 + (-14) + (-2) + 99 = 99
    p_div = """
        addi x1, x0, 100
        addi x2, x0, 7
        addi x3, x0, -100
        div x4, x1, x2
        rem x5, x1, x2
        div x6, x3, x2
        rem x7, x3, x2
        add x10, x4, x5
        add x10, x10, x6
        add x10, x10, x7
        addi x10, x10, 99
    """ + footer

    # 10. JAL flush penalty (detects ID-stage vs EX-stage JAL resolution)
    jal_body = "lui x31, 1\naddi x10, x0, 0\naddi x2, x0, 0x55\n"
    for k in range(8):
        jal_body += (
            f"jal x0, jtgt_{k}\n"
            "sw x2, 4(x31)\n"
            "sw x2, 4(x31)\n"
            f"jtgt_{k}:\n"
            "addi x10, x10, 1\n"
        )
    p_jal = jal_body + "sw x10, 0(x31)\nhalt:\njal x0, halt\naddi x0, x0, 0\naddi x0, x0, 0\n"

    # 11. MUL latency (detects 1-cycle EX vs multicycle MUL)
    # 3 * 5 = 15, 15 * 2 = 30, 30 * 3 = 90, 90 * 2 = 180
    p_mul = """
        addi x1, x0, 3
        addi x2, x0, 5
        addi x3, x0, 2
        mul x4, x1, x2
        mul x5, x4, x3
        mul x6, x5, x1
        mul x10, x6, x3
    """ + footer

    return [
        ("indep_16", p_indep, 42, None),
        ("fwd_ex_rs1_16", p_ex_rs1, 16, None),
        ("fwd_ex_rs2_16", p_ex_rs2, 16, None),
        ("fwd_mem_wb_prio_8", p_mem_wb_prio, 160, None),
        ("bypass_wb_id_8", p_wb_id, 36, None),
        ("fwd_store_data", p_store_fwd, 0x123, None),
        ("load_use_8", p_load_use, 56, {DATA_ADDR: 7}),
        ("branch_flush_8", p_branch, 8, None),
        ("jal_flush_8", p_jal, 8, None),
        ("mul_4", p_mul, 180, None),
        ("div_rem_4", p_div, 99, None),
    ]


@cocotb.test()
async def run_pipeline_microbenchmarks(dut):
    out_path = Path(os.environ["PIPE_AUDIT_REPORT"])
    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    results: dict[str, dict] = {}
    for name, asm, expected, init_data in _build_probes():
        res = await _run_program(dut, asm, data_words=init_data, max_cycles=600)
        res["expected"] = expected
        res["correct"] = (not res["timed_out"]) and (res["tohost_val"] == (expected & MASK32))
        if name in ("branch_flush_8", "jal_flush_8"):
            res["correct"] = res["correct"] and (not res["sentinel_written"])
        results[name] = res

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(results, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    failed = [k for k, v in results.items() if not v["correct"]]
    assert not failed, f"Microbenchmarks falharam: {failed}"
