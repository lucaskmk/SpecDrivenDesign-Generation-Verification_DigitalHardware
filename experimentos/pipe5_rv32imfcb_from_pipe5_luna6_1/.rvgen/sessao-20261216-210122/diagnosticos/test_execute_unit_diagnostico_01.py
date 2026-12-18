import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_execute_unit_diagnostico_01(dut):
    # ADDI x0, x3, 7: a valid RV32I HINT, with no side effects.
    dut.instr.value = (7 << 20) | (3 << 15) | 0x13
    dut.pc.value = 0x00000100
    dut.compressed.value = 0
    dut.valid.value = 1
    dut.rs1_data.value = 0x0000000A
    dut.rs2_data.value = 0x00000005
    dut.div_result.value = 0x12345678

    await Timer(1, unit="ns")

    assert (
        int(dut.reg_write.value),
        int(dut.illegal.value),
        int(dut.result.value),
    ) == (0, 0, 0), "ADDI x0 HINT should have no write, no illegal fault, and zero result"
