import cocotb
from cocotb.triggers import Timer


async def _assert_outputs(dut, expected_a, expected_b, expected_c, context):
    await Timer(1, unit="ns")
    obs_a = int(dut.fp_fwd_a.value)
    obs_b = int(dut.fp_fwd_b.value)
    obs_c = int(dut.fp_fwd_c.value)
    obs_wb_a = int(dut.fp_wb_bypass_a.value)
    obs_wb_b = int(dut.fp_wb_bypass_b.value)
    obs_wb_c = int(dut.fp_wb_bypass_c.value)

    assert obs_a == expected_a, (
        f"{context}: expected fp_fwd_a = 0x{expected_a:x}, observed 0x{obs_a:x}"
    )
    assert obs_b == expected_b, (
        f"{context}: expected fp_fwd_b = 0x{expected_b:x}, observed 0x{obs_b:x}"
    )
    assert obs_c == expected_c, (
        f"{context}: expected fp_fwd_c = 0x{expected_c:x}, observed 0x{obs_c:x}"
    )
    assert obs_wb_a == 0, (
        f"{context}: expected fp_wb_bypass_a = 0, observed {obs_wb_a}"
    )
    assert obs_wb_b == 0, (
        f"{context}: expected fp_wb_bypass_b = 0, observed {obs_wb_b}"
    )
    assert obs_wb_c == 0, (
        f"{context}: expected fp_wb_bypass_c = 0, observed {obs_wb_c}"
    )


@cocotb.test()
async def test_fp_forwarding_unit_ex_mem_write_enable_gating(dut):
    """Verify EX/MEM forwarding write-enable gating and address-mismatch recovery across channels a, b, and c."""
    # Mutually distinct non-zero register addresses across all ports
    id_addrs = (0x01, 0x02, 0x03)
    ex_addrs = (0x05, 0x06, 0x07)
    mem_wb_addr = 0x08
    non_matching_addr = 0x09

    dut.id_fs1_addr.value = id_addrs[0]
    dut.id_fs2_addr.value = id_addrs[1]
    dut.id_fs3_addr.value = id_addrs[2]
    dut.ex_fs1_addr.value = ex_addrs[0]
    dut.ex_fs2_addr.value = ex_addrs[1]
    dut.ex_fs3_addr.value = ex_addrs[2]
    dut.ex_mem_fp_mem_read.value = 0
    dut.mem_wb_fp_reg_write.value = 0
    dut.mem_wb_fd_addr.value = mem_wb_addr
    dut.ex_mem_fp_reg_write.value = 0
    dut.ex_mem_fd_addr.value = non_matching_addr

    await _assert_outputs(dut, 0x0, 0x0, 0x0, "baseline initialization")

    channels = (
        ("a", ex_addrs[0], (0x2, 0x0, 0x0)),
        ("b", ex_addrs[1], (0x0, 0x2, 0x0)),
        ("c", ex_addrs[2], (0x0, 0x0, 0x2)),
    )

    for ch_name, match_addr, expected_active in channels:
        # Match destination address while EX/MEM write enable is inactive
        dut.ex_mem_fp_reg_write.value = 0
        dut.ex_mem_fd_addr.value = match_addr
        await _assert_outputs(
            dut,
            0x0,
            0x0,
            0x0,
            f"channel {ch_name} match with ex_mem_fp_reg_write=0",
        )

        # Activate EX/MEM write enable on matching address
        dut.ex_mem_fp_reg_write.value = 1
        await _assert_outputs(
            dut,
            expected_active[0],
            expected_active[1],
            expected_active[2],
            f"channel {ch_name} match with ex_mem_fp_reg_write=1",
        )

        # Deactivate EX/MEM write enable on matching address
        dut.ex_mem_fp_reg_write.value = 0
        await _assert_outputs(
            dut,
            0x0,
            0x0,
            0x0,
            f"channel {ch_name} match after ex_mem_fp_reg_write returns to 0",
        )

        # Re-assert EX/MEM write enable, then move destination away while write enable stays active
        dut.ex_mem_fp_reg_write.value = 1
        await _assert_outputs(
            dut,
            expected_active[0],
            expected_active[1],
            expected_active[2],
            f"channel {ch_name} match re-enabled before address change",
        )

        dut.ex_mem_fd_addr.value = non_matching_addr
        await _assert_outputs(
            dut,
            0x0,
            0x0,
            0x0,
            f"channel {ch_name} after ex_mem_fd_addr moves to non-matching 0x{non_matching_addr:02x}",
        )
