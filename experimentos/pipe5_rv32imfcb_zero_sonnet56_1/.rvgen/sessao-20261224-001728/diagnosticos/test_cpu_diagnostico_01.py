# test_cpu_diagnostico_01.py
#
# One store at address 0, then a halt loop:
#     0x00: sw  x0, 0x100(x0)
#     0x04: jal x0, 0
# The contract requires exactly one write, in the cycle between E3 and E4.
#
# How to read a failure (the message holds a per-cycle trace of the public ports):
# - fetched word at pc=0 is not 0x10002023: harness problem.
# - pc goes 0, 4, 8 and data_write stays '0': the DUT loses the store in decode or pipeline.
# - pc stays at 0: the DUT fetch is stalled or held in reset.
# - pc returns to 0 without a write: likely a trap on the store (mtvec = 0).
# - 'U' or 'X' on a port: a signal inside the DUT is undriven or in conflict.

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer

PROGRAM = {
    0x00000000: 0x10002023,  # sw x0, 0x100(x0)
    0x00000004: 0x0000006F,  # jal x0, 0
}
ROM = {
    base + i: (word >> (8 * i)) & 0xFF
    for base, word in PROGRAM.items()
    for i in range(4)
}


def to_int(text):
    """Return the integer value of a bit string, or None if it has metavalues."""
    return int(text, 2) if text and set(text) <= {"0", "1"} else None


def show(value):
    return "unresolved" if value is None else f"0x{value:08X}"


def fetch(address):
    """Return the four little-endian bytes at a byte address."""
    if address is None:
        return 0x00000000
    return sum(ROM.get((address + i) & 0xFFFFFFFF, 0) << (8 * i) for i in range(4))


@cocotb.test()
async def test_first_store_reaches_data_port(dut):
    dut.rst.value = 1
    dut.instr_data.value = fetch(0)
    dut.data_read_data.value = 0x00000000
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    for _ in range(3):
        await FallingEdge(dut.clk)
    reset_state = (
        f"in reset: instr_addr={dut.instr_addr.value} "
        f"data_write={dut.data_write.value}"
    )
    dut.rst.value = 0  # released away from the rising edge

    writes = []
    trace = [reset_state]
    for cycle in range(1, 13):  # cycle N lies between edges EN and EN+1
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        pc = to_int(str(dut.instr_addr.value))
        word = fetch(pc)
        dut.instr_data.value = word

        await FallingEdge(dut.clk)
        write = str(dut.data_write.value)
        address = to_int(str(dut.data_addr.value))
        width = to_int(str(dut.data_width.value))
        data = to_int(str(dut.data_write_data.value))
        trace.append(
            f"cycle {cycle:2d}: pc={show(pc)} instr=0x{word:08X} "
            f"data_write={write} data_addr={show(address)} "
            f"data_width={width} data={show(data)}"
        )
        # Anything other than a clean '0' counts as a write attempt.
        if write != "0":
            writes.append((cycle, write, address, width, data))

    expected = [(3, "1", 0x100, 2, 0)]
    assert writes == expected, (
        "expected (cycle, data_write, addr, width, data) "
        f"{expected}, observed {writes}\n" + "\n".join(trace)
    )
