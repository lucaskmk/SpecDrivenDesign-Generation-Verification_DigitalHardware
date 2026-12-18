import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_divider_wait_control_vector(dut):
    dut.id_valid.value = 0
    dut.id_rs1_index.value = 0x00
    dut.id_rs2_index.value = 0x00
    dut.id_uses_rs1.value = 0
    dut.id_uses_rs2.value = 0
    dut.ex_valid.value = 1
    dut.ex_rd.value = 0x01
    dut.ex_mem_read.value = 0
    dut.ex_is_div.value = 1
    dut.div_done.value = 0
    dut.ex_redirect.value = 0

    await Timer(1, unit="ns")

    expected = {
        "pc_hold": 1,
        "pc_redirect": 0,
        "if_id_hold": 1,
        "if_id_flush": 0,
        "id_ex_hold": 1,
        "id_ex_flush": 0,
        "ex_mem_flush": 1,
    }
    for name, value in expected.items():
        observed = int(getattr(dut, name).value)
        assert observed == value, (
            f"Expected {name}={value}, observed {observed}"
        )
