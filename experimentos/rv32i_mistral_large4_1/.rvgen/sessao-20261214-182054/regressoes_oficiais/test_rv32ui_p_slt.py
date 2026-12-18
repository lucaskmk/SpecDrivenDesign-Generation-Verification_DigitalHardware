import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32i


def _apply_store(ram, addr, width, data):
    addr &= 0xFFFFFFFF
    base = addr & 0xFFFFFFFC
    old = ram.get(base, 0x00000000) & 0xFFFFFFFF
    data &= 0xFFFFFFFF

    if width == 0x0:  # byte
        shift = (addr & 0x3) * 8
        mask = 0xFF << shift
        old = (old & ~mask) | ((data & 0xFF) << shift)
    elif width == 0x1:  # halfword
        shift = (addr & 0x2) * 8
        mask = 0xFFFF << shift
        old = (old & ~mask) | ((data & 0xFFFF) << shift)
    else:  # word
        old = data

    ram[base] = old & 0xFFFFFFFF


async def _rom_driver(dut, rom):
    while True:
        addr = int(dut.instr_addr.value) & 0xFFFFFFFF
        dut.instr_data.value = rom.get(addr & 0xFFFFFFFC, 0x00000000)
        await Timer(1, unit="ns")


async def _ram_read_driver(dut, ram):
    while True:
        addr = int(dut.data_addr.value) & 0xFFFFFFFF
        base = addr & 0xFFFFFFFC
        dut.data_read_data.value = ram.get(base, 0x00000000)
        await Timer(1, unit="ns")


@cocotb.test()
async def slt_signed_comparison_is_observed_through_store(dut):
    # Smallest distinguishing SLT case: signed -1 < 1 must produce 1.
    # An unsigned comparison would incorrectly produce 0.
    program = assemble_rv32i(
        "addi x1, x0, -1\n"
        "addi x2, x0, 1\n"
        "slt x3, x1, x2\n"
        "sw x3, 256(x0)\n"
        "halt: jal x0, halt"
    )
    rom = {int(pc) & 0xFFFFFFFC: int(word) & 0xFFFFFFFF for pc, word in program.items()}
    ram = {}

    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    cocotb.start_soon(_rom_driver(dut, rom))
    cocotb.start_soon(_ram_read_driver(dut, ram))

    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0x00000000, (
        f"reset: expected instr_addr=0x00000000, observed 0x{int(dut.instr_addr.value):08X}"
    )
    assert int(dut.data_write.value) == 0, (
        f"reset: expected data_write=0, observed {int(dut.data_write.value)}"
    )

    # Release reset just after a rising edge so the next rising edge is a full
    # clock period away; this lets us sample PC 0 before the first real edge.
    await RisingEdge(dut.clk)
    dut.rst.value = 0
    await Timer(1, unit="ns")

    expected_pcs = [0x00000000, 0x00000004, 0x00000008, 0x0000000C, 0x00000010, 0x00000010]
    store_count = 0

    for cycle, expected_pc in enumerate(expected_pcs):
        pc = int(dut.instr_addr.value) & 0xFFFFFFFF
        assert pc == expected_pc, (
            f"cycle {cycle}: expected instr_addr=0x{expected_pc:08X}, observed 0x{pc:08X}"
        )

        data_write = int(dut.data_write.value)
        pending = None

        if pc == 0x0000000C:
            assert data_write == 1, (
                f"store cycle: expected data_write=1, observed {data_write}"
            )
            assert int(dut.data_addr.value) == 0x00000100, (
                f"store cycle: expected data_addr=0x00000100, observed 0x{int(dut.data_addr.value):08X}"
            )
            assert int(dut.data_width.value) == 0x2, (
                f"store cycle: expected data_width=0x2 (word), observed 0x{int(dut.data_width.value):X}"
            )
            assert int(dut.data_write_data.value) == 0x00000001, (
                f"store cycle: expected data_write_data=0x00000001 (SLT signed -1 < 1), "
                f"observed 0x{int(dut.data_write_data.value):08X}"
            )
            store_count += 1
            pending = (
                int(dut.data_addr.value) & 0xFFFFFFFF,
                int(dut.data_width.value),
                int(dut.data_write_data.value) & 0xFFFFFFFF,
            )
        else:
            assert data_write == 0, (
                f"non-store cycle at pc=0x{pc:08X}: expected data_write=0, observed {data_write}"
            )

        await RisingEdge(dut.clk)
        if pending is not None:
            _apply_store(ram, *pending)
        await Timer(1, unit="ns")

    assert store_count == 1, (
        f"expected exactly one store witness, observed {store_count}"
    )
    assert int(dut.instr_addr.value) == 0x00000010, (
        f"halt loop: expected final instr_addr=0x00000010, observed 0x{int(dut.instr_addr.value):08X}"
    )
