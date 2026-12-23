"""Cocotb Avalon-MM BFM + protocol monitor for specs/avalon-mm.md CPUs."""
from __future__ import annotations

import json
import os
import random
from dataclasses import dataclass
from pathlib import Path

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer

from .elf import load
from .tb_riscv import _decode, _extract_act_failure, _word, _write_report, _write_signature

MASK32 = 0xFFFFFFFF
RESP_OKAY = 0
RESP_SLAVEERROR = 2
RESP_DECODEERROR = 3


def _store_byteenable(memory: dict[int, int], addr: int, byteenable: int, value: int) -> None:
    base = addr & ~3
    for lane in range(4):
        if (byteenable >> lane) & 1:
            memory[base + lane] = (value >> (8 * lane)) & 0xFF


@dataclass
class _PortState:
    name: str
    is_data: bool
    # Waitrequest stall tracking
    stalled: bool = False
    stall_left: int = 0
    held_req: tuple | None = None
    # Pending single-outstanding read response tracking
    read_pending: bool = False
    rvalid_left: int = 0
    pending_addr: int = 0
    pending_word: int = 0
    pending_resp: int = RESP_OKAY


def _next_delay(rng: random.Random, fixed: int, max_random: int) -> int:
    if max_random > 0:
        return rng.randint(0, max_random)
    return max(0, fixed)


def _next_read_latency(rng: random.Random, fixed: int, max_random: int) -> int:
    if max_random > 0:
        return rng.randint(1, max_random)
    return max(1, fixed)


@cocotb.test()
async def run_avalon_test(dut):
    config = json.loads(Path(os.environ["SPEC_RISCV_TEST_CONFIG"]).read_text(encoding="utf-8"))
    report = Path(config["report"])
    program = load(config["elf"])
    tohost = program.symbols.get("tohost")
    allow_halt = bool(config.get("allow_halt_without_tohost", False))
    sig_out = Path(config["signature_out"]) if config.get("signature_out") else None
    sig_bounds = (
        (program.symbols["begin_signature"], program.symbols["end_signature"])
        if "begin_signature" in program.symbols and "end_signature" in program.symbols
        else None
    )
    if tohost is None and not allow_halt:
        raise AssertionError("ELF não define o símbolo `tohost`")

    avalon_cfg = config.get("avalon", {})
    wait_cycles = int(avalon_cfg.get("wait_cycles", 0))
    wait_max_rand = int(avalon_cfg.get("wait_max_rand", 0))
    read_lat = int(avalon_cfg.get("read_latency", 1))
    read_max_rand = int(avalon_cfg.get("read_max_rand", 0))
    seed = int(avalon_cfg.get("seed", 42))
    rng = random.Random(seed)

    memory = dict(program.memory)
    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    # Initialize agent inputs safely during reset
    dut.rst.value = 1
    dut.imm_waitrequest.value = 0
    dut.imm_readdata.value = 0
    dut.imm_readdatavalid.value = 0
    dut.imm_response.value = RESP_OKAY
    dut.dmm_waitrequest.value = 0
    dut.dmm_readdata.value = 0
    dut.dmm_readdatavalid.value = 0
    dut.dmm_response.value = RESP_OKAY

    await Timer(1, unit="ns")
    for _ in range(3):
        await RisingEdge(dut.clk)
        assert int(dut.imm_read.value) == 0, "Avalon-MM: imm_read deve ser 0 durante reset"
        assert int(dut.dmm_read.value) == 0, "Avalon-MM: dmm_read deve ser 0 durante reset"
        assert int(dut.dmm_write.value) == 0, "Avalon-MM: dmm_write deve ser 0 durante reset"

    dut.rst.value = 0
    imm = _PortState(name="imm", is_data=False)
    dmm = _PortState(name="dmm", is_data=True)

    trace: list[dict] = []
    full_trace: list[dict] = []
    trace_path = Path(config["trace"]) if config.get("trace") else None
    last_pc = 0
    stationary = 0
    cycle = 0

    def _drive_response_for_edge(st: _PortState) -> None:
        if st.read_pending and st.rvalid_left == 0:
            if st.is_data:
                dut.dmm_readdatavalid.value = 1
                dut.dmm_readdata.value = st.pending_word
                dut.dmm_response.value = st.pending_resp
            else:
                dut.imm_readdatavalid.value = 1
                dut.imm_readdata.value = st.pending_word
                dut.imm_response.value = st.pending_resp
        else:
            if st.is_data:
                dut.dmm_readdatavalid.value = 0
                dut.dmm_response.value = RESP_OKAY
            else:
                dut.imm_readdatavalid.value = 0
                dut.imm_response.value = RESP_OKAY

    def _sample_req(st: _PortState) -> tuple[int, int, int, int, int]:
        if st.is_data:
            rd = int(dut.dmm_read.value)
            wr = int(dut.dmm_write.value)
            adr = int(dut.dmm_address.value) & MASK32
            be = int(dut.dmm_byteenable.value) & 0xF
            wdata = int(dut.dmm_writedata.value) & MASK32
        else:
            rd = int(dut.imm_read.value)
            wr = 0
            adr = int(dut.imm_address.value) & MASK32
            be = int(dut.imm_byteenable.value) & 0xF
            wdata = 0
        return rd, wr, adr, be, wdata

    def _drive_wait(st: _PortState, val: int) -> None:
        if st.is_data:
            dut.dmm_waitrequest.value = val
        else:
            dut.imm_waitrequest.value = val

    try:
        for cycle in range(1, int(config["max_cycles"]) + 1):
            await FallingEdge(dut.clk)

            # Drive any due readdatavalid responses before the rising edge
            _drive_response_for_edge(imm)
            _drive_response_for_edge(dmm)

            # Sample host request signals and enforce Avalon-MM protocol checks
            for st in (imm, dmm):
                rd, wr, adr, be, wdata = _sample_req(st)
                if rd and wr:
                    raise AssertionError(f"Avalon-MM ({st.name}): read e write ativos ao mesmo tempo")
                active = bool(rd or wr)
                if active:
                    if (adr & 3) != 0:
                        raise AssertionError(f"Avalon-MM ({st.name}): address desalinhado 0x{adr:08x}")
                    if be == 0:
                        raise AssertionError(f"Avalon-MM ({st.name}): byteenable=0 em requisicao ativa")
                    if st.read_pending and rd:
                        raise AssertionError(
                            f"Avalon-MM ({st.name}): read ativo enquanto ha leitura pendente (1 outstanding)"
                        )
                    req_tuple = (rd, wr, adr, be, wdata)
                    if st.stalled:
                        if req_tuple != st.held_req:
                            raise AssertionError(
                                f"Avalon-MM ({st.name}): requisicao mudou durante waitrequest=1: "
                                f"{st.held_req} -> {req_tuple}"
                            )
                        if st.stall_left > 0:
                            st.stall_left -= 1
                            _drive_wait(st, 1)
                        else:
                            _drive_wait(st, 0)
                            st.stalled = False
                    else:
                        dly = _next_delay(rng, wait_cycles, wait_max_rand)
                        if dly > 0:
                            st.stalled = True
                            st.stall_left = dly - 1
                            st.held_req = req_tuple
                            _drive_wait(st, 1)
                        else:
                            _drive_wait(st, 0)
                else:
                    if st.stalled:
                        raise AssertionError(
                            f"Avalon-MM ({st.name}): requisicao retirada durante waitrequest=1"
                        )
                    _drive_wait(st, 0)

            await RisingEdge(dut.clk)

            # Complete responses and accept requests at the rising edge
            event: dict[str, object] = {"cycle": cycle}
            tohost_hit: tuple[int, int] | None = None

            for st in (imm, dmm):
                rd, wr, adr, be, wdata = _sample_req(st)
                wreq = int(dut.dmm_waitrequest.value) if st.is_data else int(dut.imm_waitrequest.value)
                rval = int(dut.dmm_readdatavalid.value) if st.is_data else int(dut.imm_readdatavalid.value)

                if rval:
                    st.read_pending = False
                    if not st.is_data:
                        last_pc = st.pending_addr
                        event["pc"] = f"0x{st.pending_addr:08x}"
                        event["instruction"] = f"0x{st.pending_word:08x}"
                        event["decoded"] = _decode(st.pending_word)
                elif st.read_pending and st.rvalid_left > 0:
                    st.rvalid_left -= 1

                if (rd or wr) and not wreq:
                    if wr and st.is_data:
                        _store_byteenable(memory, adr, be, wdata)
                        event.update(
                            {
                                "data_write": 1,
                                "write_address": f"0x{adr:08x}",
                                "byteenable": f"0x{be:x}",
                                "write_value": f"0x{wdata:08x}",
                            }
                        )
                        if tohost is not None and adr <= tohost < adr + 4:
                            lane = tohost - adr
                            if (be >> lane) & 1:
                                tohost_hit = (adr, _word(memory, tohost))
                    elif rd:
                        st.read_pending = True
                        st.pending_addr = adr
                        st.pending_word = _word(memory, adr)
                        st.pending_resp = RESP_OKAY
                        st.rvalid_left = _next_read_latency(rng, read_lat, read_max_rand) - 1

            trace.append(event)
            trace = trace[-16:]
            if trace_path:
                full_trace.append(event)

            if tohost_hit is not None:
                _, write_value = tohost_hit
                result = {
                    "status": "passed" if write_value == 1 else "failed",
                    "test": config["test"],
                    "cycle": cycle,
                    "pc": f"0x{last_pc:08x}",
                    "tohost": f"0x{write_value:08x}",
                    "tohost_raw": write_value,
                    "test_case": write_value >> 1 if write_value & 1 else None,
                    "trace": trace[-16:],
                    "message": "riscv-tests reportou PASS (Avalon-MM)"
                    if write_value == 1
                    else "riscv-tests reportou FAIL (Avalon-MM)",
                }
                if write_value != 1:
                    act_failure = _extract_act_failure(memory, program.symbols)
                    if act_failure is not None:
                        result["act_failure"] = act_failure
                if sig_out is not None and sig_bounds is not None:
                    words = _write_signature(sig_out, memory, sig_bounds[0], sig_bounds[1])
                    result["signature_file"] = str(sig_out)
                    result["signature_words"] = words
                if trace_path:
                    _write_report(trace_path, {"test": config["test"], "events": full_trace})
                    result["trace_file"] = str(trace_path)
                _write_report(report, result)
                assert write_value == 1, result["message"]
                return

        raise AssertionError(f"timeout: {config['max_cycles']} ciclos sem escrita em tohost")
    except BaseException as error:
        if report.exists():
            raise
        result = {
            "status": "failed",
            "test": config["test"],
            "cycle": cycle,
            "pc": f"0x{last_pc:08x}",
            "message": str(error),
            "trace": trace[-16:],
        }
        if trace_path:
            _write_report(trace_path, {"test": config["test"], "events": full_trace})
            result["trace_file"] = str(trace_path)
        _write_report(report, result)
        raise
