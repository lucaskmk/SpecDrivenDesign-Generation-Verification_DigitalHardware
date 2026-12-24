import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


def ref_pattern(index):
    """Reference pattern V(i) = (i * 0x08040201) XOR 0x5A5A5A5A (mod 2^32)."""
    return ((index * 0x08040201) ^ 0x5A5A5A5A) & 0xFFFFFFFF


def read_ports(dut):
    """Return both read port values as integers."""
    return int(dut.rs1_data.value), int(dut.rs2_data.value)


@cocotb.test()
async def test_regfile_write_attempt_during_reset_is_discarded(dut):
    """A rising edge taken while rst = 1 writes nothing, even with we = 1 and a writable rd_addr."""
    # Writable targets: lowest (x1) and highest (x31) boundaries plus two inner indices.
    targets = [0x01, 0x05, 0x10, 0x1F]

    # Drive every input to a known value with reset asserted.
    dut.rst.value = 1
    dut.we.value = 0
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000

    # Single clock for the DUT.
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(1, unit="ns")

    # Enabled write attempts while rst stays high, each held across a rising edge.
    for index in targets:
        value = ref_pattern(index)

        # Drive inputs away from the rising edge.
        await FallingEdge(dut.clk)
        dut.rst.value = 1
        dut.we.value = 1
        dut.rd_addr.value = index
        dut.rd_data.value = value
        dut.rs1_addr.value = index
        dut.rs2_addr.value = index
        await Timer(1, unit="ns")

        rs1, rs2 = read_ports(dut)
        assert (rs1, rs2) == (0x00000000, 0x00000000), (
            f"rst=1 with pending write of 0x{value:08X} to rd_addr=0x{index:02X} "
            f"(rs1_addr=rs2_addr=0x{index:02X}), before the rising edge: "
            "expected rs1_data=0x00000000 and rs2_data=0x00000000, "
            f"observed rs1_data=0x{rs1:08X} and rs2_data=0x{rs2:08X}"
        )

        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        rs1, rs2 = read_ports(dut)
        assert (rs1, rs2) == (0x00000000, 0x00000000), (
            f"rst=1 with write of 0x{value:08X} to rd_addr=0x{index:02X} "
            f"(rs1_addr=rs2_addr=0x{index:02X}), after the rising edge: "
            "expected rs1_data=0x00000000 and rs2_data=0x00000000, "
            f"observed rs1_data=0x{rs1:08X} and rs2_data=0x{rs2:08X}"
        )

    # Away from the rising edge: first drop we, then release rst.
    await FallingEdge(dut.clk)
    dut.we.value = 0
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Every targeted register must read zero on both ports after release.
    for index in targets:
        dut.rs1_addr.value = index
        dut.rs2_addr.value = index
        await Timer(1, unit="ns")

        rs1, rs2 = read_ports(dut)
        assert (rs1, rs2) == (0x00000000, 0x00000000), (
            f"After rst release, targeted register rs1_addr=rs2_addr=0x{index:02X} "
            f"(attempted value 0x{ref_pattern(index):08X} during reset): "
            "expected rs1_data=0x00000000 and rs2_data=0x00000000, "
            f"observed rs1_data=0x{rs1:08X} and rs2_data=0x{rs2:08X}"
        )

    # Witness sweep: no attempted write was stored or diverted to any register.
    for index in range(32):
        dut.rs1_addr.value = index
        dut.rs2_addr.value = index
        await Timer(1, unit="ns")

        rs1, rs2 = read_ports(dut)
        assert (rs1, rs2) == (0x00000000, 0x00000000), (
            f"After rst release, sweep at rs1_addr=rs2_addr=0x{index:02X}: "
            "expected rs1_data=0x00000000 and rs2_data=0x00000000, "
            f"observed rs1_data=0x{rs1:08X} and rs2_data=0x{rs2:08X}"
        )
