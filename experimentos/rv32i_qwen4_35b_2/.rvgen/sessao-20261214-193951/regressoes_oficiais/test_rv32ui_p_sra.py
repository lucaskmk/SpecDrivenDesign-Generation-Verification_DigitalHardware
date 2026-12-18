import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_sra_negative_operand_preserves_sign(dut):
    """Reproduce the official rv32ui-p-sra rejected case.

    Official vector: TEST_RR_OP(3, sra, 0xC0000000, 0x80000000, 1), i.e.
    `sra` with rs1 = 0x80000000 and rs2 = 1 must yield 0xC0000000 (sign
    preserved), not the logical-shift result 0x40000000. The result is
    observed exclusively through the public SW store transaction.
    """

    # Smallest legal scenario isolating the sign-preserving shift:
    #   x1 = 0x80000000, x2 = 1, x3 = sra(x1, x2), store x3, halt.
    program = assemble_rv32i(
        "lui x1, 0x80000\n"
        "addi x2, x0, 1\n"
        "sra x3, x1, x2\n"
        "sw x3, 0x100(x0)\n"
        "halt: jal x0, halt\n"
    )

    # Minimal external memory model (single word is sufficient).
    ram = {}

    def fetch_instr(addr):
        return program[addr] if addr in program else 0x00000000

    def ram_word(addr):
        base = addr & 0xFFFFFFFC
        return ram[base] if base in ram else 0x00000000

    # One single clock for the DUT.
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Known inputs, then asynchronous level reset with no clock edge.
    dut.rst.value = 1
    dut.instr_data.value = fetch_instr(0x00000000)
    dut.data_read_data.value = 0x00000000
    await Timer(1, unit="ns")

    assert int(dut.instr_addr.value) == 0x00000000, (
        f"expected instr_addr = 0x00000000 under reset, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )
    assert int(dut.data_write.value) == 0, (
        f"expected data_write = 0 under reset, "
        f"observed {int(dut.data_write.value)}"
    )

    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Step until the store bus transaction for `sw x3, 0x100(x0)` appears.
    captured = None
    for _ in range(16):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        dut.instr_data.value = fetch_instr(int(dut.instr_addr.value))
        await Timer(1, unit="ns")
        dut.data_read_data.value = ram_word(int(dut.data_addr.value))
        await Timer(1, unit="ns")
        if int(dut.data_write.value) == 1:
            captured = (
                int(dut.data_addr.value),
                int(dut.data_width.value),
                int(dut.data_write_data.value),
            )
            break

    assert captured is not None, (
        "expected a store transaction (sw x3, 0x100(x0)) before the halt "
        "loop, observed none within 16 rising edges"
    )

    addr, width, wdata = captured

    # Exact architectural result of the focal behavior: sra of a negative
    # operand by 1 keeps the sign bit set.
    assert addr == 0x00000100, (
        f"expected data_addr = 0x00000100 for sw x3, 0x100(x0), "
        f"observed 0x{addr:08X}"
    )
    assert width == 0x2, (
        f"expected data_width = 0x2 (word for SW), observed 0x{width:X}"
    )
    assert wdata == 0xC0000000, (
        f"expected data_write_data = 0xC0000000 (sra 0x80000000 by 1, "
        f"sign-preserving; the logical result 0x40000000 is wrong), "
        f"observed 0x{wdata:08X}"
    )

    # Commit edge: the store is presented for the whole cycle, so the RAM
    # model accepts the captured bus at this rising edge.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    ram[addr & 0xFFFFFFFC] = wdata
    assert ram[0x00000100] == 0xC0000000, (
        f"expected RAM[0x00000100] = 0xC0000000 after the store commit, "
        f"observed 0x{ram[0x00000100]:08X}"
    )

    # The store committed and execution reached the halt loop at 0x10.
    assert int(dut.instr_addr.value) == 0x00000010, (
        f"expected pc = 0x00000010 at the halt label after the store, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )
