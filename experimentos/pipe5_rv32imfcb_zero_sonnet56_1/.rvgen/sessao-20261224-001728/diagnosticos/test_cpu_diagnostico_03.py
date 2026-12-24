import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, Timer

# addi x5, x0, 0x5A ; sw x5, 0x200(x0) ; jal x0, 0
# No load, branch or multicycle unit: only fetch, ALU forwarding and the store path.
PROGRAM = (0x05A00293, 0x20502023, 0x0000006F)
ROM = b"".join(word.to_bytes(4, "little") for word in PROGRAM)


def sample(signal):
    """Return an int, or the raw string if the value holds metavalues."""
    value = signal.value
    return int(value) if value.is_resolvable else str(value)


def show(value):
    return f"0x{value:08X}" if isinstance(value, int) else value


@cocotb.test()
async def test_single_store_reaches_data_port(dut):
    dut.rst.value = 1
    dut.instr_data.value = 0x00000013
    dut.data_read_data.value = 0x00000000
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    for _ in range(2):
        await FallingEdge(dut.clk)
    dut.rst.value = 0  # released away from the rising edge

    writes = []
    trace = []
    for cycle in range(20):
        # instr_addr is registered, so it is stable by the falling edge.
        await Timer(1, unit="ns")
        pc = sample(dut.instr_addr)
        chunk = ROM[pc:pc + 4] if isinstance(pc, int) else b""
        word = int.from_bytes(chunk.ljust(4, b"\x00"), "little")
        dut.instr_data.value = word
        await Timer(1, unit="ns")

        write = sample(dut.data_write)
        trace.append(f"cycle {cycle:2d}: pc={show(pc)} instr={show(word)} we={write}")
        if write != 0:
            access = (
                sample(dut.data_addr),
                sample(dut.data_width),
                sample(dut.data_write_data),
            )
            writes.append((write,) + access)
            trace[-1] += " addr={} width={} data={}".format(*map(show, access))

        await FallingEdge(dut.clk)

    expected = [(1, 0x00000200, 0x2, 0x0000005A)]
    assert writes == expected, (
        "expected one word store (we, addr, width, data) = "
        f"(1, 0x00000200, 2, 0x0000005A), observed {writes}\n" + "\n".join(trace)
    )
