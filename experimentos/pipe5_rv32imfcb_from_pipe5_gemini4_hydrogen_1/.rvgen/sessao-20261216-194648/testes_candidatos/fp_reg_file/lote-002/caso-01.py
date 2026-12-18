import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_fp_reg_file_three_port_comb_read_and_aliasing(dut):
    """Verify independent 3-port combinational reads, port isolation, and address aliasing."""
    patterns = [0x40000001 + (idx * 0x00010101) for idx in range(32)]

    # Drive all inputs to known values before starting clock and reset.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.fs1_addr.value = 0x0
    dut.fs2_addr.value = 0x1
    dut.fs3_addr.value = 0x1E
    dut.fd_addr.value = 0x0
    dut.fd_data.value = 0x00000000
    dut.fp_reg_write.value = 0

    cocotb.start_soon(Clock(dut.clk, 1000, unit="ns").start())

    # Apply asynchronous reset, then release reset.
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Populate all 32 registers (f0 through f31) with pairwise-distinct nonzero patterns.
    dut.fp_reg_write.value = 1
    for idx in range(32):
        dut.fd_addr.value = idx
        dut.fd_data.value = patterns[idx]
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

    # Disable write enable before testing combinational reads.
    dut.fp_reg_write.value = 0
    dut.fd_addr.value = 0x0
    dut.fd_data.value = 0x00000000
    await Timer(1, unit="ns")

    # Sweep fs1_addr across f0..f31 while holding fs2_addr and fs3_addr steady.
    steady_fs2 = 0x01
    steady_fs3 = 0x1E
    dut.fs2_addr.value = steady_fs2
    dut.fs3_addr.value = steady_fs3
    for idx in range(32):
        dut.fs1_addr.value = idx
        await Timer(1, unit="ns")
        got1 = int(dut.fs1_data.value)
        got2 = int(dut.fs2_data.value)
        got3 = int(dut.fs3_data.value)
        assert got1 == patterns[idx], (
            f"fs1 sweep at 0x{idx:02X}: expected fs1_data = 0x{patterns[idx]:08X}, "
            f"got 0x{got1:08X}"
        )
        assert got2 == patterns[steady_fs2], (
            f"fs1 sweep at 0x{idx:02X}: expected steady fs2_data = 0x{patterns[steady_fs2]:08X}, "
            f"got 0x{got2:08X}"
        )
        assert got3 == patterns[steady_fs3], (
            f"fs1 sweep at 0x{idx:02X}: expected steady fs3_data = 0x{patterns[steady_fs3]:08X}, "
            f"got 0x{got3:08X}"
        )

    # Sweep fs2_addr across f0..f31 while holding fs1_addr and fs3_addr steady.
    steady_fs1 = 0x00
    steady_fs3 = 0x1F
    dut.fs1_addr.value = steady_fs1
    dut.fs3_addr.value = steady_fs3
    for idx in range(32):
        dut.fs2_addr.value = idx
        await Timer(1, unit="ns")
        got1 = int(dut.fs1_data.value)
        got2 = int(dut.fs2_data.value)
        got3 = int(dut.fs3_data.value)
        assert got2 == patterns[idx], (
            f"fs2 sweep at 0x{idx:02X}: expected fs2_data = 0x{patterns[idx]:08X}, "
            f"got 0x{got2:08X}"
        )
        assert got1 == patterns[steady_fs1], (
            f"fs2 sweep at 0x{idx:02X}: expected steady fs1_data = 0x{patterns[steady_fs1]:08X}, "
            f"got 0x{got1:08X}"
        )
        assert got3 == patterns[steady_fs3], (
            f"fs2 sweep at 0x{idx:02X}: expected steady fs3_data = 0x{patterns[steady_fs3]:08X}, "
            f"got 0x{got3:08X}"
        )

    # Sweep fs3_addr across f0..f31 while holding fs1_addr and fs2_addr steady.
    steady_fs1 = 0x05
    steady_fs2 = 0x1A
    dut.fs1_addr.value = steady_fs1
    dut.fs2_addr.value = steady_fs2
    for idx in range(32):
        dut.fs3_addr.value = idx
        await Timer(1, unit="ns")
        got1 = int(dut.fs1_data.value)
        got2 = int(dut.fs2_data.value)
        got3 = int(dut.fs3_data.value)
        assert got3 == patterns[idx], (
            f"fs3 sweep at 0x{idx:02X}: expected fs3_data = 0x{patterns[idx]:08X}, "
            f"got 0x{got3:08X}"
        )
        assert got1 == patterns[steady_fs1], (
            f"fs3 sweep at 0x{idx:02X}: expected steady fs1_data = 0x{patterns[steady_fs1]:08X}, "
            f"got 0x{got1:08X}"
        )
        assert got2 == patterns[steady_fs2], (
            f"fs3 sweep at 0x{idx:02X}: expected steady fs2_data = 0x{patterns[steady_fs2]:08X}, "
            f"got 0x{got2:08X}"
        )

    # Verify pairwise read-address aliasing across all three port pairs.
    pairwise_cases = [
        (0x00, 0x00, 0x1F),
        (0x07, 0x07, 0x12),
        (0x00, 0x10, 0x00),
        (0x09, 0x03, 0x09),
        (0x1F, 0x00, 0x00),
        (0x04, 0x15, 0x15),
    ]
    for a1, a2, a3 in pairwise_cases:
        dut.fs1_addr.value = a1
        dut.fs2_addr.value = a2
        dut.fs3_addr.value = a3
        await Timer(1, unit="ns")
        got1 = int(dut.fs1_data.value)
        got2 = int(dut.fs2_data.value)
        got3 = int(dut.fs3_data.value)
        assert got1 == patterns[a1], (
            f"Pairwise alias ({a1:#04x}, {a2:#04x}, {a3:#04x}): "
            f"expected fs1_data = 0x{patterns[a1]:08X}, got 0x{got1:08X}"
        )
        assert got2 == patterns[a2], (
            f"Pairwise alias ({a1:#04x}, {a2:#04x}, {a3:#04x}): "
            f"expected fs2_data = 0x{patterns[a2]:08X}, got 0x{got2:08X}"
        )
        assert got3 == patterns[a3], (
            f"Pairwise alias ({a1:#04x}, {a2:#04x}, {a3:#04x}): "
            f"expected fs3_data = 0x{patterns[a3]:08X}, got 0x{got3:08X}"
        )

    # Verify triple read-address aliasing (fs1_addr == fs2_addr == fs3_addr).
    for shared_idx in (0x00, 0x10, 0x1F):
        dut.fs1_addr.value = shared_idx
        dut.fs2_addr.value = shared_idx
        dut.fs3_addr.value = shared_idx
        await Timer(1, unit="ns")
        got1 = int(dut.fs1_data.value)
        got2 = int(dut.fs2_data.value)
        got3 = int(dut.fs3_data.value)
        expected = patterns[shared_idx]
        assert got1 == expected and got2 == expected and got3 == expected, (
            f"Triple alias at 0x{shared_idx:02X}: expected all ports = 0x{expected:08X}, "
            f"got fs1=0x{got1:08X}, fs2=0x{got2:08X}, fs3=0x{got3:08X}"
        )
