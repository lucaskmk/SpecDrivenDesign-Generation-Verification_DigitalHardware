import cocotb
from cocotb.triggers import Timer


WRITE_REG = 0x0D      # x13: representative non-zero, non-boundary register
OTHER_REG = 0x16      # x22: different non-zero register, never written
BYPASS_WORD = 0xC3A5961E  # distinctive non-zero word, all four bytes different


@cocotb.test()
async def test_regfile_bypass_hits_read_port2_only(dut):
    """Pending write with waddr == raddr2 and waddr /= raddr1: rdata2 returns wdata
    combinationally (no clock edge) while rdata1 returns its own stored value."""

    # ---- Support: asynchronous reset with the clock held idle (no edge ever) ----
    dut.clk.value = 0
    dut.rst.value = 1
    dut.we.value = 0
    dut.waddr.value = 0x00
    dut.wdata.value = 0x00000000
    dut.raddr1.value = OTHER_REG
    dut.raddr2.value = WRITE_REG
    await Timer(2, unit="ns")

    dut.rst.value = 0
    await Timer(2, unit="ns")

    # Precondition: both addressed registers hold zero after reset (bypass inactive).
    pre1 = int(dut.rdata1.value)
    pre2 = int(dut.rdata2.value)
    assert pre1 == 0x00000000, (
        f"precondition after reset: expected rdata1=0x00000000, observed 0x{pre1:08X}"
    )
    assert pre2 == 0x00000000, (
        f"precondition after reset: expected rdata2=0x00000000, observed 0x{pre2:08X}"
    )

    # ---- Focal: pending write matching read port 2 only, no clock edge ----
    dut.waddr.value = WRITE_REG
    dut.wdata.value = BYPASS_WORD
    dut.we.value = 1
    await Timer(2, unit="ns")

    observed2 = int(dut.rdata2.value)
    observed1 = int(dut.rdata1.value)

    assert observed2 == BYPASS_WORD, (
        f"bypass on read port 2 (waddr=raddr2=0x{WRITE_REG:02X}, we=1, no clock edge): "
        f"expected rdata2=0x{BYPASS_WORD:08X}, observed 0x{observed2:08X}"
    )
    assert observed1 != BYPASS_WORD, (
        f"bypass leaked to non-matching read port 1 (raddr1=0x{OTHER_REG:02X}, "
        f"waddr=0x{WRITE_REG:02X}): expected rdata1=0x00000000, observed 0x{observed1:08X}"
    )
    assert observed1 == 0x00000000, (
        f"read port 1 must return the stored value of its own register "
        f"(raddr1=0x{OTHER_REG:02X}): expected rdata1=0x00000000, observed 0x{observed1:08X}"
    )

    # Leave the DUT in a quiescent state (still no clock edge applied).
    dut.we.value = 0
    await Timer(1, unit="ns")
