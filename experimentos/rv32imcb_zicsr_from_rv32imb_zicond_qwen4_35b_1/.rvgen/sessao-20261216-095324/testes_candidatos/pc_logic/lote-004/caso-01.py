"""Standalone Cocotb test for the combinational entity ``pc_logic``.

Focal causal behavior (Class G -- synchronous trap override):
    when ``trap`` is asserted, ``next_pc`` must equal ``trap_vec(31:2)`` with
    bits ``[1:0]`` forced to ``"00"``, independently of ``pc_src``, ``mret``,
    ``is_compr``, ``imm_i``, ``imm_b``, ``imm_j``, ``rs1_data`` and ``mepc``;
    the always-on ``pc_seq`` output must keep producing the sequential
    successor (``pc + 4`` when ``is_compr = '0'``, ``pc + 2`` when
    ``is_compr = '1'``) and must not be corrupted by the trap assertion.

``pc_logic`` declares no ``clk`` and no ``rst`` port and holds no state, so
the test only drives every declared input to a known value and waits for
combinational settling.  The component exposes no instruction input, so no
instruction encoding is produced or consumed by this test.
"""

import cocotb
from cocotb.triggers import Timer

# --- known stimulus: every port of the entity is driven in hexadecimal -----
PC = 0x00001000
IMM_I = 0x00000030
IMM_B = 0x00000020
IMM_J = 0x00000010
RS1_DATA = 0x00002000
MEPC = 0x00004000
TRAP_VEC = 0x00003007  # low two bits are 0x3 -> the mask is observable

MASK32 = 0xFFFFFFFF


async def settle():
    """Let the purely combinational outputs reflect the driven inputs."""
    await Timer(1, unit="ns")


def trap_target(vec):
    """trap_vec(31:2) & "00": bits [1:0] forced to zero, bits [31:2] copied."""
    return vec & 0xFFFFFFFC


def non_trap_targets():
    """Targets the hostile operands would produce if trap were '0'."""
    return (
        ("sequential pc_seq (32-bit)", (PC + 4) & MASK32),
        ("sequential pc_seq (16-bit)", (PC + 2) & MASK32),
        ("JAL", (PC + IMM_J) & MASK32),
        ("taken branch", (PC + IMM_B) & MASK32),
        ("JALR", (RS1_DATA + IMM_I) & 0xFFFFFFFE),
        ("MRET (mepc)", MEPC),
    )


@cocotb.test()
async def test_trap_override_forces_masked_trap_vector(dut):
    """trap='1' routes next_pc to the masked trap vector; pc_seq stays on."""

    # ---- deterministic initialization of every declared input port --------
    # All operands are hostile: each one would yield a distinct alternative
    # target if trap were inactive, so the observed next_pc can only be the
    # trap target.
    dut.pc.value = PC
    dut.imm_i.value = IMM_I
    dut.imm_b.value = IMM_B
    dut.imm_j.value = IMM_J
    dut.rs1_data.value = RS1_DATA
    dut.pc_src.value = 0x3          # "11" = JALR route (hostile selector)
    dut.is_compr.value = 0          # 32-bit instruction -> pc_seq = pc + 4
    dut.trap.value = 1              # focal factor: synchronous trap asserted
    dut.trap_vec.value = TRAP_VEC
    dut.mepc.value = MEPC
    dut.mret.value = 1              # MRET asserted together with the trap

    await settle()

    expected_next = trap_target(TRAP_VEC)   # 0x00003004
    observed_next = int(dut.next_pc.value)
    observed_seq = int(dut.pc_seq.value)

    assert observed_next == expected_next, (
        "trap=0x1 with trap_vec=0x%08X: expected next_pc=0x%08X (bits [1:0] "
        "forced to 0x0), observed next_pc=0x%08X"
        % (TRAP_VEC, expected_next, observed_next)
    )

    # The observed target must match none of the non-trap alternatives.
    for name, alt in non_trap_targets():
        assert observed_next != alt, (
            "trap=0x1: observed next_pc=0x%08X equals the non-trap %s target "
            "0x%08X, so the trap override did not take effect"
            % (observed_next, name, alt)
        )

    # pc_seq is always-on: the trap must not corrupt the sequential successor.
    assert observed_seq == (PC + 4) & MASK32, (
        "trap=0x1, is_compr=0x0: expected pc_seq=0x%08X (pc + 4), observed "
        "pc_seq=0x%08X" % ((PC + 4) & MASK32, observed_seq)
    )

    # ---- 16-bit instruction width: pc_seq follows is_compr only -----------
    dut.is_compr.value = 1
    await settle()

    observed_next = int(dut.next_pc.value)
    observed_seq = int(dut.pc_seq.value)
    assert observed_next == expected_next, (
        "trap=0x1, is_compr=0x1: expected next_pc=0x%08X, observed "
        "next_pc=0x%08X" % (expected_next, observed_next)
    )
    assert observed_seq == (PC + 2) & MASK32, (
        "trap=0x1, is_compr=0x1: expected pc_seq=0x%08X (pc + 2), observed "
        "pc_seq=0x%08X" % ((PC + 2) & MASK32, observed_seq)
    )

    # ---- trap wins over every pc_src code and over mret -------------------
    for code in (0x0, 0x1, 0x2, 0x3):
        for mret_level in (0, 1):
            dut.pc_src.value = code
            dut.mret.value = mret_level
            await settle()

            observed_next = int(dut.next_pc.value)
            observed_seq = int(dut.pc_seq.value)
            assert observed_next == expected_next, (
                "trap=0x1, pc_src=0x%X, mret=0x%X: expected next_pc=0x%08X, "
                "observed next_pc=0x%08X"
                % (code, mret_level, expected_next, observed_next)
            )
            assert observed_seq == (PC + 2) & MASK32, (
                "trap=0x1, pc_src=0x%X, mret=0x%X: expected pc_seq=0x%08X, "
                "observed pc_seq=0x%08X"
                % (code, mret_level, (PC + 2) & MASK32, observed_seq)
            )

    # ---- bits [1:0] of the trap vector are forced to 0x0 ------------------
    # Every vector below has non-zero low bits, so the mandatory masking is
    # observable; bits [31:2] must be copied unchanged.
    for vec in (0x00003007, 0xFFFFFFFF, 0x00000003, 0x00001006):
        dut.trap_vec.value = vec
        await settle()

        observed_next = int(dut.next_pc.value)
        observed_seq = int(dut.pc_seq.value)
        expected = trap_target(vec)
        assert observed_next == expected, (
            "trap=0x1 with trap_vec=0x%08X: expected next_pc=0x%08X, observed "
            "next_pc=0x%08X" % (vec, expected, observed_next)
        )
        assert observed_seq == (PC + 2) & MASK32, (
            "trap=0x1 with trap_vec=0x%08X: expected pc_seq=0x%08X, observed "
            "pc_seq=0x%08X" % (vec, (PC + 2) & MASK32, observed_seq)
        )
