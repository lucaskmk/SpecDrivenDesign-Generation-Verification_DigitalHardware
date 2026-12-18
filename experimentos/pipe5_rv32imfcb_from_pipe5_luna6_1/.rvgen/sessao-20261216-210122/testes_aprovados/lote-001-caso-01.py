import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


def _machine_words(assembled):
    """Convert assembler output into 32-bit instruction words."""
    if isinstance(assembled, tuple):
        assembled = assembled[0]

    if isinstance(assembled, bytes):
        assert len(assembled) % 4 == 0, "assembler output must contain complete words"
        return [
            int.from_bytes(assembled[i : i + 4], byteorder="little")
            for i in range(0, len(assembled), 4)
        ]

    if isinstance(assembled, str):
        tokens = assembled.replace(",", " ").split()
        return [int(token, 0) for token in tokens]

    if hasattr(assembled, "words"):
        assembled = assembled.words

    return [int(word, 0) if isinstance(word, str) else int(word) for word in assembled]


@cocotb.test()
async def test_integer_nop_stream_suppresses_data_writes(dut):
    source = "\n".join(["addi x0, x0, 0"] * 64)
    words = _machine_words(assemble_rv32imfcb_zicond_zicsr(source))
    assert words, "assembler must produce the integer NOP stream"

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0
    dut.data_read_data.value = 0
    await Timer(1, unit="ns")

    assert int(dut.instr_addr.value) == 0, (
        f"expected reset instr_addr 0x00000000, observed "
        f"0x{int(dut.instr_addr.value):08X}"
    )
    assert int(dut.data_write.value) == 0, "data_write must be low during reset"

    await Timer(1, unit="ns")
    dut.rst.value = 0

    for _ in range(24):
        dut.clk.value = 0
        address = int(dut.instr_addr.value)
        word_index = (address // 4) % len(words)
        dut.instr_data.value = words[word_index]
        dut.data_read_data.value = 0
        await Timer(1, unit="ns")

        assert int(dut.data_write.value) == 0, (
            f"integer NOP stream must not assert data_write; "
            f"instr_addr=0x{address:08X}, data_write={int(dut.data_write.value)}"
        )

        dut.clk.value = 1
        await Timer(1, unit="ns")

        assert int(dut.data_write.value) == 0, (
            f"integer NOP stream must not assert data_write after a clock edge; "
            f"instr_addr=0x{int(dut.instr_addr.value):08X}, "
            f"data_write={int(dut.data_write.value)}"
        )
