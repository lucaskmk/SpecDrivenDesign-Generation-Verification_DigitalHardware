import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imb_zicond


@cocotb.test()
async def test_rs1_data_normal_capture(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.hold.value = 0
    dut.bubble.value = 0
    dut.pc_in.value = 0x12345678
    dut.instr_in.value = assemble_rv32imb_zicond("addi x0, x0, 0")[0]
    dut.rs1_data_in.value = 0xA5C39E71
    dut.rs2_data_in.value = 0x5A6C218F
    dut.valid_in.value = 1

    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    dut.clk.value = 1
    await Timer(1, unit="ns")

    observed = int(dut.rs1_data_out.value)
    assert observed == 0xA5C39E71, (
        f"expected rs1_data_out=0xA5C39E71, observed 0x{observed:08X}"
    )
