import cocotb
from cocotb.triggers import Timer

MASK32 = 0xFFFFFFFF

# Idle normative base vector (Rule A), no control-class flag asserted
BASE_PC = 0x00001000
BASE_IMM = 0x00000124
BASE_RS1 = 0x00020007
BASE_RS2 = 0x00300000
FUNCT3_BEQ = 0x0


def _is_resolved(value):
    """True when every bit of the sampled value is a plain 0 or 1."""
    text = str(value)
    return len(text) > 0 and all(ch in "01" for ch in text)


def _branch_condition(funct3, rs1, rs2):
    """Reference branch condition (unsigned 32-bit inputs)."""
    def to_signed(v):
        return v - (1 << 32) if v & 0x80000000 else v

    if funct3 == 0x0:
        return rs1 == rs2
    if funct3 == 0x1:
        return rs1 != rs2
    if funct3 == 0x4:
        return to_signed(rs1) < to_signed(rs2)
    if funct3 == 0x5:
        return to_signed(rs1) >= to_signed(rs2)
    if funct3 == 0x6:
        return rs1 < rs2
    if funct3 == 0x7:
        return rs1 >= rs2
    return False


def _reference_model(pc, imm, rs1, rs2, funct3, is_branch, is_jal, is_jalr,
                     is_compressed):
    """Reference model of branch_unit with 32-bit modular arithmetic."""
    cond = _branch_condition(funct3, rs1, rs2)
    taken = 1 if (is_jal or is_jalr or (is_branch and cond)) else 0
    if is_jalr:
        target = ((rs1 + imm) & MASK32) & 0xFFFFFFFE
    else:
        target = (pc + imm) & MASK32
    link = (pc + (2 if is_compressed else 4)) & MASK32
    return taken, target, link


@cocotb.test()
async def test_idle_no_class_flag_taken_is_zero(dut):
    """T8 idle class: with no control-class flag asserted, taken is a resolved 0."""
    is_branch = 0
    is_jal = 0
    is_jalr = 0
    is_compressed = 0

    # Drive every input with the idle base vector (purely combinational)
    dut.pc.value = BASE_PC
    dut.imm.value = BASE_IMM
    dut.rs1_data.value = BASE_RS1
    dut.rs2_data.value = BASE_RS2
    dut.funct3.value = FUNCT3_BEQ
    dut.is_branch.value = is_branch
    dut.is_jal.value = is_jal
    dut.is_jalr.value = is_jalr
    dut.is_compressed.value = is_compressed

    # Combinational settle time, no clock and no reset involved
    await Timer(1, unit="ns")

    exp_taken, exp_target, exp_link = _reference_model(
        BASE_PC, BASE_IMM, BASE_RS1, BASE_RS2, FUNCT3_BEQ,
        is_branch, is_jal, is_jalr, is_compressed,
    )

    # Sanity of the reference model on the base vector
    assert exp_taken == 0, (
        f"reference model error: expected taken 0, computed {exp_taken}"
    )
    assert exp_target == 0x00001124, (
        f"reference model error: expected target 0x00001124, "
        f"computed 0x{exp_target:08X}"
    )
    assert exp_link == 0x00001004, (
        f"reference model error: expected link 0x00001004, "
        f"computed 0x{exp_link:08X}"
    )

    # Focal observation: taken is resolved and deasserted
    taken_value = dut.taken.value
    assert _is_resolved(taken_value), (
        f"taken is not resolved with no class flag asserted: "
        f"expected 0, observed {str(taken_value)}"
    )
    obs_taken = int(taken_value)
    assert obs_taken == exp_taken, (
        f"taken mismatch with is_branch = is_jal = is_jalr = 0: "
        f"expected {exp_taken}, observed {obs_taken}"
    )

    # Support: target is resolved and equals pc + imm
    target_value = dut.target.value
    assert _is_resolved(target_value), (
        f"target is not fully resolved: expected 0x{exp_target:08X}, "
        f"observed {str(target_value)}"
    )
    obs_target = int(target_value)
    assert obs_target == exp_target, (
        f"target mismatch: expected 0x{exp_target:08X}, "
        f"observed 0x{obs_target:08X}"
    )

    # Support: link is resolved and equals pc + 4
    link_value = dut.link.value
    assert _is_resolved(link_value), (
        f"link is not fully resolved: expected 0x{exp_link:08X}, "
        f"observed {str(link_value)}"
    )
    obs_link = int(link_value)
    assert obs_link == exp_link, (
        f"link mismatch: expected 0x{exp_link:08X}, observed 0x{obs_link:08X}"
    )
