import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_branch_unit_funct3_selects_branch_condition(dut):
    """For a valid branch, funct3 selects the rs1/rs2 relation driving redirect."""
    # Fixed context: valid, uncompressed, only the branch class asserted.
    dut.valid.value = 1
    dut.is_branch.value = 1
    dut.is_jal.value = 0
    dut.is_jalr.value = 0
    dut.is_compressed.value = 0
    dut.funct3.value = 0x0
    dut.pc.value = 0x00001000
    dut.imm.value = 0x00000234
    dut.rs1_data.value = 0x12345678
    dut.rs2_data.value = 0x12345678

    conditions = (
        ("BEQ", 0x0),
        ("BNE", 0x1),
        ("BLT", 0x4),
        ("BGE", 0x5),
        ("BLTU", 0x6),
        ("BGEU", 0x7),
    )

    # (relation, rs1_data, rs2_data, names of the taken conditions)
    relations = (
        (
            "equal operands",
            0x12345678,
            0x12345678,
            ("BEQ", "BGE", "BGEU"),
        ),
        (
            "rs1 lower signed, higher unsigned",
            0x80000000,
            0x7FFFFFFF,
            ("BNE", "BLT", "BGEU"),
        ),
        (
            "rs1 higher signed, lower unsigned",
            0x7FFFFFFF,
            0x80000000,
            ("BNE", "BGE", "BLTU"),
        ),
    )

    for relation, rs1_data, rs2_data, taken in relations:
        dut.rs1_data.value = rs1_data
        dut.rs2_data.value = rs2_data

        for name, funct3 in conditions:
            dut.funct3.value = funct3
            await Timer(1, unit="ns")

            expected = 1 if name in taken else 0
            observed = int(dut.redirect.value)
            assert observed == expected, (
                f"{name} (funct3=0x{funct3:X}), {relation}, "
                f"rs1_data=0x{rs1_data:08X}, rs2_data=0x{rs2_data:08X}: "
                f"expected redirect={expected}, observed redirect={observed}"
            )
