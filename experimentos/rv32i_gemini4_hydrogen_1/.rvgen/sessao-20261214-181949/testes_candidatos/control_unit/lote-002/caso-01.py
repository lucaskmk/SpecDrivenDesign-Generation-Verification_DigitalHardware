import re
import cocotb
from cocotb.triggers import Timer


def _parse_reg(token: str) -> int:
    name = token.strip().lower()
    if name == "zero":
        return 0
    if not name.startswith("x"):
        raise ValueError(f"Unsupported register name: {token}")
    idx = int(name[1:])
    if idx < 0 or idx > 31:
        raise ValueError(f"Register index out of range: {token}")
    return idx


def assemble_rv32i(source: str) -> list[int]:
    """Assemble legal RV32I store instructions into 32-bit machine words."""
    store_funct3 = {
        "sb": 0x0,
        "sh": 0x1,
        "sw": 0x2,
    }
    words: list[int] = []
    for raw_line in source.splitlines():
        line = raw_line.split("#", 1)[0].strip()
        if not line:
            continue
        match = re.fullmatch(
            r"(sb|sh|sw)\s+([a-zA-Z0-9]+)\s*,\s*([-+]?(?:0x[0-9a-fA-F]+|\d+))\s*\(\s*([a-zA-Z0-9]+)\s*\)",
            line,
        )
        if not match:
            raise ValueError(f"Unsupported RV32I instruction: {line}")
        mnemonic, rs2_tok, imm_tok, rs1_tok = match.groups()
        rs2 = _parse_reg(rs2_tok)
        rs1 = _parse_reg(rs1_tok)
        imm = int(imm_tok, 0)
        if imm < -0x800 or imm > 0x7FF:
            raise ValueError(f"S-immediate out of 12-bit signed range: {imm}")
        imm12 = imm & 0xFFF
        imm_lo = imm12 & 0x1F
        imm_hi = (imm12 >> 5) & 0x7F
        word = (
            (imm_hi << 25)
            | (rs2 << 20)
            | (rs1 << 15)
            | (store_funct3[mnemonic] << 12)
            | (imm_lo << 7)
            | 0x23
        )
        words.append(word)
    return words


@cocotb.test()
async def test_control_unit_store_width_decoding(dut):
    """Verify funct3-driven data_width decoding across SB, SH, and SW."""
    cases = [
        ("sb x0, 0(x0)", 0x0),
        ("sh x0, 0(x0)", 0x1),
        ("sw x0, 0(x0)", 0x2),
    ]

    observed_widths: list[int] = []
    for asm_line, expected_width in cases:
        instr = assemble_rv32i(asm_line)[0]
        opcode = instr & 0x7F
        funct3 = (instr >> 12) & 0x7
        funct7 = (instr >> 25) & 0x7F

        dut.opcode.value = opcode
        dut.funct3.value = funct3
        dut.funct7.value = funct7
        await Timer(1, unit="ns")

        reg_write = int(dut.reg_write.value)
        alu_src_a = int(dut.alu_src_a.value)
        alu_src_b = int(dut.alu_src_b.value)
        alu_op = int(dut.alu_op.value)
        wb_sel = int(dut.wb_sel.value)
        is_branch = int(dut.is_branch.value)
        is_jal = int(dut.is_jal.value)
        is_jalr = int(dut.is_jalr.value)
        mem_write = int(dut.mem_write.value)
        data_width = int(dut.data_width.value)
        load_unsigned = int(dut.load_unsigned.value)

        assert reg_write == 0, f"{asm_line}: expected reg_write 0, got {reg_write}"
        assert alu_src_a == 0, f"{asm_line}: expected alu_src_a 0, got {alu_src_a}"
        assert alu_src_b == 0x2, f"{asm_line}: expected alu_src_b 0x2, got 0x{alu_src_b:x}"
        assert alu_op == 0x0, f"{asm_line}: expected alu_op 0x0, got 0x{alu_op:x}"
        assert wb_sel == 0x0, f"{asm_line}: expected wb_sel 0x0, got 0x{wb_sel:x}"
        assert is_branch == 0, f"{asm_line}: expected is_branch 0, got {is_branch}"
        assert is_jal == 0, f"{asm_line}: expected is_jal 0, got {is_jal}"
        assert is_jalr == 0, f"{asm_line}: expected is_jalr 0, got {is_jalr}"
        assert mem_write == 1, f"{asm_line}: expected mem_write 1, got {mem_write}"
        assert data_width == expected_width, (
            f"{asm_line}: expected data_width 0x{expected_width:x}, got 0x{data_width:x}"
        )
        assert load_unsigned == 0, (
            f"{asm_line}: expected load_unsigned 0, got {load_unsigned}"
        )

        observed_widths.append(data_width)

    assert len(set(observed_widths)) == 3, (
        f"Expected distinct data_width values for SB/SH/SW, got {[hex(w) for w in observed_widths]}"
    )
