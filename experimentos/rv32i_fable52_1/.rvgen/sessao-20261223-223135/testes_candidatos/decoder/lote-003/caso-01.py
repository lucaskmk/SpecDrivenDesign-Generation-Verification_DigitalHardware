import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32i


# alu_op codes from the decoder contract.
ALU_ADD = 0x0
ALU_SUB = 0x1

OUTPUT_PORTS = (
    "rs1_addr",
    "rs2_addr",
    "rd_addr",
    "imm",
    "alu_op",
    "alu_a_sel",
    "alu_b_sel",
    "reg_write",
    "wb_sel",
    "mem_write",
    "mem_width",
    "load_unsigned",
    "is_branch",
    "is_jal",
    "is_jalr",
    "funct3",
)


def read_resolved(dut, name):
    """Return the integer value of an output port, requiring every bit to be 0 or 1."""
    value = getattr(dut, name).value
    # Works for both Logic (scalar) and LogicArray (vector) in cocotb 2:
    # str() yields one character per bit.
    bits = str(value)
    assert len(bits) > 0 and all(bit in "01" for bit in bits), (
        f"{name}: expected every bit resolved to 0 or 1, observed {bits}"
    )
    return int(value)


@cocotb.test()
async def test_decoder_op_sub_selects_sub_alu_op(dut):
    """OP class, funct3 0x0, instr[30] set (SUB): alu_op is SUB, rest of the OP row is unchanged."""
    # Same registers as the approved register-register ADD case (add x3, x1, x2),
    # so the only difference from that case is the SUB/ADD selector bit.
    program = assemble_rv32i("sub x3, x1, x2\n")
    assert len(program) == 1, (
        f"assembled program: expected 1 instruction, observed {len(program)}"
    )
    first_pc = min(program.keys())
    instr_word = int(program[first_pc]) & 0xFFFFFFFF

    # The only input port of the entity is `instr`; drive it to a known value.
    dut.instr.value = instr_word

    # Purely combinational: wait a non-zero simulation time before sampling.
    await Timer(1, unit="ns")

    # Sample all 16 outputs; every bit must be resolved.
    observed = {}
    for name in OUTPUT_PORTS:
        observed[name] = read_resolved(dut, name)

    # Focal behavior: instr[30] selects SUB instead of ADD in OP with funct3 0x0.
    assert observed["alu_op"] == ALU_SUB, (
        f"alu_op for 'sub x3, x1, x2' (instr 0x{instr_word:08X}): "
        f"expected 0x{ALU_SUB:X} (SUB), observed 0x{observed['alu_op']:X}"
    )
    assert observed["alu_op"] != ALU_ADD, (
        f"alu_op for 'sub x3, x1, x2': expected a code different from "
        f"0x{ALU_ADD:X} (ADD), observed 0x{observed['alu_op']:X}"
    )

    # Remaining outputs: full OP class row, identical to the register-register ADD case.
    expected_rest = {
        "alu_a_sel": 0x0,        # rs1
        "alu_b_sel": 0x0,        # rs2
        "reg_write": 0x1,
        "wb_sel": 0x0,           # ALU result
        "mem_write": 0x0,
        "mem_width": 0x2,        # word
        "load_unsigned": 0x0,
        "is_branch": 0x0,
        "is_jal": 0x0,
        "is_jalr": 0x0,
        "imm": 0x00000000,       # none format, unaffected by instr[30]
        "rs1_addr": 0x01,
        "rs2_addr": 0x02,
        "rd_addr": 0x03,
        "funct3": 0x0,
    }
    for name, expected in expected_rest.items():
        assert observed[name] == expected, (
            f"{name} for 'sub x3, x1, x2' (instr 0x{instr_word:08X}): "
            f"expected 0x{expected:X}, observed 0x{observed[name]:X}"
        )
