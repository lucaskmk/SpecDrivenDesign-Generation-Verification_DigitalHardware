import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32i


def _resolved_int(dut, name):
    """Read a public output port, requiring every bit to be resolved 0/1."""
    value = getattr(dut, name).value
    text = str(value)
    assert len(text) > 0 and all(ch in "01" for ch in text), (
        f"{name}: expected every bit resolved to 0 or 1, observed '{text}'"
    )
    return int(value)


@cocotb.test()
async def test_decoder_op_class_control_row_add(dut):
    """OP class control row observed on the base register-register ADD (add x3, x1, x2)."""
    # Legal RV32I source, assembled by the provided tool; a single instruction at pc 0.
    program = assemble_rv32i("add x3, x1, x2")
    assert 0x00000000 in program, (
        f"assembler output: expected an instruction at pc 0x00000000, "
        f"observed pcs {[hex(pc) for pc in program]}"
    )
    word = program[0x00000000] & 0xFFFFFFFF

    # The only input port of the entity is `instr`; there is no clock and no reset.
    dut.instr.value = word

    # Purely combinational: wait a non-zero simulation time before sampling.
    await Timer(1, unit="ns")

    # Expected OP row of the class table, plus the raw slices of add x3, x1, x2.
    # Each entry: (port name, expected value, hex digits used in the message).
    expected_outputs = [
        # Focal evidence: class-determined control row and none-format immediate.
        ("alu_op", 0x0, 1),          # ADD
        ("alu_a_sel", 0x0, 1),       # operand A = rs1
        ("alu_b_sel", 0x0, 1),       # operand B = rs2
        ("reg_write", 0x1, 1),       # register write enabled
        ("wb_sel", 0x0, 1),          # write-back from the ALU result
        ("mem_write", 0x0, 1),       # no memory write
        ("mem_width", 0x2, 1),       # word
        ("load_unsigned", 0x0, 1),   # not an unsigned load
        ("is_branch", 0x0, 1),
        ("is_jal", 0x0, 1),
        ("is_jalr", 0x0, 1),
        ("imm", 0x00000000, 8),      # none format
        # Raw slices, completing the full-output comparison (not new evidence).
        ("rs1_addr", 0x01, 2),
        ("rs2_addr", 0x02, 2),
        ("rd_addr", 0x03, 2),
        ("funct3", 0x0, 1),
    ]

    # First require every bit of every output to be resolved, then compare values.
    observed_outputs = {}
    for name, _expected, _digits in expected_outputs:
        observed_outputs[name] = _resolved_int(dut, name)

    for name, expected, digits in expected_outputs:
        observed = observed_outputs[name]
        assert observed == expected, (
            f"{name} for 'add x3, x1, x2' (instr 0x{word:08X}): "
            f"expected 0x{expected:0{digits}X}, observed 0x{observed:0{digits}X}"
        )
