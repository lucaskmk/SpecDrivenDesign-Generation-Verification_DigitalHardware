import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def smoke_op_sub_selects_alu_op(dut):
    """OP with funct3=0x0 and funct7=0x20 (SUB) must give alu_op=0x8."""
    opcode = 0x33
    funct3 = 0x0
    funct7 = 0x20
    expected = 0x8

    dut.opcode.value = opcode
    dut.funct3.value = funct3
    dut.funct7.value = funct7
    await Timer(1, unit="ns")

    observed = dut.alu_op.value
    assert observed == expected, (
        f"opcode=0x{opcode:02X} funct3=0x{funct3:X} funct7=0x{funct7:02X}: "
        f"alu_op expected 0x{expected:X}, observed {observed}"
    )
