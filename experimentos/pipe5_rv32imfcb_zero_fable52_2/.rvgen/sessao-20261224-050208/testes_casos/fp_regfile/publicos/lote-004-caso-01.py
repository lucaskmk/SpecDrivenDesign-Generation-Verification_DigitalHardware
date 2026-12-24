import cocotb
from cocotb.triggers import Timer


WRITE_ADDR = 0x00
WRITE_WORD = 0xC3A55A96


def read_resolved(signal, name):
    """Return the integer value of an output, failing clearly if it is not fully resolved."""
    value = signal.value
    assert value.is_resolvable, (
        f"{name}: expected a fully resolved value 0x{WRITE_WORD:08X}, observed {value}"
    )
    return int(value)


@cocotb.test()
async def test_fp_regfile_bypass_all_three_ports(dut):
    """Bypass reaches rdata1, rdata2 and rdata3 when all read addresses equal waddr."""
    # Support: drive every input to a known value; the clock is held static at 0.
    dut.clk.value = 0
    dut.rst.value = 0
    dut.raddr1.value = WRITE_ADDR
    dut.raddr2.value = WRITE_ADDR
    dut.raddr3.value = WRITE_ADDR
    dut.we.value = 0
    dut.waddr.value = WRITE_ADDR
    dut.wdata.value = 0x00000000
    await Timer(1, unit="ns")

    # Support: asynchronous reset pulse with no clock edge -> all registers are zero.
    dut.rst.value = 1
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Focal: no rising clock edge; all three read ports on the write address, we high.
    dut.raddr1.value = WRITE_ADDR
    dut.raddr2.value = WRITE_ADDR
    dut.raddr3.value = WRITE_ADDR
    dut.waddr.value = WRITE_ADDR
    dut.wdata.value = WRITE_WORD
    dut.we.value = 1
    await Timer(1, unit="ns")

    observed1 = read_resolved(dut.rdata1, "rdata1")
    observed2 = read_resolved(dut.rdata2, "rdata2")
    observed3 = read_resolved(dut.rdata3, "rdata3")

    assert observed1 == WRITE_WORD, (
        f"bypass on rdata1: expected 0x{WRITE_WORD:08X}, observed 0x{observed1:08X}"
    )

    assert observed2 != 0x00000000, (
        f"bypass on rdata2: expected non-zero 0x{WRITE_WORD:08X}, "
        f"observed 0x{observed2:08X}"
    )
    assert observed2 == WRITE_WORD, (
        f"bypass on rdata2: expected 0x{WRITE_WORD:08X}, observed 0x{observed2:08X}"
    )

    assert observed3 != 0x00000000, (
        f"bypass on rdata3: expected non-zero 0x{WRITE_WORD:08X}, "
        f"observed 0x{observed3:08X}"
    )
    assert observed3 == WRITE_WORD, (
        f"bypass on rdata3: expected 0x{WRITE_WORD:08X}, observed 0x{observed3:08X}"
    )
