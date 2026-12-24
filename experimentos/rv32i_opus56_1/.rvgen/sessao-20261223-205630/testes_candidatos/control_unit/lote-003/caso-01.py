import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def store_word_asserts_mem_write(dut):
    """The STORE opcode must assert mem_write (word store, sw x5, 8(x2))."""
    # Decoded fields of "sw x5, 8(x2)". The offset 8 fits in imm[4:0], so
    # imm[11:5], which this entity receives on funct7, is zero.
    opcode = 0x23
    funct3 = 0x2
    funct7 = 0x00
    expected = 1

    dut.opcode.value = opcode
    dut.funct3.value = funct3
    dut.funct7.value = funct7
    await Timer(1, unit="ns")

    observed = dut.mem_write.value
    assert observed == expected, (
        f"opcode=0x{opcode:02X} funct3=0x{funct3:X} funct7=0x{funct7:02X}: "
        f"mem_write expected {expected}, observed {observed}"
    )
