import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_ex_mem_forwarding_a(dut):
    """Verify EX/MEM non-load forwarding selection on fwd_a."""
    dut.id_rs1_addr.value = 0x01
    dut.id_rs2_addr.value = 0x02
    dut.ex_rs1_addr.value = 0x05
    dut.ex_rs2_addr.value = 0x04
    dut.ex_mem_reg_write.value = 1
    dut.ex_mem_mem_read.value = 0
    dut.ex_mem_rd_addr.value = 0x05
    dut.mem_wb_reg_write.value = 0
    dut.mem_wb_rd_addr.value = 0x06

    await Timer(1, unit="ns")

    observed = int(dut.fwd_a.value)
    assert observed == 0x2, f"Expected fwd_a=0x2 for EX/MEM match on ex_rs1_addr, got 0x{observed:x}"
