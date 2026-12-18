import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_sub_equal_operands(dut):
    """Reproduce the architectural behavior of `sub` with equal operands
    (rs1=1, rs2=1 -> rd=0) as rejected by official rv32ui-p-sub."""

    # ------------------------------------------------------------------
    # Initialize all DUT inputs to known values.
    # ------------------------------------------------------------------
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000

    # ------------------------------------------------------------------
    # Assemble the smallest legal RV32I program that exercises the
    # failing behavior: sub with equal operands, then store the result.
    # ------------------------------------------------------------------
    program = assemble_rv32i("""
addi x1, x0, 1
addi x2, x0, 1
sub  x3, x1, x2
sw   x3, 0(x0)
halt: jal x0, halt
""")
    # ROM: address -> instruction word
    rom = {addr: instr for addr, instr in program.items()}

    # RAM: simple byte-addressable memory (256 bytes, all zeros)
    ram = bytearray(256)

    def ram_read_word(addr):
        """Return the 32-bit little-endian word at the aligned base address."""
        base = addr & 0xFFFFFFFC
        if base + 3 < len(ram):
            return int.from_bytes(ram[base:base + 4], "little")
        return 0x00000000

    def ram_write_word(addr, data, width):
        """Commit a store into the byte-addressable RAM model."""
        base = addr & 0xFFFFFFFC
        if width == 0:          # byte
            offset = addr & 0x3
            ram[base + offset] = data & 0xFF
        elif width == 1:        # halfword
            offset = addr & 0x2  # 0 or 2
            ram[base + offset] = data & 0xFF
            ram[base + offset + 1] = (data >> 8) & 0xFF
        elif width == 2:        # word
            for i in range(4):
                ram[base + i] = (data >> (8 * i)) & 0xFF

    async def run_cycle():
        """Drive inputs, apply one rising edge, update RAM, return sampled outputs."""
        # Drive instruction fetch from ROM based on current PC.
        instr_addr = int(dut.instr_addr.value)
        dut.instr_data.value = rom.get(instr_addr, 0x00000000)

        # Drive data read from RAM based on current data address.
        data_addr = int(dut.data_addr.value)
        dut.data_read_data.value = ram_read_word(data_addr)

        # Allow combinational outputs to settle.
        await Timer(1, unit="ns")

        # Sample the public data-bus outputs *before* the rising edge.
        # These values correspond to the instruction being executed now.
        sampled = {
            "data_write": int(dut.data_write.value),
            "data_width": int(dut.data_width.value),
            "data_addr": int(dut.data_addr.value),
            "data_write_data": int(dut.data_write_data.value),
        }

        # Apply the rising edge (the CPU commits state here).
        dut.clk.value = 1
        await Timer(1, unit="ns")

        # The external memory model commits the write at this edge.
        if sampled["data_write"] == 1:
            ram_write_word(
                sampled["data_addr"],
                sampled["data_write_data"],
                sampled["data_width"],
            )

        # Complete the clock period.
        dut.clk.value = 0
        await Timer(1, unit="ns")

        return sampled

    # ------------------------------------------------------------------
    # Assert reset (asynchronous, level-sensitive).
    # ------------------------------------------------------------------
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # ------------------------------------------------------------------
    # Execute the first three instructions (addi, addi, sub).
    # After these three rising edges the PC points to the `sw` instruction.
    # ------------------------------------------------------------------
    for _ in range(3):
        await run_cycle()

    # ------------------------------------------------------------------
    # Observe the store transaction for `sw x3, 0(x0)`.
    # The focal behavior: sub(1, 1) = 0, so the store must present
    # data_write_data = 0x00000000, data_width = word, data_addr = 0.
    # ------------------------------------------------------------------
    instr_addr = int(dut.instr_addr.value)
    assert instr_addr == 12, (
        f"Expected PC=0x0000000C at the store instruction, "
        f"observed 0x{instr_addr:08X}"
    )

    data_write = int(dut.data_write.value)
    data_width = int(dut.data_width.value)
    data_addr = int(dut.data_addr.value)
    data_write_data = int(dut.data_write_data.value)

    assert data_write == 1, (
        f"Expected data_write=1 for SW, observed {data_write}"
    )
    assert data_width == 2, (
        f"Expected data_width=2 (word) for SW, observed {data_width}"
    )
    assert data_addr == 0x00000000, (
        f"Expected data_addr=0x00000000, observed 0x{data_addr:08X}"
    )
    assert data_write_data == 0x00000000, (
        f"Expected data_write_data=0x00000000 (sub of equal operands), "
        f"observed 0x{data_write_data:08X}"
    )

    # ------------------------------------------------------------------
    # Commit the store and verify the RAM model received the correct word.
    # ------------------------------------------------------------------
    await run_cycle()

    assert ram[0] == 0x00 and ram[1] == 0x00 and ram[2] == 0x00 and ram[3] == 0x00, (
        f"Expected RAM[0:4] = 0x00000000 after SW commit, "
        f"observed {ram[0]:02X} {ram[1]:02X} {ram[2]:02X} {ram[3]:02X}"
    )
