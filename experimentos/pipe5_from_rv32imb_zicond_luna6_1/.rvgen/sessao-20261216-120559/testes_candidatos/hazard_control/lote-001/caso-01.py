import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_normal_advance(dut):
    dut.load_use_hazard.value = 0
    dut.div_pending.value = 0
    dut.redirect.value = 0
    dut.pc_sequential.value = 0x00000124
    dut.redirect_target.value = 0x00000380

    await Timer(1, unit="ns")

    expected_pc = 0x00000124
    observed_pc = int(dut.pc_next.value)
    assert observed_pc == expected_pc, (
        f"Expected pc_next=0x{expected_pc:08X}, observed 0x{observed_pc:08X}"
    )

    for port_name in (
        "pc_hold",
        "if_id_hold",
        "if_id_flush",
        "id_ex_hold",
        "id_ex_bubble",
        "ex_mem_bubble",
    ):
        observed = int(getattr(dut, port_name).value)
        assert observed == 0, (
            f"Expected {port_name}=0 during normal advance, observed {observed}"
        )
