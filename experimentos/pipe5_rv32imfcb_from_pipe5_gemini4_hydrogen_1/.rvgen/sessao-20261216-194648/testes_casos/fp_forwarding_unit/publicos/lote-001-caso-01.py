import cocotb
from cocotb.triggers import Timer


async def _check_outputs(dut, exp_a, exp_b, exp_c, step_label):
    await Timer(1, unit="ns")

    fwd_a = int(dut.fp_fwd_a.value)
    fwd_b = int(dut.fp_fwd_b.value)
    fwd_c = int(dut.fp_fwd_c.value)
    byp_a = int(dut.fp_wb_bypass_a.value)
    byp_b = int(dut.fp_wb_bypass_b.value)
    byp_c = int(dut.fp_wb_bypass_c.value)

    assert fwd_a == exp_a, (
        f"{step_label}: expected fp_fwd_a = 0x{exp_a:x}, observed 0x{fwd_a:x}"
    )
    assert fwd_b == exp_b, (
        f"{step_label}: expected fp_fwd_b = 0x{exp_b:x}, observed 0x{fwd_b:x}"
    )
    assert fwd_c == exp_c, (
        f"{step_label}: expected fp_fwd_c = 0x{exp_c:x}, observed 0x{fwd_c:x}"
    )
    assert byp_a == 0, (
        f"{step_label}: expected fp_wb_bypass_a = 0, observed {byp_a}"
    )
    assert byp_b == 0, (
        f"{step_label}: expected fp_wb_bypass_b = 0, observed {byp_b}"
    )
    assert byp_c == 0, (
        f"{step_label}: expected fp_wb_bypass_c = 0, observed {byp_c}"
    )


@cocotb.test()
async def test_fp_forwarding_unit_ex_from_mem_wb(dut):
    """Verify MEM/WB writeback EX forwarding across channels a, b, and c."""
    # Assign mutually distinct non-zero register addresses to all ID, EX, and EX/MEM ports.
    dut.id_fs1_addr.value = 0x01
    dut.id_fs2_addr.value = 0x02
    dut.id_fs3_addr.value = 0x03
    dut.ex_fs1_addr.value = 0x04
    dut.ex_fs2_addr.value = 0x05
    dut.ex_fs3_addr.value = 0x06
    dut.ex_mem_fd_addr.value = 0x07
    dut.ex_mem_fp_reg_write.value = 0
    dut.ex_mem_fp_mem_read.value = 0

    # Baseline with MEM/WB write enabled on a non-matching non-zero address.
    dut.mem_wb_fd_addr.value = 0x08
    dut.mem_wb_fp_reg_write.value = 1
    await _check_outputs(dut, 0x0, 0x0, 0x0, "non_matching_mem_wb_addr")

    channels = [
        ("channel_a", 0x04, 0x1, 0x0, 0x0),
        ("channel_b", 0x05, 0x0, 0x1, 0x0),
        ("channel_c", 0x06, 0x0, 0x0, 0x1),
    ]

    for name, target_addr, exp_a, exp_b, exp_c in channels:
        dut.mem_wb_fd_addr.value = target_addr

        dut.mem_wb_fp_reg_write.value = 0
        await _check_outputs(dut, 0x0, 0x0, 0x0, f"{name}_we_0_before")

        dut.mem_wb_fp_reg_write.value = 1
        await _check_outputs(dut, exp_a, exp_b, exp_c, f"{name}_we_1")

        dut.mem_wb_fp_reg_write.value = 0
        await _check_outputs(dut, 0x0, 0x0, 0x0, f"{name}_we_0_after")

    # Verify return to no-forwarding when MEM/WB write remains enabled and address moves away.
    dut.mem_wb_fp_reg_write.value = 1
    dut.mem_wb_fd_addr.value = 0x08
    await _check_outputs(dut, 0x0, 0x0, 0x0, "restore_non_matching_mem_wb_addr")
