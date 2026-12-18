"""Standalone component-level Cocotb test for the combinational `alu` entity.

Focal causal behavior (single new factor): the SUB selector code
(`alu_sel = 0x1`) computes ``result = (op_a - op_b) modulo 2**32`` and exposes
no carry-out, no borrow-out, no overflow and no saturation on any public port.

Scope discipline:
  * exactly one directed operand pair, exactly one selector code;
  * no `alu_sel` sweep, no operand enumeration;
  * only `result` is observed -- `cmp_lt_s` / `cmp_lt_u` belong to a different
    semantic factor and are deliberately not asserted here;
  * the golden model is a plain Python computation inside this file, never a
    second instance of the DUT and never an internal signal;
  * the `alu` interface carries no instruction field, so no RV32I assembler
    helper (`assemble_rv32i`) is required or used by this test.

The DUT is purely combinational and stateless: it has no clock, no enable and
no reset port, so "initialization" means driving every input port with a
defined `'0'`/`'1'` value and allowing combinational settling before sampling.
"""

import cocotb
from cocotb.triggers import Timer

# ---------------------------------------------------------------------------
# Local helpers (everything this single test needs)
# ---------------------------------------------------------------------------

MASK32 = 0xFFFFFFFF          # 32-bit wrap mask
SEL_ADD = 0x0                # alu_sel encoding of ADD (reference only, unused)
SEL_SUB = 0x1                # alu_sel encoding of SUB -- the focal code


def golden_sub(op_a: int, op_b: int) -> int:
    """Independent golden model of the subtract path.

    Returns the modulo-2**32 difference. It intentionally models nothing else:
    no borrow bit, no carry bit, no clamping, no sticky state.
    """
    return (op_a - op_b) & MASK32


def h32(value: int) -> str:
    """Format a 32-bit quantity as hexadecimal for assertion messages."""
    return f"0x{value & MASK32:08X}"


# ---------------------------------------------------------------------------
# The one test
# ---------------------------------------------------------------------------


@cocotb.test()
async def test_alu_sub_modulo_2pow32_no_auxiliary_flag(dut):
    """SUB yields (op_a - op_b) mod 2**32 on `result`, with no borrow/carry
    indication observable anywhere on the public interface."""

    # --- Directed vector ---------------------------------------------------
    # Chosen so that the difference of the pair differs from the sum of the
    # same pair: a datapath stuck on the add code cannot produce this value.
    #   op_a = 0x80000000, op_b = 0x00000001
    #     SUB -> 0x7FFFFFFF   (golden expectation)
    #     ADD -> 0x80000001   (must NOT be observed)
    # The pair also sits exactly on the signed-range boundary, so any
    # saturating or sign-clamping implementation would diverge from the
    # modulo-2**32 model.
    op_a = 0x80000000
    op_b = 0x00000001
    alu_sel = SEL_SUB

    expected = golden_sub(op_a, op_b)

    # Harness self-check (Python-side only, not a DUT observation): the vector
    # is only meaningful if it separates SUB from ADD.
    assert expected != ((op_a + op_b) & MASK32), (
        "test vector defect: SUB and ADD expectations coincide, so the vector "
        f"cannot witness subtraction (op_a={h32(op_a)}, op_b={h32(op_b)})"
    )

    # --- Deterministic initialization --------------------------------------
    # Drive every declared input port with defined logic values before any
    # sampling; the contract leaves outputs undefined until then.
    dut.op_a.value = 0x00000000
    dut.op_b.value = 0x00000000
    dut.alu_sel.value = SEL_ADD
    await Timer(1, unit="ns")

    # --- Apply the single SUB vector ---------------------------------------
    dut.op_a.value = op_a
    dut.op_b.value = op_b
    dut.alu_sel.value = alu_sel
    await Timer(1, unit="ns")  # combinational settling (>= one delta)

    # --- Observe the focal port only ---------------------------------------
    observed = int(dut.result.value)

    assert observed == expected, (
        "SUB result mismatch: "
        f"op_a={h32(op_a)}, op_b={h32(op_b)}, alu_sel=0x{alu_sel:X}; "
        f"expected {h32(expected)} (modulo-2**32 difference, no auxiliary "
        f"flag), observed {h32(observed)}"
    )
