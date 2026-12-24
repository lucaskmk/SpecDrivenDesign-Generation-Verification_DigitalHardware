import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def store_halfword_selects_halfword_data_width(dut):
    """STORE with funct3=0x1 (SH) must give data_width=0x1, not the default 0x2."""
    # Decoded fields of the legal instruction: sh x2, 2(x1)
    # The offset is small and non-negative, so imm[11:5] (seen on funct7) is zero.
    opcode = 0x23
    funct3 = 0x1
    funct7 = 0x00
    expected = 0x1

    dut.opcode.value = opcode
    dut.funct3.value = funct3
    dut.funct7.value = funct7
    await Timer(1, unit="ns")

    observed = dut.data_width.value
    assert observed == expected, (
        f"opcode=0x{opcode:02X} funct3=0x{funct3:X} funct7=0x{funct7:02X}: "
        f"data_width expected 0x{expected:X}, observed {observed}"
    )
