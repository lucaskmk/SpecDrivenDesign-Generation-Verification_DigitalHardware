import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def addi_immediate_bit_does_not_select_sub(dut):
    """ADDI with funct7(5) set by its immediate must keep alu_op at ADD."""
    # Decoded fields of the legal instruction: addi x1, x0, 1024
    # The immediate 0x400 places 0x20 in instr[31:25].
    immediate = 0x400
    opcode = 0x13
    funct3 = 0x0
    funct7 = (immediate >> 5) & 0x7F

    alu_add = 0x0

    dut.opcode.value = opcode
    dut.funct3.value = funct3
    dut.funct7.value = funct7
    await Timer(1, unit="ns")

    observed = int(dut.alu_op.value)
    assert observed == alu_add, (
        f"ADDI opcode=0x{opcode:02X} funct3=0x{funct3:X} "
        f"funct7=0x{funct7:02X}: alu_op expected 0x{alu_add:X} (ADD), "
        f"observed 0x{observed:X}"
    )
