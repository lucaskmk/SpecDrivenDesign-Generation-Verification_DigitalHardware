import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def f0_retains_written_word_as_ordinary_register(dut):
    """A nonzero word written to f0 at a rising edge is read back from storage."""
    word = 0xCAFEF00D

    async def settle():
        await Timer(1, unit="ns")

    # Initialise every input and apply the asynchronous reset.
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

    # One enabled write to f0, with inputs stable across a single rising edge.
    dut.we.value = 1
    dut.waddr.value = 0x00
    dut.wdata.value = word
    await settle()

    dut.clk.value = 1
    await settle()
    dut.clk.value = 0
    await settle()

    # Disable the write (removing the bypass) and read f0 on all three ports.
    dut.we.value = 0
    dut.raddr1.value = 0x00
    dut.raddr2.value = 0x00
    dut.raddr3.value = 0x00
    await settle()

    observed = (
        int(dut.rdata1.value),
        int(dut.rdata2.value),
        int(dut.rdata3.value),
    )
    expected = (word, word, word)
    assert observed == expected, (
        "stored f0 read back with we low: expected "
        f"{[f'0x{v:08X}' for v in expected]}, observed "
        f"{[f'0x{v:08X}' for v in observed]}"
    )
