import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_mem_integer_forward_to_fwd_a(dut):
    """An EX/MEM integer write matching ex_rs1 selects the EX/MEM result on fwd_a."""
    dut.id_rs1.value = 0x09
    dut.id_rs2.value = 0x12
    dut.id_rs3.value = 0x14
    dut.id_use_rs1.value = 0
    dut.id_use_rs2.value = 0
    dut.id_use_frs1.value = 0
    dut.id_use_frs2.value = 0
    dut.id_use_frs3.value = 0

    dut.ex_rs1.value = 0x09
    dut.ex_rs2.value = 0x12
    dut.ex_rs3.value = 0x14
    dut.ex_use_frs1.value = 0
    dut.ex_use_frs2.value = 0
    dut.ex_rd.value = 0x03
    dut.ex_is_load.value = 0
    dut.ex_x_we.value = 0
    dut.ex_f_we.value = 0

    dut.mem_rd.value = 0x09
    dut.mem_x_we.value = 1
    dut.mem_f_we.value = 0

    dut.wb_rd.value = 0x0C
    dut.wb_x_we.value = 0
    dut.wb_f_we.value = 0

    await Timer(1, unit="ns")

    observed = int(dut.fwd_a.value)
    assert observed == 0x1, f"fwd_a: expected 0x1, observed 0x{observed:X}"
