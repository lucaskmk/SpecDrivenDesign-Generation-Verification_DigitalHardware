import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_normal_advance_controls_inactive(dut):
    dut.id_valid.value = 0
    dut.id_rs1_index.value = 0x00
    dut.id_rs2_index.value = 0x00
    dut.id_uses_rs1.value = 0
    dut.id_uses_rs2.value = 0
    dut.ex_valid.value = 1
    dut.ex_rd.value = 0x01
    dut.ex_mem_read.value = 0
    dut.ex_is_div.value = 0
    dut.div_done.value = 0
    dut.ex_redirect.value = 0

    await Timer(1, unit="ns")

    for name in (
        "pc_hold",
        "pc_redirect",
        "if_id_hold",
        "if_id_flush",
        "id_ex_hold",
        "id_ex_flush",
        "ex_mem_flush",
    ):
        observed = int(getattr(dut, name).value)
        assert observed == 0, f"Expected {name}=0, observed {observed}"
