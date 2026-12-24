import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32i


# Encodings taken from the decoder contract.
ALU_ADD = 0x0
ALU_SUB = 0x1
WB_ALU = 0x0
WIDTH_WORD = 0x2

# Operands of the single focal instruction: addi x5, x9, -3
RS1_INDEX = 9
RD_INDEX = 5
IMMEDIATE = -3

ALL_OUTPUTS = (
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
    """Read a declared output port, requiring every bit to be 0 or 1."""
    value = getattr(dut, name).value
    text = str(value)
    assert len(text) > 0 and all(ch in "01" for ch in text), (
        f"{name}: expected every bit resolved to 0 or 1, observed '{text}'"
    )
    return int(value)


@cocotb.test()
async def test_decoder_addi_op_imm_control_row(dut):
    """ADDI with a negative immediate yields the full OP-IMM control row with ADD."""
    program = assemble_rv32i("addi x5, x9, -3")
    first_pc = min(program.keys())
    word = int(program[first_pc]) & 0xFFFFFFFF

    # Stimulus precondition: the negative immediate sets instr[31] and instr[30].
    bit31 = (word >> 31) & 0x1
    bit30 = (word >> 30) & 0x1
    assert bit31 == 0x1, f"stimulus instr[31]: expected 0x1, observed 0x{bit31:X}"
    assert bit30 == 0x1, f"stimulus instr[30]: expected 0x1, observed 0x{bit30:X}"

    # The only input port of the entity is `instr`.
    dut.instr.value = word

    # Purely combinational: wait a non-zero simulation time before sampling.
    await Timer(1, unit="ns")

    observed = {}
    for name in ALL_OUTPUTS:
        observed[name] = read_resolved(dut, name)

    expected = {
        "rs1_addr": RS1_INDEX,
        "rs2_addr": (word >> 20) & 0x1F,
        "rd_addr": RD_INDEX,
        "imm": IMMEDIATE & 0xFFFFFFFF,
        "alu_op": ALU_ADD,
        "alu_a_sel": 0,
        "alu_b_sel": 1,
        "reg_write": 1,
        "wb_sel": WB_ALU,
        "mem_write": 0,
        "mem_width": WIDTH_WORD,
        "load_unsigned": 0,
        "is_branch": 0,
        "is_jal": 0,
        "is_jalr": 0,
        "funct3": 0x0,
    }

    # Focal check: ADDI with instr[30] set must stay ADD, never SUB.
    assert observed["alu_op"] != ALU_SUB, (
        f"alu_op for ADDI instr 0x{word:08X}: expected 0x{ALU_ADD:X} (ADD), "
        f"observed 0x{observed['alu_op']:X} (SUB)"
    )

    for name in ALL_OUTPUTS:
        assert observed[name] == expected[name], (
            f"{name} for ADDI instr 0x{word:08X}: expected 0x{expected[name]:X}, "
            f"observed 0x{observed[name]:X}"
        )
