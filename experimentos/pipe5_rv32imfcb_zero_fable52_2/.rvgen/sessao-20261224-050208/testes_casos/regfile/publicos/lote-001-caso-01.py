import cocotb
from cocotb.triggers import Timer


ZERO_WORD = 0x00000000
NUM_REGS = 32


async def sweep_and_check_zero(dut, phase):
    """Sweep both read addresses over all 32 indices and require zero on both ports."""
    for idx in range(NUM_REGS):
        # Port 1 reads idx; port 2 reads the mirrored index so both ports
        # cover all 32 addresses with different addresses in the same step.
        addr1 = idx
        addr2 = (NUM_REGS - 1) - idx
        dut.raddr1.value = addr1
        dut.raddr2.value = addr2

        await Timer(1, unit="ns")

        assert dut.rdata1.value.is_resolvable, (
            f"{phase}: rdata1 for raddr1=0x{addr1:02X} expected 0x{ZERO_WORD:08X}, "
            f"observed unresolved value {dut.rdata1.value}"
        )
        assert dut.rdata2.value.is_resolvable, (
            f"{phase}: rdata2 for raddr2=0x{addr2:02X} expected 0x{ZERO_WORD:08X}, "
            f"observed unresolved value {dut.rdata2.value}"
        )

        observed1 = int(dut.rdata1.value)
        observed2 = int(dut.rdata2.value)

        assert observed1 == ZERO_WORD, (
            f"{phase}: rdata1 for raddr1=0x{addr1:02X} expected 0x{ZERO_WORD:08X}, "
            f"observed 0x{observed1:08X}"
        )
        assert observed2 == ZERO_WORD, (
            f"{phase}: rdata2 for raddr2=0x{addr2:02X} expected 0x{ZERO_WORD:08X}, "
            f"observed 0x{observed2:08X}"
        )

    # Same register on both ports, for the lowest and highest index.
    for idx in (0x00, 0x1F):
        dut.raddr1.value = idx
        dut.raddr2.value = idx

        await Timer(1, unit="ns")

        observed1 = int(dut.rdata1.value)
        observed2 = int(dut.rdata2.value)

        assert observed1 == ZERO_WORD, (
            f"{phase}: rdata1 for raddr1=raddr2=0x{idx:02X} expected 0x{ZERO_WORD:08X}, "
            f"observed 0x{observed1:08X}"
        )
        assert observed2 == ZERO_WORD, (
            f"{phase}: rdata2 for raddr1=raddr2=0x{idx:02X} expected 0x{ZERO_WORD:08X}, "
            f"observed 0x{observed2:08X}"
        )


@cocotb.test()
async def test_regfile_async_reset_reads_zero_without_clock_edge(dut):
    """Asynchronous reset alone (no clock edge) makes all 32 registers read zero on both ports,
    and they still read zero after reset is released with no clock edge and no write."""
    # Drive every input to a defined value. The clock is held idle low for the
    # whole test, so no rising edge ever occurs.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.we.value = 0
    dut.waddr.value = 0x00
    dut.wdata.value = 0x00000000
    dut.raddr1.value = 0x00
    dut.raddr2.value = 0x00

    # Let the asynchronous reset take effect and the outputs settle.
    await Timer(2, unit="ns")

    await sweep_and_check_zero(dut, "rst asserted, no clock edge")

    # Release reset: still no clock edge, write enable still inactive.
    dut.rst.value = 0
    await Timer(2, unit="ns")

    await sweep_and_check_zero(dut, "rst released, no clock edge, we=0")
