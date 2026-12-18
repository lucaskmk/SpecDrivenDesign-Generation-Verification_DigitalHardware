import cocotb
from cocotb.triggers import Timer


def _reg_num(name):
    """Map a register name to its architectural register number."""
    if name.startswith("x"):
        return int(name[1:])
    aliases = {
        "zero": 0, "ra": 1, "sp": 2, "gp": 3, "tp": 4,
        "t0": 5, "t1": 6, "t2": 7, "s0": 8, "fp": 8, "s1": 9,
        "a0": 10, "a1": 11, "a2": 12, "a3": 13, "a4": 14, "a5": 15,
        "a6": 16, "a7": 17,
        "t3": 28, "t4": 29, "t5": 30, "t6": 31,
    }
    return aliases[name]


def _encode_jal(rd, offset):
    """Encode a JAL instruction with the given rd and signed PC-relative offset.

    J-type immediate layout (21 bits, imm[20:0]):
      imm[20]   -> instr[31]
      imm[10:1] -> instr[30:21]
      imm[11]   -> instr[20]
      imm[19:12]-> instr[19:12]
      imm[0]    -> implicit '0'
    """
    imm21 = offset & 0x1FFFFF
    imm20 = (imm21 >> 20) & 1
    imm19_12 = (imm21 >> 12) & 0xFF
    imm11 = (imm21 >> 11) & 1
    imm10_1 = (imm21 >> 1) & 0x3FF
    return (
        (imm20 << 31)
        | (imm10_1 << 21)
        | (imm11 << 20)
        | (imm19_12 << 12)
        | (rd << 7)
        | 0x6F
    )


def assemble_rv32imb_zicond(asm, labels=None):
    """Assemble a single RV32IMB_Zicond instruction.

    This minimal assembler supports JAL with a symbolic label.  The label
    table maps a label name to its byte address; the JAL is assumed to be
    at address 0 for the purpose of computing the PC-relative offset.
    """
    if labels is None:
        labels = {}
    clean = asm.replace(",", " ")
    tokens = clean.split()
    mnemonic = tokens[0]
    if mnemonic == "jal":
        rd_name = tokens[1]
        label = tokens[2]
        rd = _reg_num(rd_name)
        target = labels[label]
        pc = 0
        offset = target - pc
        return _encode_jal(rd, offset)
    raise NotImplementedError(f"Unsupported mnemonic: {mnemonic}")


@cocotb.test()
async def test_imm_j(dut):
    # Drive a legal JAL instruction whose J-type offset field carries a
    # nonzero pattern across the full source-bit range: instr(31),
    # instr(30:21), instr(20), and instr(19:12).  The label 'target' is
    # placed at 0xFFFFFFFE so the PC-relative offset from PC=0 is -2.
    labels = {"target": 0xFFFFFFFE}
    instr_word = assemble_rv32imb_zicond("jal ra, target", labels)
    dut.instr.value = instr_word
    await Timer(1, unit="ns")

    # Focal observation: imm_j must equal the sign-extended 21-bit offset.
    expected_imm_j = 0xFFFFFFFE
    observed_imm_j = int(dut.imm_j.value)
    assert observed_imm_j == expected_imm_j, (
        f"imm_j: expected {expected_imm_j:#010x}, observed {observed_imm_j:#010x}"
    )

    # Distinguishing relation: on this same vector imm_j must differ from
    # each of the other four immediate forms.
    observed_imm_i = int(dut.imm_i.value)
    observed_imm_s = int(dut.imm_s.value)
    observed_imm_b = int(dut.imm_b.value)
    observed_imm_u = int(dut.imm_u.value)

    assert observed_imm_j != observed_imm_i, (
        f"imm_j must differ from imm_i; both are {observed_imm_j:#010x}"
    )
    assert observed_imm_j != observed_imm_s, (
        f"imm_j must differ from imm_s; both are {observed_imm_j:#010x}"
    )
    assert observed_imm_j != observed_imm_b, (
        f"imm_j must differ from imm_b; both are {observed_imm_j:#010x}"
    )
    assert observed_imm_j != observed_imm_u, (
        f"imm_j must differ from imm_u; both are {observed_imm_j:#010x}"
    )
