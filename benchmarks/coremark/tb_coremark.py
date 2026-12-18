"""Cocotb virtual ROM/RAM testbench for CoreMark with cycle-accurate markers."""
from __future__ import annotations

import json
import os
from pathlib import Path

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, ReadWrite, RisingEdge, Timer

from spec_riscv_test.elf import load

MASK32 = 0xFFFFFFFF


def _word(memory: dict[int, int], address: int) -> int:
    return (
        memory.get(address, 0)
        | (memory.get(address + 1, 0) << 8)
        | (memory.get(address + 2, 0) << 16)
        | (memory.get(address + 3, 0) << 24)
    )


def _store(memory: dict[int, int], address: int, width: int, value: int) -> None:
    if width == 2:
        memory[address] = value & 0xFF
        memory[address + 1] = (value >> 8) & 0xFF
        memory[address + 2] = (value >> 16) & 0xFF
        memory[address + 3] = (value >> 24) & 0xFF
    elif width == 1:
        memory[address] = value & 0xFF
        memory[address + 1] = (value >> 8) & 0xFF
    elif width == 0:
        memory[address] = value & 0xFF
    else:
        raise AssertionError(f"largura de escrita invalida da CPU: {width}")


@cocotb.test()
async def run_coremark(dut):
    cfg = json.loads(Path(os.environ["SPECHDL_COREMARK_CONFIG"]).read_text(encoding="utf-8"))
    report_path = Path(cfg["report"])
    program = load(cfg["elf"])

    tohost = program.symbols.get("tohost")
    mark_addr = program.symbols.get("coremark_mark")
    crcs_addr = program.symbols.get("coremark_crcs")
    iter_addr = program.symbols.get("coremark_iterations")
    if tohost is None or mark_addr is None:
        raise AssertionError("ELF CoreMark nao define tohost / coremark_mark")

    memory = dict(program.memory)
    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    dut.rst.value = 1
    dut.instr_data.value = 0
    dut.data_read_data.value = 0
    await Timer(1, unit="ns")
    for _ in range(3):
        await RisingEdge(dut.clk)
    dut.rst.value = 0

    max_cycles = int(cfg["max_cycles"])
    start_cycle: int | None = None
    stop_cycle: int | None = None

    for cycle in range(1, max_cycles + 1):
        await FallingEdge(dut.clk)
        pc = int(dut.instr_addr.value) & MASK32
        dut.instr_data.value = _word(memory, pc)

        await ReadWrite()
        addr = int(dut.data_addr.value) & MASK32
        dut.data_read_data.value = _word(memory, addr & ~3)

        await ReadWrite()
        write = int(dut.data_write.value)
        width = int(dut.data_width.value)
        waddr = int(dut.data_addr.value) & MASK32
        wval = int(dut.data_write_data.value) & MASK32

        await RisingEdge(dut.clk)
        if write:
            _store(memory, waddr, width, wval)
            if waddr == mark_addr:
                if wval == 1 and start_cycle is None:
                    start_cycle = cycle
                elif wval == 2:
                    stop_cycle = cycle
            elif waddr == tohost:
                elapsed = (
                    (stop_cycle - start_cycle)
                    if (start_cycle is not None and stop_cycle is not None)
                    else None
                )
                iterations = _word(memory, iter_addr) if iter_addr is not None else int(cfg.get("iterations", 1))
                cm_per_mhz = (iterations * 1_000_000.0 / elapsed) if elapsed and elapsed > 0 else None
                crcs = {}
                if crcs_addr is not None:
                    names = ("seedcrc", "crclist", "crcmatrix", "crcstate", "crcfinal")
                    for idx, cname in enumerate(names):
                        crcs[cname] = f"0x{_word(memory, crcs_addr + 4 * idx):04x}"
                payload = {
                    "status": "passed" if wval == 1 else "failed",
                    "tohost": wval,
                    "iterations": iterations,
                    "start_cycle": start_cycle,
                    "stop_cycle": stop_cycle,
                    "elapsed_cycles": elapsed,
                    "total_cycles": cycle,
                    "coremark_per_mhz": round(cm_per_mhz, 4) if cm_per_mhz is not None else None,
                    "crcs": crcs,
                    "elf": cfg["elf"],
                }
                report_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
                if wval != 1:
                    raise AssertionError(f"CoreMark reportou FAIL (tohost={wval}, crcs={crcs})")
                return

    payload = {
        "status": "failed",
        "reason": "timeout",
        "max_cycles": max_cycles,
        "start_cycle": start_cycle,
        "stop_cycle": stop_cycle,
        "elf": cfg["elf"],
    }
    report_path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    raise AssertionError(f"CoreMark excedeu {max_cycles} ciclos")
