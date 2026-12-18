import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


def _assert_ports(dut, exp1: int, exp2: int, exp3: int, context: str) -> None:
    obs1 = int(dut.fs1_data.value)
    obs2 = int(dut.fs2_data.value)
    obs3 = int(dut.fs3_data.value)
    assert obs1 == exp1, (
        f"{context}: expected fs1_data = 0x{exp1:08X}, got 0x{obs1:08X}"
    )
    assert obs2 == exp2, (
        f"{context}: expected fs2_data = 0x{exp2:08X}, got 0x{obs2:08X}"
    )
    assert obs3 == exp3, (
        f"{context}: expected fs3_data = 0x{exp3:08X}, got 0x{obs3:08X}"
    )


@cocotb.test()
async def test_fp_reg_file_write_to_read_bypass(dut):
    """Verify combinational write-to-read bypass across all eight port-match subsets,
    pending data updates, write-enable toggling, and synchronous commit for f0 and f5."""
    dut.clk.value = 0
    dut.rst.value = 1
    dut.fs1_addr.value = 0x00
    dut.fs2_addr.value = 0x05
    dut.fs3_addr.value = 0x0A
    dut.fd_addr.value = 0x00
    dut.fd_data.value = 0x00000000
    dut.fp_reg_write.value = 0

    cocotb.start_soon(Clock(dut.clk, 100, unit="ns").start())

    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Populate f0 (0x00) and three nonzero registers with distinct stored values.
    stored = {
        0x00: 0xA0000001,
        0x05: 0xA0000005,
        0x0A: 0xA000000A,
        0x1F: 0xA000001F,
    }
    for addr, value in stored.items():
        dut.fd_addr.value = addr
        dut.fd_data.value = value
        dut.fp_reg_write.value = 1
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

    dut.fp_reg_write.value = 0
    dut.fd_data.value = 0x00000000
    await Timer(1, unit="ns")

    scenarios = [
        (0x00, (0x05, 0x0A, 0x1F), 0xB0000001, 0xC0000001),
        (0x05, (0x00, 0x0A, 0x1F), 0xB0000005, 0xC0000005),
    ]

    for target_addr, other_addrs, pending_d1, pending_d2 in scenarios:
        # Align to right after a rising edge so all combinational checks occur in one cycle.
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        dut.fd_addr.value = target_addr
        dut.fd_data.value = pending_d1
        dut.fp_reg_write.value = 1

        # Exercise all eight port-match subsets while fp_reg_write = 1.
        for subset in range(8):
            m1 = bool(subset & 0x1)
            m2 = bool(subset & 0x2)
            m3 = bool(subset & 0x4)

            a1 = target_addr if m1 else other_addrs[0]
            a2 = target_addr if m2 else other_addrs[1]
            a3 = target_addr if m3 else other_addrs[2]

            dut.fs1_addr.value = a1
            dut.fs2_addr.value = a2
            dut.fs3_addr.value = a3
            await Timer(1, unit="ns")

            exp1 = pending_d1 if m1 else stored[a1]
            exp2 = pending_d1 if m2 else stored[a2]
            exp3 = pending_d1 if m3 else stored[a3]
            _assert_ports(
                dut,
                exp1,
                exp2,
                exp3,
                f"bypass subset 0x{subset:01X} for fd_addr=0x{target_addr:02X}",
            )

        # Hold partial match (fs1 and fs3 match fd_addr; fs2 does not) and update fd_data.
        dut.fs1_addr.value = target_addr
        dut.fs2_addr.value = other_addrs[1]
        dut.fs3_addr.value = target_addr
        dut.fd_data.value = pending_d2
        await Timer(1, unit="ns")
        _assert_ports(
            dut,
            pending_d2,
            stored[other_addrs[1]],
            pending_d2,
            f"updated pending fd_data for fd_addr=0x{target_addr:02X}",
        )

        # Toggle fp_reg_write to 0: matching ports must revert combinationally to stored value.
        dut.fp_reg_write.value = 0
        await Timer(1, unit="ns")
        _assert_ports(
            dut,
            stored[target_addr],
            stored[other_addrs[1]],
            stored[target_addr],
            f"fp_reg_write=0 revert for fd_addr=0x{target_addr:02X}",
        )

        # Re-assert fp_reg_write = 1: matching ports must bypass pending_d2 again.
        dut.fp_reg_write.value = 1
        await Timer(1, unit="ns")
        _assert_ports(
            dut,
            pending_d2,
            stored[other_addrs[1]],
            pending_d2,
            f"fp_reg_write=1 re-enable for fd_addr=0x{target_addr:02X}",
        )

        # Commit pending_d2 synchronously, then deassert fp_reg_write and clear fd_data.
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        dut.fp_reg_write.value = 0
        dut.fd_data.value = 0x00000000
        await Timer(1, unit="ns")
        _assert_ports(
            dut,
            pending_d2,
            stored[other_addrs[1]],
            pending_d2,
            f"post-commit stored read for fd_addr=0x{target_addr:02X}",
        )

        stored[target_addr] = pending_d2
