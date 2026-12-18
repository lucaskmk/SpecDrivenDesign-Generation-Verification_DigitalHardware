import cocotb
from cocotb.triggers import Timer


def _assert_outputs(dut, expected_fwd, phase):
    expected_ports = (
        ("fp_fwd_a", dut.fp_fwd_a, expected_fwd["a"]),
        ("fp_fwd_b", dut.fp_fwd_b, expected_fwd["b"]),
        ("fp_fwd_c", dut.fp_fwd_c, expected_fwd["c"]),
    )
    for name, port, expected in expected_ports:
        observed = int(port.value)
        assert observed == expected, (
            f"{phase}: expected {name} = 0x{expected:x}, observed 0x{observed:x}"
        )

    bypass_ports = (
        ("fp_wb_bypass_a", dut.fp_wb_bypass_a),
        ("fp_wb_bypass_b", dut.fp_wb_bypass_b),
        ("fp_wb_bypass_c", dut.fp_wb_bypass_c),
    )
    for name, port in bypass_ports:
        observed = int(port.value)
        assert observed == 0, (
            f"{phase}: expected {name} = 0, observed {observed}"
        )


@cocotb.test()
async def test_fp_forwarding_unit_ex_load_disqualified_no_wb(dut):
    # Assign mutually distinct non-zero register indices to all ID, EX, and MEM/WB ports.
    ex_addrs = {
        "a": 0x04,
        "b": 0x05,
        "c": 0x06,
    }
    dut.id_fs1_addr.value = 0x01
    dut.id_fs2_addr.value = 0x02
    dut.id_fs3_addr.value = 0x03
    dut.ex_fs1_addr.value = ex_addrs["a"]
    dut.ex_fs2_addr.value = ex_addrs["b"]
    dut.ex_fs3_addr.value = ex_addrs["c"]
    dut.mem_wb_fp_reg_write.value = 0
    dut.mem_wb_fd_addr.value = 0x07
    dut.ex_mem_fp_reg_write.value = 0
    dut.ex_mem_fp_mem_read.value = 0
    dut.ex_mem_fd_addr.value = 0x08

    await Timer(1, unit="ns")
    _assert_outputs(dut, {"a": 0x0, "b": 0x0, "c": 0x0}, "baseline EX_NO_FWD")

    for channel in ("a", "b", "c"):
        dut.ex_mem_fp_reg_write.value = 1
        dut.ex_mem_fd_addr.value = ex_addrs[channel]
        dut.ex_mem_fp_mem_read.value = 0
        await Timer(1, unit="ns")

        expected_active = {"a": 0x0, "b": 0x0, "c": 0x0}
        expected_active[channel] = 0x2
        _assert_outputs(
            dut,
            expected_active,
            f"channel {channel} EX/MEM forwarding active (ex_mem_fp_mem_read=0)",
        )

        dut.ex_mem_fp_mem_read.value = 1
        await Timer(1, unit="ns")
        _assert_outputs(
            dut,
            {"a": 0x0, "b": 0x0, "c": 0x0},
            f"channel {channel} EX/MEM load disqualified (ex_mem_fp_mem_read=1)",
        )

        dut.ex_mem_fp_mem_read.value = 0
        await Timer(1, unit="ns")
        _assert_outputs(
            dut,
            expected_active,
            f"channel {channel} EX/MEM forwarding recovered (ex_mem_fp_mem_read=0)",
        )
