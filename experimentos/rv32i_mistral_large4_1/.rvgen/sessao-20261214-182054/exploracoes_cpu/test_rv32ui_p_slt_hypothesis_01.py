import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

from rvgen.riscv_asm import assemble_rv32i


def to32(value):
    if isinstance(value, str):
        return int(value, 0) & 0xFFFFFFFF
    return int(value) & 0xFFFFFFFF


def word_read(mem, addr):
    base = addr & 0xFFFFFFFC
    return to32(mem.get(base, 0x00000000))


def apply_store(mem, addr, width, wdata):
    base = addr & 0xFFFFFFFC
    old = to32(mem.get(base, 0x00000000))
    if width == 0x0:
        shift = (addr & 0x3) * 8
        mask = (0xFF << shift) & 0xFFFFFFFF
    elif width == 0x1:
        shift = (addr & 0x2) * 8
        mask = (0xFFFF << shift) & 0xFFFFFFFF
    elif width == 0x2:
        mem[base] = to32(wdata)
        return
    else:
        return
    mem[base] = ((old & ~mask) | ((to32(wdata) << shift) & mask)) & 0xFFFFFFFF


def fmt_slt(obs):
    if not obs:
        return "unavailable"
    return f"pc=0x{obs['pc']:08X}"


@cocotb.test()
async def slt_equality_boundary_store_is_zero(dut):
    # Inline literal assembly source: the validator extracts the string node
    # directly from this call, so it must not be a variable reference.
    raw = assemble_rv32i(
        """start:
addi x1, x0, 1
addi x2, x0, 1
slt x3, x1, x2
addi x4, x0, 256
sw x3, 0(x4)
halt:
jal x0, halt
"""
    )
    # Normalize to byte-addressed program words, masking every instruction to 32 bits.
    if isinstance(raw, dict):
        items = sorted(
            raw.items(),
            key=lambda kv: int(kv[0], 0) if isinstance(kv[0], str) else int(kv[0]),
        )
        program = {i * 4: to32(v) for i, (_, v) in enumerate(items)}
    else:
        program = {i * 4: to32(w) for i, w in enumerate(raw)}
    pcs = sorted(program.keys())
    slt_pc = pcs[2]
    sw_pc = pcs[4]

    mem = {}

    # Drive every input to a known value before any read; clk is driven once.
    dut.rst.value = 1
    dut.instr_data.value = to32(0x00000000)
    dut.data_read_data.value = to32(0x00000000)
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Asynchronous active-high reset must force the PC output to zero.
    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0x00000000, (
        f"expected instr_addr=0x00000000 during reset, observed 0x{int(dut.instr_addr.value):08X}"
    )
    dut.rst.value = 0

    slt_observed = {}
    store_seen = False
    store = {}

    for _ in range(16):
        pc = int(dut.instr_addr.value) & 0xFFFFFFFF
        dut.instr_data.value = to32(program.get(pc, 0x00000000))

        # Let the new instruction propagate through the combinational datapath
        # before sampling data_addr to drive the asynchronous read port.
        await Timer(1, unit="ns")
        try:
            data_addr_now = int(dut.data_addr.value) & 0xFFFFFFFF
        except ValueError:
            data_addr_now = 0x00000000
        dut.data_read_data.value = word_read(mem, data_addr_now)

        # Let data_read_data and all combinational outputs settle before checks.
        await Timer(1, unit="ns")

        # Direct read of a simulator-confirmed internal signal (PC register).
        pc_internal = int(dut.pc.value) & 0xFFFFFFFF
        if pc == slt_pc:
            slt_observed = {"pc": pc_internal}

        # Focal store transaction: architectural SLT(1,1) must be 0.
        if pc == sw_pc:
            store_seen = True
            store = {
                "write": int(dut.data_write.value),
                "addr": int(dut.data_addr.value) & 0xFFFFFFFF,
                "width": int(dut.data_width.value),
                "wdata": int(dut.data_write_data.value) & 0xFFFFFFFF,
            }
            assert store["write"] == 1, (
                f"expected data_write=1 at sw, observed {store['write']}"
            )
            assert store["addr"] == 0x00000100, (
                f"expected data_addr=0x00000100, observed 0x{store['addr']:08X}"
            )
            assert store["width"] == 0x2, (
                f"expected data_width=0x2 (word), observed 0x{store['width']:X}"
            )
            assert store["wdata"] == 0x00000000, (
                "SLT(1,1) boundary failed: expected data_write_data=0x00000000, "
                f"observed 0x{store['wdata']:08X}; SLT-cycle internals: {fmt_slt(slt_observed)}"
            )

        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        if store_seen:
            apply_store(mem, store["addr"], store["width"], store["wdata"])
            break

    assert slt_observed, "the SLT cycle was not observed"
    assert store_seen, "the single sw transaction was not reached"
