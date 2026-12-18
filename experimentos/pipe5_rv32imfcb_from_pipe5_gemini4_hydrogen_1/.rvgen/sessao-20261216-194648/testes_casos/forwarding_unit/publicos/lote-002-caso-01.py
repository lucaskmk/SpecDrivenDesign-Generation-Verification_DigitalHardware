import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_mem_wb_forwarding_a(dut):
    """Verify MEM/WB writeback forwarding selection on fwd_a when EX/MEM is inactive."""
    dut.id_rs1_addr.value = 0x01
    dut.id_rs2_addr.value = 0x02
    dut.ex_rs1_addr.value = 0x03
    dut.ex_rs2_addr.value = 0x04
    dut.ex_mem_reg_write.value = 0
    dut.ex_mem_mem_read.value = 0
    dut.ex_mem_rd_addr.value = 0x05
    dut.mem_wb_reg_write.value = 1
    dut.mem_wb_rd_addr.value = 0x03

    await Timer(1, unit="ns")

    fwd_a = int(dut.fwd_a.value)
    fwd_b = int(dut.fwd_b.value)
    wb_bypass_a = int(dut.wb_bypass_a.value)
    wb_bypass_b = int(dut.wb_bypass_b.value)

    assert fwd_a == 0x1, f"Expected fwd_a=0x1 for MEM/WB match on ex_rs1_addr, got 0x{fwd_a:x}"
    assert fwd_b == 0x0, f"Expected fwd_b=0x0 with no match on ex_rs2_addr, got 0x{fwd_b:x}"
    assert wb_bypass_a == 0, f"Expected wb_bypass_a=0 with no match on id_rs1_addr, got {wb_bypass_a}"
    assert wb_bypass_b == 0, f"Expected wb_bypass_b=0 with no match on id_rs2_addr, got {wb_bypass_b}"
