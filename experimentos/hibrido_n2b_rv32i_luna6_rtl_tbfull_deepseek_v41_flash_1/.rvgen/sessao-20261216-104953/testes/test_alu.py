import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_op_add_wraparound(dut):
    # OP (0x33) funct3=0x0 funct7=0x00 -> result = operand_a + operand_b
    dut.opcode.value = 0x33
    dut.funct3.value = 0x0
    dut.funct7.value = 0x00
    dut.operand_a.value = 0x7FFFFFFF
    dut.operand_b.value = 0x00000001
    await Timer(1, unit="ns")
    assert int(dut.result.value) == 0x80000000, (
        f"expected result 0x80000000, observed 0x{int(dut.result.value):08X}"
    )
