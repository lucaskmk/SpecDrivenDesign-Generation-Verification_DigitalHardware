import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_imm_gen_instr_only_change_updates_imm(dut):
    """Changing only instr, with imm_sel held at I, updates the full immediate."""
    imm_sel_i = 0x0

    # Each program is a single legal I-type instruction located at PC 0.
    baseline_program = assemble_rv32i("addi x1, x0, 291")
    changed_program = assemble_rv32i("addi x1, x0, -1366")
    baseline_instr = baseline_program[0]
    changed_instr = changed_program[0]

    # Sign-extended I immediates: 291 and -1366.
    baseline_expected = 0x00000123
    changed_expected = 0xFFFFFAAA

    # Support: establish a settled I-format baseline.
    dut.imm_sel.value = imm_sel_i
    dut.instr.value = baseline_instr
    await Timer(1, unit="ns")

    actual = int(dut.imm.value)
    assert actual == baseline_expected, (
        f"baseline: imm_sel=0x{imm_sel_i:X} instr=0x{baseline_instr:08X}: "
        f"expected imm=0x{baseline_expected:08X}, got imm=0x{actual:08X}"
    )

    # Focal stimulus: replace only instr; imm_sel is not driven again.
    dut.instr.value = changed_instr
    await Timer(1, unit="ns")

    actual = int(dut.imm.value)
    assert actual == changed_expected, (
        f"instr-only change: imm_sel=0x{imm_sel_i:X} "
        f"instr=0x{changed_instr:08X} "
        f"(previous instr=0x{baseline_instr:08X}): "
        f"expected imm=0x{changed_expected:08X}, got imm=0x{actual:08X}"
    )
