import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_fwd_a_from_ex_mem_integer(dut):
    """Integer operand A matching the EX/MEM integer destination selects 0x1."""
    # ID stage inputs
    dut.id_rs1.value = 0x01
    dut.id_rs2.value = 0x02
    dut.id_rs3.value = 0x03
    dut.id_rs1_int_used.value = 0
    dut.id_rs2_int_used.value = 0
    dut.id_rs1_fp_used.value = 0
    dut.id_rs2_fp_used.value = 0
    dut.id_rs3_fp_used.value = 0
    dut.id_valid.value = 0
    dut.id_serial.value = 0

    # EX stage inputs (operand A source index = 0x0C, integer bank)
    dut.ex_rs1.value = 0x0C
    dut.ex_rs2.value = 0x12
    dut.ex_rs3.value = 0x13
    dut.ex_rs1_fp.value = 0
    dut.ex_rs2_fp.value = 0
    dut.ex_rd.value = 0x07
    dut.ex_reg_write.value = 0
    dut.ex_fp_write.value = 0
    dut.ex_mem_read.value = 0
    dut.ex_valid.value = 0
    dut.ex_serial.value = 0

    # MEM stage inputs (integer writer to index 0x0C)
    dut.mem_rd.value = 0x0C
    dut.mem_reg_write.value = 1
    dut.mem_fp_write.value = 0
    dut.mem_valid.value = 0
    dut.mem_serial.value = 0

    # WB stage inputs
    dut.wb_rd.value = 0x09
    dut.wb_reg_write.value = 0
    dut.wb_fp_write.value = 0

    # Control inputs
    dut.exec_busy.value = 0
    dut.ex_redirect.value = 0
    dut.mem_redirect.value = 0

    await Timer(1, unit="ns")

    observed = int(dut.fwd_a.value)
    assert observed == 0x1, (
        f"fwd_a mismatch: expected 0x1 (EX/MEM result), observed 0x{observed:X}"
    )
