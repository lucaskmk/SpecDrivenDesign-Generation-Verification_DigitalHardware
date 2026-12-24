import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


ALU_XOR = 0x05


def assemble_one(source):
    """Assemble one 32-bit instruction and return it as an integer word."""
    program = assemble_rv32imfcb_zicond_zicsr(source)

    if isinstance(program, (bytes, bytearray)):
        assert len(program) == 4, (
            f"'{source}': expected 4 assembled bytes, observed {len(program)}"
        )
        word = int.from_bytes(program, "little")
    else:
        if isinstance(program, dict):
            program = [program[address] for address in sorted(program)]
        words = list(program)
        assert len(words) == 1, (
            f"'{source}': expected 1 assembled word, observed {len(words)}"
        )
        word = int(words[0])

    assert word & 0x3 == 0x3, (
        f"'{source}': expected a 32-bit encoding, observed 0x{word:08X}"
    )
    return word


@cocotb.test()
async def xor_form_selects_alu_operand_b_source(dut):
    """XORI must select imm as ALU operand B, while XOR must select rs2."""
    # Same rd and rs1 in both forms; only the instruction form changes.
    cases = (
        ("xori x5, x6, 0x55", 1),
        ("xor x5, x6, x9", 0),
    )

    for source, expected_op_b_imm in cases:
        word = assemble_one(source)

        dut.instr.value = word
        dut.illegal_c.value = 0
        dut.frm.value = 0x0
        dut.fs.value = 0x1

        await Timer(1, unit="ns")

        context = f"'{source}' instr=0x{word:08X} illegal_c=0 frm=0x0 fs=0x1"

        # Support: both forms are legal and select the same ALU operation.
        illegal = dut.illegal.value
        assert illegal == 0, (
            f"{context}: expected illegal=0, observed illegal={illegal}"
        )
        alu_op = dut.alu_op.value
        assert alu_op == ALU_XOR, (
            f"{context}: expected alu_op=0x{ALU_XOR:02X}, observed alu_op={alu_op}"
        )

        # Focal: the instruction form determines the operand B source.
        op_b_imm = dut.op_b_imm.value
        assert op_b_imm == expected_op_b_imm, (
            f"{context}: expected op_b_imm={expected_op_b_imm}, "
            f"observed op_b_imm={op_b_imm}"
        )
