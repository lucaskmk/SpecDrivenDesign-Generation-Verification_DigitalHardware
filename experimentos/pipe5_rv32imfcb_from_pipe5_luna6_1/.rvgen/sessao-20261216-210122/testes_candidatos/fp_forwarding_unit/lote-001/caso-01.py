import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_unforwarded_input_data_pass_through(dut):
    dut.fs1_addr.value = 0x03
    dut.fs2_addr.value = 0x07
    dut.fs3_addr.value = 0x0B
    dut.fs1_data_in.value = 0x13579BDF
    dut.fs2_data_in.value = 0x2468ACE0
    dut.fs3_data_in.value = 0xA5C3697E
    dut.ex_mem_fp_write.value = 0
    dut.ex_mem_fp_load.value = 0
    dut.ex_mem_fd.value = 0x13
    dut.ex_mem_fp_result.value = 0x0F1E2D3C
    dut.mem_wb_fp_write.value = 0
    dut.mem_wb_fd.value = 0x17
    dut.mem_wb_fp_data.value = 0xC3D2E1F0

    await Timer(1, unit="ns")

    initial_outputs = (0x13579BDF, 0x2468ACE0, 0xA5C3697E)
    observed = (
        int(dut.fs1_data_out.value),
        int(dut.fs2_data_out.value),
        int(dut.fs3_data_out.value),
    )
    assert observed == initial_outputs, (
        f"Expected pass-through outputs {initial_outputs!r}, observed {observed!r}"
    )

    dut.fs1_data_in.value = 0xDEADBEEF
    await Timer(1, unit="ns")
    observed = (
        int(dut.fs1_data_out.value),
        int(dut.fs2_data_out.value),
        int(dut.fs3_data_out.value),
    )
    expected = (0xDEADBEEF, 0x2468ACE0, 0xA5C3697E)
    assert observed == expected, (
        f"Expected only fs1 output to follow its input, {expected!r}; observed {observed!r}"
    )

    dut.fs2_data_in.value = 0x10203040
    await Timer(1, unit="ns")
    observed = (
        int(dut.fs1_data_out.value),
        int(dut.fs2_data_out.value),
        int(dut.fs3_data_out.value),
    )
    expected = (0xDEADBEEF, 0x10203040, 0xA5C3697E)
    assert observed == expected, (
        f"Expected only fs2 output to follow its input, {expected!r}; observed {observed!r}"
    )

    dut.fs3_data_in.value = 0x55667788
    await Timer(1, unit="ns")
    observed = (
        int(dut.fs1_data_out.value),
        int(dut.fs2_data_out.value),
        int(dut.fs3_data_out.value),
    )
    expected = (0xDEADBEEF, 0x10203040, 0x55667788)
    assert observed == expected, (
        f"Expected only fs3 output to follow its input, {expected!r}; observed {observed!r}"
    )
