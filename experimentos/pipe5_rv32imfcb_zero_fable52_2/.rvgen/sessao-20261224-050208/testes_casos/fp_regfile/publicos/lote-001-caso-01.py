import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_fp_regfile_reset_outputs_zero_without_clock(dut):
    """While rst is high and clk never rises, all three read ports output zero."""
    # Drive every input to a known binary value. clk is held static at 0 for the
    # whole test, so no rising edge is ever produced.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.we.value = 0
    dut.waddr.value = 0x00
    dut.wdata.value = 0x00000000
    dut.raddr1.value = 0x00
    dut.raddr2.value = 0x00
    dut.raddr3.value = 0x00

    await Timer(1, unit="ns")

    # Boundary addresses 0 and 31 plus one middle address, rotated so that every
    # port sees every address; then the same address on all three ports.
    address_sets = [
        (0x00, 0x11, 0x1F),
        (0x11, 0x1F, 0x00),
        (0x1F, 0x00, 0x11),
        (0x00, 0x00, 0x00),
        (0x1F, 0x1F, 0x1F),
        (0x11, 0x11, 0x11),
    ]

    for addr1, addr2, addr3 in address_sets:
        dut.raddr1.value = addr1
        dut.raddr2.value = addr2
        dut.raddr3.value = addr3

        await Timer(1, unit="ns")

        assert int(dut.rst.value) == 1, (
            f"rst must stay asserted: expected 1, observed {int(dut.rst.value)}"
        )
        assert int(dut.clk.value) == 0, (
            f"clk must stay static: expected 0, observed {int(dut.clk.value)}"
        )

        observations = (
            ("rdata1", addr1, dut.rdata1),
            ("rdata2", addr2, dut.rdata2),
            ("rdata3", addr3, dut.rdata3),
        )
        for name, addr, signal in observations:
            value = signal.value
            assert value.is_resolvable, (
                f"{name} during reset at address 0x{addr:02X}: expected 0x00000000, "
                f"observed non-binary value {value}"
            )
            observed = int(value)
            assert observed == 0x00000000, (
                f"{name} during reset at address 0x{addr:02X}: expected 0x00000000, "
                f"observed 0x{observed:08X}"
            )
