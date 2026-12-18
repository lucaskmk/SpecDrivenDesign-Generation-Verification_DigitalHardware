import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_add(dut):
    # Drive every declared input port to a known value.
    dut.a.value = 0x0000000F
    dut.b.value = 0x00000001
    dut.pc.value = 0x00000000
    dut.opcode.value = 0x33
    dut.funct3.value = 0x0
    dut.funct7.value = 0x00
    # alu is fully combinational; let the outputs settle.
    await Timer(1, unit="ns")
    # ADD (opcode 0x33, funct3 000, funct7 0000000): result = a + b.
    assert int(dut.result.value) == 0x00000010, (
        f"ADD: expected 0x00000010, got 0x{int(dut.result.value):08X}"
    )
