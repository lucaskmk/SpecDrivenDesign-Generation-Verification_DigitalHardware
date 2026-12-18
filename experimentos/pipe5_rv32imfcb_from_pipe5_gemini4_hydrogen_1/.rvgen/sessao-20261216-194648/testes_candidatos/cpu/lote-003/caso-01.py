import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


def _build_rom_bytes(program):
    """Build a little-endian byte-addressed ROM from assembled instructions."""
    rom = {}
    for addr, word in sorted(program.items()):
        if (word & 0x3) != 0x3:
            rom[addr] = word & 0xFF
            rom[addr + 1] = (word >> 8) & 0xFF
        else:
            rom[addr] = word & 0xFF
            rom[addr + 1] = (word >> 8) & 0xFF
            rom[addr + 2] = (word >> 16) & 0xFF
            rom[addr + 3] = (word >> 24) & 0xFF
    return rom


def _fetch_rom_word(rom, addr):
    """Read 4 consecutive little-endian ROM bytes starting at byte address."""
    return (
        rom.get(addr, 0x00)
        | (rom.get(addr + 1, 0x00) << 8)
        | (rom.get(addr + 2, 0x00) << 16)
        | (rom.get(addr + 3, 0x00) << 24)
    )


@cocotb.test()
async def test_mixed_16_32_halfword_aligned_fetch(dut):
    """Verify sequential 16-bit -> halfword-aligned 32-bit -> 16-bit PC progression."""
    program = assemble_rv32imfcb_zicond_zicsr(
        """c.addi x1, 5
addi x2, x0, 9
c.li x3, 7
addi x0, x0, 0
addi x0, x0, 0
addi x0, x0, 0
addi x0, x0, 0"""
    )
    rom = _build_rom_bytes(program)

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = _fetch_rom_word(rom, 0x00000000)
    dut.data_read_data.value = 0x00000000

    await Timer(1, unit="ns")

    pc = int(dut.instr_addr.value)
    dw = int(dut.data_write.value)
    assert pc == 0x00000000, f"Expected instr_addr=0x00000000 during reset, got 0x{pc:08X}"
    assert dw == 0, f"Expected data_write=0 during reset, got {dw}"

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    pc = int(dut.instr_addr.value)
    dw = int(dut.data_write.value)
    assert pc == 0x00000000, f"Expected instr_addr=0x00000000 while rst=1, got 0x{pc:08X}"
    assert dw == 0, f"Expected data_write=0 while rst=1, got {dw}"

    dut.rst.value = 0
    await Timer(1, unit="ns")

    pc = int(dut.instr_addr.value)
    dw = int(dut.data_write.value)
    assert pc == 0x00000000, f"Expected initial instr_addr=0x00000000 after reset, got 0x{pc:08X}"
    assert dw == 0, f"Expected data_write=0 after reset release, got {dw}"

    expected_pcs = [
        0x00000002,
        0x00000006,
        0x00000008,
        0x0000000C,
        0x00000010,
        0x00000014,
    ]

    for step, expected_pc in enumerate(expected_pcs, start=1):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        pc = int(dut.instr_addr.value)
        dw = int(dut.data_write.value)
        assert pc == expected_pc, (
            f"Cycle {step}: expected instr_addr=0x{expected_pc:08X}, got 0x{pc:08X}"
        )
        assert dw == 0, f"Cycle {step}: expected data_write=0, got {dw}"

        dut.instr_data.value = _fetch_rom_word(rom, pc)
