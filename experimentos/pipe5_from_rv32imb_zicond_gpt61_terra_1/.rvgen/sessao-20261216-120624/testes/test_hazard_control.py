import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_divider_wait_holds_pc(dut):
    dut.id_valid.value = 0
    dut.id_rs1_index.value = 0x00
    dut.id_rs2_index.value = 0x00
    dut.id_uses_rs1.value = 0
    dut.id_uses_rs2.value = 0
    dut.ex_valid.value = 1
    dut.ex_rd.value = 0x00
    dut.ex_mem_read.value = 0
    dut.ex_is_div.value = 1
    dut.div_done.value = 0
    dut.ex_redirect.value = 0

    await Timer(1, unit="ns")

    observed = int(dut.pc_hold.value)
    assert observed == 1, f"Expected pc_hold=1, observed {observed}"
