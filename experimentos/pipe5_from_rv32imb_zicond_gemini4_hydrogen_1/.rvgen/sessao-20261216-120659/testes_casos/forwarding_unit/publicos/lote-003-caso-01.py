import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_wb_to_id_bypass_a_only(dut):
    """Verify wb_bypass_a asserts when MEM/WB writes a non-zero register matching id_rs1_addr."""
    dut.id_rs1_addr.value = 0x07
    dut.id_rs2_addr.value = 0x02
    dut.ex_rs1_addr.value = 0x03
    dut.ex_rs2_addr.value = 0x04
    dut.ex_mem_reg_write.value = 0
    dut.ex_mem_mem_read.value = 0
    dut.ex_mem_rd_addr.value = 0x05
    dut.mem_wb_reg_write.value = 1
    dut.mem_wb_rd_addr.value = 0x07

    await Timer(1, unit="ns")

    wb_bypass_a = int(dut.wb_bypass_a.value)
    wb_bypass_b = int(dut.wb_bypass_b.value)
    fwd_a = int(dut.fwd_a.value)
    fwd_b = int(dut.fwd_b.value)

    assert wb_bypass_a == 1, (
        f"Expected wb_bypass_a=1 when mem_wb_rd_addr matches id_rs1_addr (0x07), got {wb_bypass_a}"
    )
    assert wb_bypass_b == 0, (
        f"Expected wb_bypass_b=0 when id_rs2_addr (0x02) differs from mem_wb_rd_addr (0x07), got {wb_bypass_b}"
    )
    assert fwd_a == 0x0, (
        f"Expected fwd_a=0x0 when ex_rs1_addr (0x03) does not match any active writeback, got 0x{fwd_a:x}"
    )
    assert fwd_b == 0x0, (
        f"Expected fwd_b=0x0 when ex_rs2_addr (0x04) does not match any active writeback, got 0x{fwd_b:x}"
    )
