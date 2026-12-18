import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_add_smoke(dut):
    dut.instr.value = 0x002081B3
    dut.rs1_data.value = 0x00000005
    dut.rs2_data.value = 0x00000007
    dut.imm_i.value = 0x00000000

    await Timer(1, unit="ns")

    assert int(dut.alu_result.value) == 0x0000000C, (
        "Expected alu_result 0x0000000C, "
        f"observed 0x{int(dut.alu_result.value):08X}"
    )
