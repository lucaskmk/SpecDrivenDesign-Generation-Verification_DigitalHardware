import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_ex_mem_integer_forward_to_rs1(dut):
    """A valid non-load EX/MEM integer producer matching ex_rs1 selects 0x1."""
    # ID stage inputs
    dut.id_valid.value = 0
    dut.id_serialize.value = 0
    dut.id_rs1.value = 0x06
    dut.id_rs2.value = 0x09
    dut.id_rs3.value = 0x14
    dut.id_use_rs1.value = 0
    dut.id_use_rs2.value = 0
    dut.id_use_fs1.value = 0
    dut.id_use_fs2.value = 0
    dut.id_use_fs3.value = 0

    # ID/EX stage inputs
    dut.ex_valid.value = 0
    dut.ex_serialize.value = 0
    dut.ex_mem_read.value = 0
    dut.ex_int_we.value = 0
    dut.ex_fp_we.value = 0
    dut.ex_rd.value = 0x00
    dut.ex_rs1.value = 0x05
    dut.ex_rs2.value = 0x0A
    dut.ex_rs3.value = 0x13
    dut.ex_wait.value = 0
    dut.ex_redirect.value = 0

    # EX/MEM stage inputs: valid integer producer writing x5
    dut.mem_valid.value = 1
    dut.mem_serialize.value = 0
    dut.mem_mem_read.value = 0
    dut.mem_int_we.value = 1
    dut.mem_fp_we.value = 0
    dut.mem_rd.value = 0x05
    dut.mem_redirect.value = 0

    # MEM/WB stage inputs
    dut.wb_valid.value = 0
    dut.wb_int_we.value = 0
    dut.wb_fp_we.value = 0
    dut.wb_rd.value = 0x00

    await Timer(1, unit="ns")

    observed = int(dut.fwd_rs1.value)
    assert observed == 0x1, (
        f"fwd_rs1: expected 0x1 (EX/MEM result), observed 0x{observed:X}"
    )
