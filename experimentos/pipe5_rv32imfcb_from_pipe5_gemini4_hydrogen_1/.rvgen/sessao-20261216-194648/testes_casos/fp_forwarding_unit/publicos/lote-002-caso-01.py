import cocotb
from cocotb.triggers import Timer


def _check_outputs(dut, exp_bypass_a, exp_bypass_b, exp_bypass_c, context):
    obs_fwd_a = int(dut.fp_fwd_a.value)
    obs_fwd_b = int(dut.fp_fwd_b.value)
    obs_fwd_c = int(dut.fp_fwd_c.value)
    assert obs_fwd_a == 0x0, (
        f"[{context}] Expected fp_fwd_a = 0x0, observed 0x{obs_fwd_a:x}"
    )
    assert obs_fwd_b == 0x0, (
        f"[{context}] Expected fp_fwd_b = 0x0, observed 0x{obs_fwd_b:x}"
    )
    assert obs_fwd_c == 0x0, (
        f"[{context}] Expected fp_fwd_c = 0x0, observed 0x{obs_fwd_c:x}"
    )

    obs_bypass_a = int(dut.fp_wb_bypass_a.value)
    obs_bypass_b = int(dut.fp_wb_bypass_b.value)
    obs_bypass_c = int(dut.fp_wb_bypass_c.value)
    assert obs_bypass_a == exp_bypass_a, (
        f"[{context}] Expected fp_wb_bypass_a = {exp_bypass_a}, observed {obs_bypass_a}"
    )
    assert obs_bypass_b == exp_bypass_b, (
        f"[{context}] Expected fp_wb_bypass_b = {exp_bypass_b}, observed {obs_bypass_b}"
    )
    assert obs_bypass_c == exp_bypass_c, (
        f"[{context}] Expected fp_wb_bypass_c = {exp_bypass_c}, observed {obs_bypass_c}"
    )


@cocotb.test()
async def test_fp_forwarding_unit_wb_to_id_bypass(dut):
    # Drive mutually distinct non-zero register indices on all ID, EX, and EX/MEM ports
    id_addrs = (0x01, 0x02, 0x03)
    non_matching_addr = 0x08

    dut.id_fs1_addr.value = id_addrs[0]
    dut.id_fs2_addr.value = id_addrs[1]
    dut.id_fs3_addr.value = id_addrs[2]
    dut.ex_fs1_addr.value = 0x04
    dut.ex_fs2_addr.value = 0x05
    dut.ex_fs3_addr.value = 0x06
    dut.ex_mem_fp_reg_write.value = 0
    dut.ex_mem_fp_mem_read.value = 0
    dut.ex_mem_fd_addr.value = 0x07
    dut.mem_wb_fp_reg_write.value = 0
    dut.mem_wb_fd_addr.value = non_matching_addr

    await Timer(1, unit="ns")
    _check_outputs(dut, 0, 0, 0, "baseline")

    channels = (
        ("a", id_addrs[0], (1, 0, 0)),
        ("b", id_addrs[1], (0, 1, 0)),
        ("c", id_addrs[2], (0, 0, 1)),
    )

    for ch_name, target_addr, expected_active in channels:
        # Match MEM/WB destination address to the targeted ID source with write disabled
        dut.mem_wb_fd_addr.value = target_addr
        dut.mem_wb_fp_reg_write.value = 0
        await Timer(1, unit="ns")
        _check_outputs(dut, 0, 0, 0, f"channel_{ch_name}_match_write_0")

        # Enable MEM/WB write to assert only the targeted channel's WB-to-ID bypass
        dut.mem_wb_fp_reg_write.value = 1
        await Timer(1, unit="ns")
        _check_outputs(
            dut,
            expected_active[0],
            expected_active[1],
            expected_active[2],
            f"channel_{ch_name}_match_write_1",
        )

        # Deassert MEM/WB write enable and verify the bypass returns inactive
        dut.mem_wb_fp_reg_write.value = 0
        await Timer(1, unit="ns")
        _check_outputs(dut, 0, 0, 0, f"channel_{ch_name}_deassert_write")

        # Re-assert write enable on match, then move MEM/WB destination to a non-matching non-zero address
        dut.mem_wb_fp_reg_write.value = 1
        await Timer(1, unit="ns")
        _check_outputs(
            dut,
            expected_active[0],
            expected_active[1],
            expected_active[2],
            f"channel_{ch_name}_reassert_write",
        )

        dut.mem_wb_fd_addr.value = non_matching_addr
        await Timer(1, unit="ns")
        _check_outputs(dut, 0, 0, 0, f"channel_{ch_name}_mismatch_addr")

        dut.mem_wb_fp_reg_write.value = 0
        await Timer(1, unit="ns")
        _check_outputs(dut, 0, 0, 0, f"channel_{ch_name}_cleanup")
