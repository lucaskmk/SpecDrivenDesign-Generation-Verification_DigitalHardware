import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def write_enable_low_keeps_register_at_rising_edge(dut):
    """A rising edge with we low leaves the addressed register unchanged."""
    target = 0x05
    previous_word = 0x11223344
    offered_word = 0xA5C3F00F

    async def settle():
        await Timer(1, unit="ns")

    def check_read_ports(expected, stage):
        observed = (
            int(dut.rdata1.value),
            int(dut.rdata2.value),
            int(dut.rdata3.value),
        )
        assert observed == (expected, expected, expected), (
            f"{stage}: expected all read ports to show 0x{expected:08X}, "
            f"observed {[f'0x{v:08X}' for v in observed]}"
        )

    # Initialize every input and apply the asynchronous reset.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.we.value = 0
    dut.waddr.value = 0x00
    dut.wdata.value = 0x00000000
    dut.raddr1.value = target
    dut.raddr2.value = target
    dut.raddr3.value = target
    await settle()
    dut.rst.value = 0
    await settle()

    # Support: one enabled write gives the target a known nonzero value.
    dut.we.value = 1
    dut.waddr.value = target
    dut.wdata.value = previous_word
    await settle()
    dut.clk.value = 1
    await settle()
    dut.clk.value = 0
    await settle()
    dut.we.value = 0
    await settle()

    # Focal stimulus: offer a different word with write enable deasserted.
    dut.wdata.value = offered_word
    await settle()
    check_read_ports(previous_word, "we low, before the rising edge")

    dut.clk.value = 1
    await settle()
    check_read_ports(previous_word, "we low, after the rising edge")
