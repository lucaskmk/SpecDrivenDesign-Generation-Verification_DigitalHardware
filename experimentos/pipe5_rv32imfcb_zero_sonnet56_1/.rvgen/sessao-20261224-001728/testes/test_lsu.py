import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_lsu_lb_sign_extends_selected_byte(dut):
    """LB at byte offset 1 selects bits 15:8 and sign-extends them."""
    dut.ex_funct3.value = 0x0
    dut.ex_addr_lo.value = 0x0
    dut.mem_funct3.value = 0x0
    dut.mem_addr_lo.value = 0x1
    dut.mem_store_value.value = 0x00000000
    dut.data_read_data.value = 0xF4E3D2C1

    await Timer(1, unit="ns")

    observed = dut.load_result.value
    assert observed == 0xFFFFFFD2, (
        f"load_result: expected 0xFFFFFFD2, observed {observed}"
    )
