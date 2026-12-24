import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


@cocotb.test()
async def test_fsqrt_selected_by_fp_op(dut):
    """fp_op = FSQRT.S delivers the exact root of fs1, not fs1 / fs2."""
    op_fsqrt = 0x1
    rm_rne = 0x0
    radicand = 0x40800000  # 4.0
    ignored_fs2 = 0x41000000  # 8.0
    expected_root = 0x40000000  # sqrt(4.0) = 2.0, exact
    wrong_quotient = 0x3F000000  # 4.0 / 8.0 = 0.5, exact
    max_edges = 64

    # Drive every input to a known value while reset is asserted.
    dut.rst.value = 1
    dut.start.value = 0
    dut.kill.value = 0
    dut.fp_op.value = 0x0
    dut.rm.value = rm_rne
    dut.fs1.value = 0x00000000
    dut.fs2.value = 0x00000000
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Release reset away from the sampling edge.
    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.rst.value = 0

    # Present a single request while idle; it is accepted on the next edge.
    dut.fp_op.value = op_fsqrt
    dut.fs1.value = radicand
    dut.fs2.value = ignored_fs2
    dut.start.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Withdraw the request after acceptance.
    dut.start.value = 0

    # Support condition: completion within the contractual edge limit.
    completed = False
    for _ in range(max_edges):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        if int(dut.done.value) == 1:
            completed = True
            break
    assert completed, (
        f"FSQRT.S: expected done = 1 within {max_edges} edges after "
        f"acceptance, observed done = {int(dut.done.value)}"
    )

    # Still inside the completion cycle: result and flags are valid.
    observed_result = int(dut.result.value)
    observed_flags = int(dut.flags.value)

    assert observed_result == expected_root, (
        f"FSQRT.S fs1=0x{radicand:08X} fs2=0x{ignored_fs2:08X}: "
        f"expected result 0x{expected_root:08X}, "
        f"observed 0x{observed_result:08X} "
        f"(the quotient fs1 / fs2 would be 0x{wrong_quotient:08X})"
    )
    assert observed_flags == 0x00, (
        f"FSQRT.S fs1=0x{radicand:08X}: expected flags 0x00, "
        f"observed 0x{observed_flags:02X}"
    )
