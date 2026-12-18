import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


@cocotb.test()
async def test_async_reset_suppresses_presented_store(dut):
    mask32 = 0xFFFFFFFF
    source = """
        sw x0, 0(x0)
        jal x0, 0
    """
    program_words = [
        int(word) & mask32
        for word in assemble_rv32imfcb_zicond_zicsr(source)
    ]
    assert len(program_words) >= 2, (
        "expected the assembler to produce the store and loop instructions"
    )

    # Place instructions consecutively, accounting for compressed encodings.
    program_bytes = {}
    address = 0
    for word in program_words:
        instruction_size = 4 if (word & 0x3) == 0x3 else 2
        for offset in range(instruction_size):
            program_bytes[(address + offset) & mask32] = (
                word >> (8 * offset)
            ) & 0xFF
        address = (address + instruction_size) & mask32

    def instruction_at(pc):
        pc &= mask32
        value = 0
        for offset in range(4):
            byte_address = (pc + offset) & mask32
            value |= program_bytes.get(byte_address, 0x00) << (8 * offset)
        return value & mask32

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000

    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0, (
        f"expected instr_addr 0x00000000 during reset, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )
    assert int(dut.data_write.value) == 0, (
        f"expected data_write 0 during reset, observed {int(dut.data_write.value)}"
    )

    dut.clk.value = 1
    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0, (
        f"expected instr_addr 0x00000000 while reset is held, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )
    assert int(dut.data_write.value) == 0, (
        f"expected data_write 0 while reset is held, observed {int(dut.data_write.value)}"
    )

    dut.clk.value = 0
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0, (
        f"expected instr_addr to remain 0x00000000 before a clock edge, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )

    # The loop instruction keeps the single store in the program without
    # repeatedly fetching it.
    store_was_presented = False
    for _ in range(12):
        pc = int(dut.instr_addr.value) & mask32
        dut.instr_data.value = instruction_at(pc) & mask32
        await Timer(1, unit="ns")
        if int(dut.data_write.value) == 1:
            store_was_presented = True

        dut.clk.value = 1
        await Timer(1, unit="ns")
        if int(dut.data_write.value) == 1:
            store_was_presented = True

        dut.clk.value = 0
        await Timer(1, unit="ns")

    assert store_was_presented, (
        "expected the store to be presented with data_write 1 before reset"
    )

    dut.rst.value = 1
    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0, (
        f"expected instr_addr 0x00000000 immediately after reset assertion, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )
    assert int(dut.data_write.value) == 0, (
        f"expected data_write 0 immediately after reset assertion, "
        f"observed {int(dut.data_write.value)}"
    )
