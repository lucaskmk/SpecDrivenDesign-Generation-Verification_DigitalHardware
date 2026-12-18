import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imb_zicond


def _assert_control_outputs(dut, instr_name, expected_vectors, expected_scalars):
    """Verify all twelve control_unit output ports against expected values."""
    for port_name, (expected, width_hex) in expected_vectors.items():
        observed = int(getattr(dut, port_name).value)
        assert observed == expected, (
            f"{instr_name}: expected {port_name}=0x{expected:0{width_hex}X}, "
            f"got 0x{observed:0{width_hex}X}"
        )

    for port_name, expected in expected_scalars.items():
        observed = int(getattr(dut, port_name).value)
        assert observed == expected, (
            f"{instr_name}: expected {port_name}={expected}, got {observed}"
        )


@cocotb.test()
async def test_control_unit_u_type_lui_auipc(dut):
    """Verify combinational decoding of U-type instructions LUI and AUIPC."""
    program = assemble_rv32imb_zicond(
        "lui x5, 0x12345\n"
        "auipc x5, 0x12345"
    )

    lui_instr = program[0x0]
    auipc_instr = program[0x4]

    # LUI: alu_op=0x0A (ALU_PASS_B), alu_src_a=0 (rs1), alu_src_b=0x3 (U-imm),
    # reg_write=1, wb_sel=0x0 (ALU result), memory/control-transfer flags=0.
    dut.instr.value = lui_instr
    await Timer(1, unit="ns")
    _assert_control_outputs(
        dut,
        "LUI",
        expected_vectors={
            "alu_op": (0x0A, 2),
            "alu_src_b": (0x3, 1),
            "wb_sel": (0x0, 1),
            "data_width": (0x0, 1),
            "branch_op": (0x0, 1),
        },
        expected_scalars={
            "alu_src_a": 0,
            "reg_write": 1,
            "data_write": 0,
            "load_unsigned": 0,
            "is_branch": 0,
            "is_jal": 0,
            "is_jalr": 0,
        },
    )

    # AUIPC: alu_op=0x00 (ALU_ADD), alu_src_a=1 (PC), alu_src_b=0x3 (U-imm),
    # reg_write=1, wb_sel=0x0 (ALU result), memory/control-transfer flags=0.
    dut.instr.value = auipc_instr
    await Timer(1, unit="ns")
    _assert_control_outputs(
        dut,
        "AUIPC",
        expected_vectors={
            "alu_op": (0x00, 2),
            "alu_src_b": (0x3, 1),
            "wb_sel": (0x0, 1),
            "data_width": (0x0, 1),
            "branch_op": (0x0, 1),
        },
        expected_scalars={
            "alu_src_a": 1,
            "reg_write": 1,
            "data_write": 0,
            "load_unsigned": 0,
            "is_branch": 0,
            "is_jal": 0,
            "is_jalr": 0,
        },
    )
