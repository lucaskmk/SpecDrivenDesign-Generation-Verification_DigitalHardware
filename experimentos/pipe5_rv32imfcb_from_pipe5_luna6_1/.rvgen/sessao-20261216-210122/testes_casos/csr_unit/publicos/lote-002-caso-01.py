import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


def assembled_word(source):
    encoded = assemble_rv32imfcb_zicond_zicsr(source)

    if isinstance(encoded, int):
        return encoded
    if isinstance(encoded, str):
        try:
            return int(encoded, 0)
        except ValueError:
            return int(encoded, 2)
    if isinstance(encoded, (bytes, bytearray)):
        return int.from_bytes(encoded, byteorder="little")

    values = list(encoded)
    if len(values) == 4 and all(isinstance(value, int) and 0 <= value <= 0xFF for value in values):
        return int.from_bytes(bytes(values), byteorder="little")
    if len(values) == 1:
        return assembled_word_from_value(values[0])
    raise ValueError(f"Unexpected assembler output: {encoded!r}")


def assembled_word_from_value(value):
    if isinstance(value, int):
        return value
    if isinstance(value, str):
        try:
            return int(value, 0)
        except ValueError:
            return int(value, 2)
    raise ValueError(f"Unexpected assembler value: {value!r}")


@cocotb.test()
async def test_external_exception_requires_valid_instruction(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr.value = assembled_word("addi x0, x0, 0")
    dut.pc.value = 0x00000120
    dut.valid.value = 0
    dut.rs1_data.value = 0x00000000
    dut.csr_commit.value = 0
    dut.fp_flags_valid.value = 0
    dut.fp_flags.value = 0x0
    dut.fp_state_dirty.value = 0
    dut.external_exception_valid.value = 0
    dut.external_exception_cause.value = 0x0000000B
    dut.external_exception_tval.value = 0x12345678
    dut.retire_valid.value = 0

    await Timer(1, unit="ns")
    dut.rst.value = 0
    dut.external_exception_valid.value = 1

    await Timer(1, unit="ns")
    assert int(dut.trap_valid.value) == 0, (
        "Expected trap_valid=0 when valid=0 despite an asserted external exception"
    )
