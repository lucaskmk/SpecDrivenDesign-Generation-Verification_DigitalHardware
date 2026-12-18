import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


def _as_word(value):
    if isinstance(value, int) and 0 <= value <= 0xFFFFFFFF:
        return value
    raise AssertionError(f"Expected a 32-bit instruction word, got {value!r}")


def _assemble_ebreak():
    assembled = assemble_rv32imfcb_zicond_zicsr("ebreak")

    if isinstance(assembled, int):
        return _as_word(assembled)

    if isinstance(assembled, bytes):
        if len(assembled) == 4:
            return int.from_bytes(assembled, byteorder="little")
        raise AssertionError(f"Unexpected assembler result for EBREAK: {assembled!r}")

    if isinstance(assembled, dict):
        if len(assembled) == 1 and 0 in assembled:
            return _as_word(assembled[0])

    if isinstance(assembled, (list, tuple)):
        if len(assembled) == 1 and isinstance(assembled[0], int):
            return _as_word(assembled[0])
        if len(assembled) == 4 and all(
            isinstance(value, int) and 0 <= value <= 0xFF
            for value in assembled
        ):
            return int.from_bytes(bytes(assembled), byteorder="little")

    raise AssertionError(f"Unexpected assembler result for EBREAK: {assembled!r}")


@cocotb.test()
async def test_reset_suppresses_csr_actions_for_ebreak(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr.value = _assemble_ebreak()
    dut.pc.value = 0x00000000
    dut.valid.value = 1
    dut.rs1_data.value = 0x00000000
    dut.csr_commit.value = 0
    dut.fp_flags_valid.value = 0
    dut.fp_flags.value = 0x0
    dut.fp_state_dirty.value = 0
    dut.external_exception_valid.value = 0
    dut.external_exception_cause.value = 0x00000000
    dut.external_exception_tval.value = 0x00000000
    dut.retire_valid.value = 0

    await Timer(1, unit="ns")

    assert int(dut.trap_valid.value) == 0, "Expected trap_valid=0 while reset is asserted"
    assert int(dut.csr_illegal.value) == 0, "Expected csr_illegal=0 while reset is asserted"
    assert int(dut.csr_result_write.value) == 0, "Expected csr_result_write=0 while reset is asserted"
    assert int(dut.mret.value) == 0, "Expected mret=0 while reset is asserted"
