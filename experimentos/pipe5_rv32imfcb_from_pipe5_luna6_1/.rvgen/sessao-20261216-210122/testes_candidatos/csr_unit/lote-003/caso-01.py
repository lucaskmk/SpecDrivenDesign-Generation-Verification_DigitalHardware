import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


def _first_instruction(result):
    """Return the first assembled instruction as a 32-bit word."""
    if isinstance(result, int):
        return result & 0xFFFFFFFF
    if isinstance(result, (bytes, bytearray)):
        return int.from_bytes(result[:4], byteorder="little")

    first = result[0]
    if isinstance(first, int):
        return first & 0xFFFFFFFF
    if isinstance(first, str):
        return int(first, 0) & 0xFFFFFFFF
    raise TypeError("Unsupported assembler result format")


@cocotb.test()
async def test_csr_write_is_suppressed_without_commit(dut):
    instr = _first_instruction(
        assemble_rv32imfcb_zicond_zicsr("csrrwi x0, frm, 5")
    )

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr.value = 0x00000000
    dut.pc.value = 0x00000000
    dut.valid.value = 0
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
    assert int(dut.frm.value) == 0x0, "Expected reset frm=0x0"

    dut.rst.value = 0
    dut.instr.value = instr
    dut.valid.value = 1
    dut.csr_commit.value = 0
    await Timer(1, unit="ns")

    dut.clk.value = 1
    await Timer(1, unit="ns")

    assert int(dut.frm.value) == 0x0, "Expected frm to remain 0x0 without CSR commit"
