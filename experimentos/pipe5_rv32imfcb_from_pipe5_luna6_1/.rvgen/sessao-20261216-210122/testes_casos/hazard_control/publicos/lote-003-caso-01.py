import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_divider_pending_selects_stall_action(dut):
    dut.load_use_hazard.value = 0
    dut.div_pending.value = 1
    dut.redirect.value = 0
    dut.pc_sequential.value = 0x00000124
    dut.redirect_target.value = 0x00000380

    await Timer(1, unit="ns")

    assert int(dut.pc_hold.value) == 1, (
        f"Expected pc_hold=1, observed {int(dut.pc_hold.value)}"
    )
    assert int(dut.pc_next.value) == 0x00000124, (
        f"Expected pc_next=0x00000124, observed 0x{int(dut.pc_next.value):08X}"
    )
    assert int(dut.if_id_hold.value) == 1, (
        f"Expected if_id_hold=1, observed {int(dut.if_id_hold.value)}"
    )
    assert int(dut.if_id_flush.value) == 0, (
        f"Expected if_id_flush=0, observed {int(dut.if_id_flush.value)}"
    )
    assert int(dut.id_ex_hold.value) == 1, (
        f"Expected id_ex_hold=1, observed {int(dut.id_ex_hold.value)}"
    )
    assert int(dut.id_ex_bubble.value) == 0, (
        f"Expected id_ex_bubble=0, observed {int(dut.id_ex_bubble.value)}"
    )
    assert int(dut.ex_mem_bubble.value) == 1, (
        f"Expected ex_mem_bubble=1, observed {int(dut.ex_mem_bubble.value)}"
    )
