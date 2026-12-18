import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def smoke_test_addi(dut):
    dut.pc.value = 0x00000000
    dut.instr_data.value = 0x00708293  # ADDI x5, x1, 7
    dut.rs1_data.value = 0x00000010
    dut.rs2_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000

    await Timer(1, unit="ns")

    observed = int(dut.rd_data.value)
    assert observed == 0x00000017, (
        f"expected rd_data=0x00000017, observed 0x{observed:08X}"
    )
