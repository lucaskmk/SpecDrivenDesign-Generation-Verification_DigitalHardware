import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


@cocotb.test()
async def test_fdiv_finite_by_zero_raises_dz(dut):
    """FDIV.S of a finite nonzero dividend by zero gives infinity with only DZ."""
    max_edges = 64
    fp_op_fdiv = 0x0
    rm_rne = 0x0
    dividend = 0x40400000  # +3.0: the nonzero fraction must not reach the result
    divisor = 0x00000000  # +0.0
    expected_result = 0x7F800000  # +infinity
    expected_flags = 0x08  # NV=0, DZ=1, OF=0, UF=0, NX=0

    # Drive every input to a known value before the clock starts.
    dut.rst.value = 1
    dut.start.value = 0
    dut.kill.value = 0
    dut.fp_op.value = fp_op_fdiv
    dut.rm.value = rm_rne
    dut.fs1.value = 0x00000000
    dut.fs2.value = 0x00000000
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Support: release reset away from the sampling edge.
    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.rst.value = 0

    # Support: present one request, accepted on the next rising edge (E0).
    dut.fs1.value = dividend
    dut.fs2.value = divisor
    dut.start.value = 1
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    dut.start.value = 0

    # Support: bounded wait for the completion cycle, edges E1 to E64.
    completed = False
    for _ in range(max_edges):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        if int(dut.done.value) == 1:
            completed = True
            break

    assert completed, (
        f"FDIV.S 0x{dividend:08X} / 0x{divisor:08X}: expected done = 1 within "
        f"{max_edges} edges after acceptance, observed done = 0"
    )

    # Focal behavior: compare both outputs while done is high.
    observed_result = int(dut.result.value)
    observed_flags = int(dut.flags.value)

    assert observed_result == expected_result, (
        f"FDIV.S 0x{dividend:08X} / 0x{divisor:08X}: expected result = "
        f"0x{expected_result:08X}, observed 0x{observed_result:08X}"
    )
    assert observed_flags == expected_flags, (
        f"FDIV.S 0x{dividend:08X} / 0x{divisor:08X}: expected flags = "
        f"0x{expected_flags:02X} (DZ only), observed 0x{observed_flags:02X}"
    )
