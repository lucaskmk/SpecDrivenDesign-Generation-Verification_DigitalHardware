import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imb_zicond


def _assert_control_outputs(dut, mnemonic, asm_text, instr_word, expected):
    """Assert all twelve declared output ports of control_unit."""
    alu_op = int(dut.alu_op.value)
    alu_src_a = int(dut.alu_src_a.value)
    alu_src_b = int(dut.alu_src_b.value)
    reg_write = int(dut.reg_write.value)
    wb_sel = int(dut.wb_sel.value)
    data_write = int(dut.data_write.value)
    data_width = int(dut.data_width.value)
    load_unsigned = int(dut.load_unsigned.value)
    branch_op = int(dut.branch_op.value)
    is_branch = int(dut.is_branch.value)
    is_jal = int(dut.is_jal.value)
    is_jalr = int(dut.is_jalr.value)

    ctx = f"{mnemonic} ({asm_text}, instr=0x{instr_word:08X})"

    assert alu_op == expected["alu_op"], (
        f"{ctx}: expected alu_op=0x{expected['alu_op']:02X}, got 0x{alu_op:02X}"
    )
    assert alu_src_a == expected["alu_src_a"], (
        f"{ctx}: expected alu_src_a={expected['alu_src_a']}, got {alu_src_a}"
    )
    assert alu_src_b == expected["alu_src_b"], (
        f"{ctx}: expected alu_src_b=0x{expected['alu_src_b']:01X}, got 0x{alu_src_b:01X}"
    )
    assert reg_write == expected["reg_write"], (
        f"{ctx}: expected reg_write={expected['reg_write']}, got {reg_write}"
    )
    assert wb_sel == expected["wb_sel"], (
        f"{ctx}: expected wb_sel=0x{expected['wb_sel']:01X}, got 0x{wb_sel:01X}"
    )
    assert data_write == expected["data_write"], (
        f"{ctx}: expected data_write={expected['data_write']}, got {data_write}"
    )
    assert data_width == expected["data_width"], (
        f"{ctx}: expected data_width=0x{expected['data_width']:01X}, got 0x{data_width:01X}"
    )
    assert load_unsigned == expected["load_unsigned"], (
        f"{ctx}: expected load_unsigned={expected['load_unsigned']}, got {load_unsigned}"
    )
    assert branch_op == expected["branch_op"], (
        f"{ctx}: expected branch_op=0x{expected['branch_op']:01X}, got 0x{branch_op:01X}"
    )
    assert is_branch == expected["is_branch"], (
        f"{ctx}: expected is_branch={expected['is_branch']}, got {is_branch}"
    )
    assert is_jal == expected["is_jal"], (
        f"{ctx}: expected is_jal={expected['is_jal']}, got {is_jal}"
    )
    assert is_jalr == expected["is_jalr"], (
        f"{ctx}: expected is_jalr={expected['is_jalr']}, got {is_jalr}"
    )


@cocotb.test()
async def test_control_unit_load_store_decoding(dut):
    """Verify combinational decoding of all RV32I LOAD and STORE instructions."""
    program = assemble_rv32imb_zicond(
        "lb x3, -4(x2)\n"
        "lh x5, 8(x4)\n"
        "lw x7, -12(x6)\n"
        "lbu x9, 16(x8)\n"
        "lhu x11, -20(x10)\n"
        "sb x13, 24(x12)\n"
        "sh x15, -28(x14)\n"
        "sw x17, 32(x16)"
    )

    cases = [
        (
            0x00,
            "LB",
            "lb x3, -4(x2)",
            {
                "alu_op": 0x00,
                "alu_src_a": 0,
                "alu_src_b": 0x1,
                "reg_write": 1,
                "wb_sel": 0x1,
                "data_write": 0,
                "data_width": 0x0,
                "load_unsigned": 0,
                "branch_op": 0x0,
                "is_branch": 0,
                "is_jal": 0,
                "is_jalr": 0,
            },
        ),
        (
            0x04,
            "LH",
            "lh x5, 8(x4)",
            {
                "alu_op": 0x00,
                "alu_src_a": 0,
                "alu_src_b": 0x1,
                "reg_write": 1,
                "wb_sel": 0x1,
                "data_write": 0,
                "data_width": 0x1,
                "load_unsigned": 0,
                "branch_op": 0x0,
                "is_branch": 0,
                "is_jal": 0,
                "is_jalr": 0,
            },
        ),
        (
            0x08,
            "LW",
            "lw x7, -12(x6)",
            {
                "alu_op": 0x00,
                "alu_src_a": 0,
                "alu_src_b": 0x1,
                "reg_write": 1,
                "wb_sel": 0x1,
                "data_write": 0,
                "data_width": 0x2,
                "load_unsigned": 0,
                "branch_op": 0x0,
                "is_branch": 0,
                "is_jal": 0,
                "is_jalr": 0,
            },
        ),
        (
            0x0C,
            "LBU",
            "lbu x9, 16(x8)",
            {
                "alu_op": 0x00,
                "alu_src_a": 0,
                "alu_src_b": 0x1,
                "reg_write": 1,
                "wb_sel": 0x1,
                "data_write": 0,
                "data_width": 0x0,
                "load_unsigned": 1,
                "branch_op": 0x0,
                "is_branch": 0,
                "is_jal": 0,
                "is_jalr": 0,
            },
        ),
        (
            0x10,
            "LHU",
            "lhu x11, -20(x10)",
            {
                "alu_op": 0x00,
                "alu_src_a": 0,
                "alu_src_b": 0x1,
                "reg_write": 1,
                "wb_sel": 0x1,
                "data_write": 0,
                "data_width": 0x1,
                "load_unsigned": 1,
                "branch_op": 0x0,
                "is_branch": 0,
                "is_jal": 0,
                "is_jalr": 0,
            },
        ),
        (
            0x14,
            "SB",
            "sb x13, 24(x12)",
            {
                "alu_op": 0x00,
                "alu_src_a": 0,
                "alu_src_b": 0x2,
                "reg_write": 0,
                "wb_sel": 0x0,
                "data_write": 1,
                "data_width": 0x0,
                "load_unsigned": 0,
                "branch_op": 0x0,
                "is_branch": 0,
                "is_jal": 0,
                "is_jalr": 0,
            },
        ),
        (
            0x18,
            "SH",
            "sh x15, -28(x14)",
            {
                "alu_op": 0x00,
                "alu_src_a": 0,
                "alu_src_b": 0x2,
                "reg_write": 0,
                "wb_sel": 0x0,
                "data_write": 1,
                "data_width": 0x1,
                "load_unsigned": 0,
                "branch_op": 0x0,
                "is_branch": 0,
                "is_jal": 0,
                "is_jalr": 0,
            },
        ),
        (
            0x1C,
            "SW",
            "sw x17, 32(x16)",
            {
                "alu_op": 0x00,
                "alu_src_a": 0,
                "alu_src_b": 0x2,
                "reg_write": 0,
                "wb_sel": 0x0,
                "data_write": 1,
                "data_width": 0x2,
                "load_unsigned": 0,
                "branch_op": 0x0,
                "is_branch": 0,
                "is_jal": 0,
                "is_jalr": 0,
            },
        ),
    ]

    dut.instr.value = 0x00000000
    await Timer(1, unit="ns")

    for pc, mnemonic, asm_text, expected in cases:
        instr_word = program[pc]
        dut.instr.value = instr_word
        await Timer(1, unit="ns")
        _assert_control_outputs(dut, mnemonic, asm_text, instr_word, expected)
