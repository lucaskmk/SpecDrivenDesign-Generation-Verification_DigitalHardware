import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_control_unit_smoke_sub(dut):
    """Smoke test decoding of RV32I SUB (opcode=0x33, funct3=0x0, funct7=0x20)."""
    dut.opcode.value = 0x33
    dut.funct3.value = 0x0
    dut.funct7.value = 0x20

    await Timer(1, unit="ns")

    observed = {
        "imm_sel": int(dut.imm_sel.value),
        "alu_op": int(dut.alu_op.value),
        "alu_src_a": int(dut.alu_src_a.value),
        "alu_src_b": int(dut.alu_src_b.value),
        "reg_write": int(dut.reg_write.value),
        "wb_sel": int(dut.wb_sel.value),
        "mem_write": int(dut.mem_write.value),
        "mem_width": int(dut.mem_width.value),
        "is_branch": int(dut.is_branch.value),
        "is_jal": int(dut.is_jal.value),
        "is_jalr": int(dut.is_jalr.value),
    }

    expected = {
        "imm_sel": 0x0,
        "alu_op": 0x8,
        "alu_src_a": 0,
        "alu_src_b": 0,
        "reg_write": 1,
        "wb_sel": 0x0,
        "mem_write": 0,
        "mem_width": 0x0,
        "is_branch": 0,
        "is_jal": 0,
        "is_jalr": 0,
    }

    assert observed == expected, (
        "SUB decode mismatch (opcode=0x33, funct3=0x0, funct7=0x20): "
        f"expected imm_sel=0x{expected['imm_sel']:X}, alu_op=0x{expected['alu_op']:X}, "
        f"alu_src_a={expected['alu_src_a']}, alu_src_b={expected['alu_src_b']}, "
        f"reg_write={expected['reg_write']}, wb_sel=0x{expected['wb_sel']:X}, "
        f"mem_write={expected['mem_write']}, mem_width=0x{expected['mem_width']:X}, "
        f"is_branch={expected['is_branch']}, is_jal={expected['is_jal']}, is_jalr={expected['is_jalr']}; "
        f"got imm_sel=0x{observed['imm_sel']:X}, alu_op=0x{observed['alu_op']:X}, "
        f"alu_src_a={observed['alu_src_a']}, alu_src_b={observed['alu_src_b']}, "
        f"reg_write={observed['reg_write']}, wb_sel=0x{observed['wb_sel']:X}, "
        f"mem_write={observed['mem_write']}, mem_width=0x{observed['mem_width']:X}, "
        f"is_branch={observed['is_branch']}, is_jal={observed['is_jal']}, is_jalr={observed['is_jalr']}"
    )
