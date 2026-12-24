import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, Timer

NOP = 0x00000013

PROGRAM = [
    0x10002023,  # 0x00: sw   x0, 0x100(x0)
    0x5A500293,  # 0x04: addi x5, x0, 0x5A5
    NOP,         # 0x08
    NOP,         # 0x0C
    NOP,         # 0x10
    NOP,         # 0x14
    0x10502223,  # 0x18: sw   x5, 0x104(x0)
    0x0000006F,  # 0x1C: jal  x0, 0
]

ROM = b"".join(word.to_bytes(4, "little") for word in PROGRAM)


def fetch(address):
    """Return the four bytes at a byte address (unprogrammed bytes are zero)."""
    return int.from_bytes(ROM[address:address + 4].ljust(4, b"\x00"), "little")


def read(signal):
    """Return an int, or the raw bit string if the value has metavalues."""
    value = signal.value
    return int(value) if value.is_resolvable else str(value)


def show(value):
    return f"0x{value:08X}" if isinstance(value, int) else f"'{value}'"


@cocotb.test()
async def test_store_without_and_with_alu_result(dut):
    dut.rst.value = 1
    dut.clk.value = 0
    dut.instr_data.value = fetch(0)
    dut.data_read_data.value = 0
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    await FallingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.rst.value = 0

    writes = []
    trace = []

    # Each iteration covers one cycle and ends before its rising edge is used.
    for cycle in range(40):
        await Timer(1, unit="ns")
        address = read(dut.instr_addr)
        word = fetch(address) if isinstance(address, int) else NOP
        dut.instr_data.value = word
        await Timer(1, unit="ns")

        write = str(dut.data_write.value)
        if write != "0":
            writes.append((
                show(read(dut.data_addr)),
                str(dut.data_width.value),
                show(read(dut.data_write_data)),
                write,
            ))
        if cycle < 16:
            trace.append(f"c{cycle}: pc={show(address)} instr={show(word)} we={write}")

        await FallingEdge(dut.clk)

    expected = [
        ("0x00000100", "10", "0x00000000", "1"),
        ("0x00000104", "10", "0x000005A5", "1"),
    ]
    assert writes == expected, (
        f"store log mismatch\nexpected: {expected}\nobserved: {writes}\n"
        "fetch trace:\n" + "\n".join(trace)
    )
