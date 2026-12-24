import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer

# c.li x8, 8 (0x4421) in both halfwords. It expands to addi x8, x0, 8:
# no load, no RAW dependency, no redirect, no multicycle or serializing work.
# instr_data stays constant, so no ROM model or response timing can cause
# a failure: every fetch address returns the same valid 16-bit instruction.
C_LI_X8_8_TWICE = 0x44214421

# One instruction per cycle, pc + 2 each, for cycles 0 to 5.
EXPECTED = [0x00000000, 0x00000002, 0x00000004, 0x00000006, 0x00000008, 0x0000000A]


def sample(signal):
    """Return hexadecimal text, or the raw value if it has undefined bits."""
    value = signal.value
    return f"0x{int(value):08X}" if value.is_resolvable else str(value)


@cocotb.test()
async def test_compressed_stream_advances_without_stall(dut):
    # Drive every input before the clock starts.
    dut.rst.value = 1
    dut.instr_data.value = C_LI_X8_8_TWICE
    dut.data_read_data.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Hold reset across rising edges, then release it away from one.
    await RisingEdge(dut.clk)
    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Cycle 0 is before the first rising edge after reset release.
    observed = [sample(dut.instr_addr)]
    for _ in range(len(EXPECTED) - 1):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        observed.append(sample(dut.instr_addr))

    expected = [f"0x{address:08X}" for address in EXPECTED]
    assert observed == expected, (
        "instr_addr in cycles 0 to 5 for a constant stream of independent "
        f"c.li x8, 8: expected {expected}, observed {observed}. "
        "A repeated address means an illegal stall; a step of 4 means the "
        "compressed length was not detected."
    )
