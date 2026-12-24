import cocotb
from cocotb.triggers import Timer

MASK32 = 0xFFFFFFFF

# Normative base vector (Rule A)
BASE_PC = 0x00001000
BASE_IMM = 0x00000124
BASE_RS1 = 0x00020007
BASE_RS2 = 0x00300000
FUNCT3_BEQ = 0x0


def model(pc, imm, rs1_data, rs2_data, funct3, is_branch, is_jal, is_jalr, is_compressed):
    """Reference model of branch_unit with 32-bit modular arithmetic."""

    def to_signed(value):
        return value - (1 << 32) if value & 0x80000000 else value

    if funct3 == 0x0:
        cond = rs1_data == rs2_data
    elif funct3 == 0x1:
        cond = rs1_data != rs2_data
    elif funct3 == 0x4:
        cond = to_signed(rs1_data) < to_signed(rs2_data)
    elif funct3 == 0x5:
        cond = to_signed(rs1_data) >= to_signed(rs2_data)
    elif funct3 == 0x6:
        cond = rs1_data < rs2_data
    elif funct3 == 0x7:
        cond = rs1_data >= rs2_data
    else:
        cond = False

    taken = 1 if (is_jal or is_jalr or (is_branch and cond)) else 0
    if is_jalr:
        target = ((rs1_data + imm) & MASK32) & 0xFFFFFFFE
    else:
        target = (pc + imm) & MASK32
    link = (pc + (2 if is_compressed else 4)) & MASK32
    return taken, target, link


def read_resolved(signal, name, step):
    """Return the integer value of a port, failing if any bit is not 0/1."""
    text = str(signal.value)
    assert all(ch in "01" for ch in text), (
        f"[{step}] {name} is not fully resolved: expected only 0/1 bits, observed '{text}'"
    )
    return int(signal.value)


async def apply_and_sample(dut, vec, step):
    """Drive every input port, wait for combinational settle, sample all outputs."""
    dut.pc.value = vec["pc"]
    dut.imm.value = vec["imm"]
    dut.rs1_data.value = vec["rs1_data"]
    dut.rs2_data.value = vec["rs2_data"]
    dut.funct3.value = vec["funct3"]
    dut.is_branch.value = vec["is_branch"]
    dut.is_jal.value = vec["is_jal"]
    dut.is_jalr.value = vec["is_jalr"]
    dut.is_compressed.value = vec["is_compressed"]

    await Timer(1, unit="ns")

    taken = read_resolved(dut.taken, "taken", step)
    target = read_resolved(dut.target, "target", step)
    link = read_resolved(dut.link, "link", step)
    return taken, target, link


@cocotb.test()
async def test_jal_only_forces_taken_with_false_beq_condition(dut):
    """is_jal as the only class flag forces taken = '1' although BEQ condition is false."""
    idle_vec = {
        "pc": BASE_PC,
        "imm": BASE_IMM,
        "rs1_data": BASE_RS1,
        "rs2_data": BASE_RS2,
        "funct3": FUNCT3_BEQ,
        "is_branch": 0,
        "is_jal": 0,
        "is_jalr": 0,
        "is_compressed": 0,
    }
    jal_vec = dict(idle_vec)
    jal_vec["is_jal"] = 1

    # Stimulus sanity: the BEQ condition is false and only is_jal differs.
    assert idle_vec["rs1_data"] != idle_vec["rs2_data"], (
        "stimulus error: base operands must be unequal so the BEQ condition is false"
    )
    changed = [key for key in idle_vec if idle_vec[key] != jal_vec[key]]
    assert changed == ["is_jal"], (
        f"stimulus error: expected only is_jal to change, observed changes in {changed}"
    )

    exp_idle = model(**idle_vec)
    exp_jal = model(**jal_vec)

    # Reference-model expectations for the base vector.
    exp_target = (BASE_PC + BASE_IMM) & MASK32  # 0x00001124
    exp_link = (BASE_PC + 4) & MASK32  # 0x00001004
    assert exp_idle == (0, exp_target, exp_link), (
        f"model error on idle vector: expected (0x0, 0x{exp_target:08X}, 0x{exp_link:08X}), "
        f"observed (0x{exp_idle[0]:X}, 0x{exp_idle[1]:08X}, 0x{exp_idle[2]:08X})"
    )
    assert exp_jal == (1, exp_target, exp_link), (
        f"model error on JAL-only vector: expected (0x1, 0x{exp_target:08X}, 0x{exp_link:08X}), "
        f"observed (0x{exp_jal[0]:X}, 0x{exp_jal[1]:08X}, 0x{exp_jal[2]:08X})"
    )

    # ---- Support reference: idle base vector (no class flag asserted) ----
    idle_taken, idle_target, idle_link = await apply_and_sample(dut, idle_vec, "idle")
    assert idle_taken == exp_idle[0], (
        f"[idle] taken mismatch: expected {exp_idle[0]}, observed {idle_taken}"
    )
    assert idle_target == exp_idle[1], (
        f"[idle] target mismatch: expected 0x{exp_idle[1]:08X}, observed 0x{idle_target:08X}"
    )
    assert idle_link == exp_idle[2], (
        f"[idle] link mismatch: expected 0x{exp_idle[2]:08X}, observed 0x{idle_link:08X}"
    )

    # ---- Focal stimulus: assert only is_jal, everything else unchanged ----
    jal_taken, jal_target, jal_link = await apply_and_sample(dut, jal_vec, "jal-only")

    assert jal_taken == 1, (
        f"[jal-only] taken mismatch with false BEQ condition: expected 1, observed {jal_taken}"
    )
    assert jal_taken == exp_jal[0], (
        f"[jal-only] taken differs from reference model: expected {exp_jal[0]}, "
        f"observed {jal_taken}"
    )
    assert (idle_taken, jal_taken) == (0, 1), (
        f"taken must go 0 -> 1 when only is_jal is asserted: expected (0, 1), "
        f"observed ({idle_taken}, {jal_taken})"
    )

    assert jal_target == exp_jal[1], (
        f"[jal-only] target mismatch (pc + imm path): expected 0x{exp_jal[1]:08X}, "
        f"observed 0x{jal_target:08X}"
    )
    assert jal_target == idle_target, (
        f"[jal-only] target must be unchanged from idle reference: "
        f"expected 0x{idle_target:08X}, observed 0x{jal_target:08X}"
    )

    assert jal_link == exp_jal[2], (
        f"[jal-only] link mismatch (pc + 4): expected 0x{exp_jal[2]:08X}, "
        f"observed 0x{jal_link:08X}"
    )
    assert jal_link == idle_link, (
        f"[jal-only] link must be unchanged from idle reference: "
        f"expected 0x{idle_link:08X}, observed 0x{jal_link:08X}"
    )
