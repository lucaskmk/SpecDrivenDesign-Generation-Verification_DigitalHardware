import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_fp_forwarding_unit_smoke(dut):
    dut.id_fs1_addr.value = 0x01
    dut.id_fs2_addr.value = 0x02
    dut.id_fs3_addr.value = 0x03
    dut.ex_fs1_addr.value = 0x05
    dut.ex_fs2_addr.value = 0x06
    dut.ex_fs3_addr.value = 0x07
    dut.ex_mem_fp_reg_write.value = 1
    dut.ex_mem_fp_mem_read.value = 0
    dut.ex_mem_fd_addr.value = 0x05
    dut.mem_wb_fp_reg_write.value = 0
    dut.mem_wb_fd_addr.value = 0x08

    await Timer(1, unit="ns")

    observed = int(dut.fp_fwd_a.value)
    assert observed == 0x2, f"Expected fp_fwd_a = 0x2, observed 0x{observed:x}"
