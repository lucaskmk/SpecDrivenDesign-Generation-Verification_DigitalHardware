import re

import cocotb
from cocotb.triggers import RisingEdge, Timer


def assemble_rv32imb_zicond(source):
    """Assemble the legal ADDI source used by this test."""
    match = re.fullmatch(
        r"\s*addi\s+x(\d+)\s*,\s*x(\d+)\s*,\s*(-?\d+)\s*",
        source,
        flags=re.IGNORECASE,
    )
    if match is None:
        raise ValueError(f"Unsupported assembly source: {source!r}")

    rd, rs1, immediate = (int(value) for value in match.groups())
    if not (0 <= rd < 32 and 0 <= rs1 < 32 and -2048 <= immediate <= 2047):
        raise ValueError(f"ADDI operands out of range: {source!r}")

    # Encode the parsed legal ADDI instruction.
    return (
        ((immediate & 0xFFF) << 20)
        | (rs1 << 15)
        | (rd << 7)
        | 0x13
    )


@cocotb.test()
async def test_sequential_pc_advances_after_addi(dut):
    instruction = assemble_rv32imb_zicond("addi x0, x0, 0")

    dut.clk.value = 0
    dut.rst.value = 0
    dut.instr_data.value = instruction
    dut.data_read_data.value = 0x00000000
    await Timer(1, unit="ns")

    dut.rst.value = 1
    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0x00000000, (
        f"expected instr_addr 0x00000000 during asynchronous reset, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )

    dut.rst.value = 0
    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0x00000000, (
        f"expected instr_addr to remain 0x00000000 after reset deassertion "
        f"without a clock edge, observed 0x{int(dut.instr_addr.value):08X}"
    )

    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0x00000000, (
        f"expected current instr_addr 0x00000000 before execution, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )

    dut.clk.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0x00000004, (
        f"expected sequential instr_addr 0x00000004 after ADDI, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )
