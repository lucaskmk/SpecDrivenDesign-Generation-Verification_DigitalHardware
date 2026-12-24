import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def pending_write_bypasses_to_matching_read_ports(dut):
    """An enabled pending write is visible on matching read ports before any edge."""
    target = 0x05
    pending = 0xA5C31E7B

    # Known initial state: clock held low for the whole test, reset asserted.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.we.value = 0
    dut.waddr.value = 0x00
    dut.wdata.value = 0x00000000
    dut.raddr1.value = 0x00
    dut.raddr2.value = 0x00
    dut.raddr3.value = 0x00
    await Timer(1, unit="ns")

    # Release reset with writes disabled.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Present the pending write and select its register on all read ports.
    dut.waddr.value = target
    dut.wdata.value = pending
    dut.raddr1.value = target
    dut.raddr2.value = target
    dut.raddr3.value = target
    dut.we.value = 1
    await Timer(1, unit="ns")

    observed = (
        int(dut.rdata1.value),
        int(dut.rdata2.value),
        int(dut.rdata3.value),
    )
    expected = (pending, pending, pending)
    assert observed == expected, (
        "write-through bypass before any clock edge: expected "
        f"{[f'0x{v:08X}' for v in expected]}, observed "
        f"{[f'0x{v:08X}' for v in observed]}"
    )
