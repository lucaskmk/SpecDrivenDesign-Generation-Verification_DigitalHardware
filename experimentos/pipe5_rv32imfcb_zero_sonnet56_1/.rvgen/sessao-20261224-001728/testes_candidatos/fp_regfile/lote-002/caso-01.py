import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def write_is_retained_after_rising_edge(dut):
    """A word written at a rising edge is read back once we is deasserted."""
    target = 0x05
    word = 0xC0FEBA5E

    async def settle():
        await Timer(1, unit="ns")

    # Known inputs under reset, clock low
    dut.clk.value = 0
    dut.rst.value = 1
    dut.we.value = 0
    dut.waddr.value = 0x00
    dut.wdata.value = 0x00000000
    dut.raddr1.value = 0x00
    dut.raddr2.value = 0x00
    dut.raddr3.value = 0x00
    await settle()

    dut.rst.value = 0
    await settle()

    # Present one enabled write while the clock is stable and low
    dut.we.value = 1
    dut.waddr.value = target
    dut.wdata.value = word
    dut.raddr1.value = target
    dut.raddr2.value = target
    dut.raddr3.value = target
    await settle()

    # One rising edge with stable inputs, then return the clock low
    dut.clk.value = 1
    await settle()
    dut.clk.value = 0
    await settle()

    # Remove the bypass: the value can now only come from stored state
    dut.we.value = 0
    await settle()

    for name in ("rdata1", "rdata2", "rdata3"):
        observed = int(getattr(dut, name).value)
        assert observed == word, (
            f"{name} after storing edge with we=0: expected 0x{word:08X}, "
            f"observed 0x{observed:08X}"
        )
