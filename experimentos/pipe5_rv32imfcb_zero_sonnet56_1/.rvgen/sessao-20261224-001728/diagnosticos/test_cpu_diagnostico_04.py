import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, Timer

NOP = 0x00000013
PROGRAM = {
    0x00: 0x10002223,  # sw x0, 0x104(x0)   control store, no jump needed
    0x04: 0x0100006F,  # jal x0, +0x10      target is 0x14
    0x14: 0x10002023,  # sw x0, 0x100(x0)   store at the jump target
    0x18: 0x0000006F,  # jal x0, 0          halt loop
}


def fetch(address):
    """Return the four little-endian bytes starting at a byte address."""
    base = address & 0xFFFFFFFC
    pair = PROGRAM.get(base, NOP) | (PROGRAM.get((base + 0x4) & 0xFFFFFFFF, NOP) << 32)
    return (pair >> (0x8 * (address & 0x3))) & 0xFFFFFFFF


def observe(signal):
    """Return an int, or the raw string if the value has unknown bits."""
    value = signal.value
    return int(value) if value.is_resolvable else str(value)


@cocotb.test()
async def test_store_before_and_after_jump(dut):
    dut.rst.value = 1
    dut.instr_data.value = NOP
    dut.data_read_data.value = 0x00000000
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Hold reset over several edges and release it on a falling edge.
    for _ in range(0x3):
        await FallingEdge(dut.clk)
    dut.rst.value = 0

    fetches = []
    writes = []
    for cycle in range(0x28):
        address = observe(dut.instr_addr)
        fetches.append(hex(address) if isinstance(address, int) else address)
        dut.instr_data.value = fetch(address) if isinstance(address, int) else NOP
        await Timer(1, unit="ns")

        # Sample before the rising edge that commits the store.
        write_enable = str(dut.data_write.value)
        if write_enable != "0":
            writes.append((
                cycle,
                write_enable,
                observe(dut.data_addr),
                observe(dut.data_width),
                observe(dut.data_write_data),
            ))
        await FallingEdge(dut.clk)

    observed = [entry[1:] for entry in writes]
    expected = [("1", 0x104, 0x2, 0x0), ("1", 0x100, 0x2, 0x0)]
    assert observed == expected, (
        f"expected (data_write, addr, width, data) = {expected}; "
        f"observed (cycle, data_write, addr, width, data) = {writes}; "
        f"instr_addr per cycle = {fetches}"
    )
