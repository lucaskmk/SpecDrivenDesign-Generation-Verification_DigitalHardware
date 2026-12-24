import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def comparison_result_follows_operand_order(dut):
    """The order of fs1 relative to fs2 determines FEQ.S, FLT.S and FLE.S."""
    fs2 = 0x40000000  # 2.0, held constant for every relation

    # Constant inputs; only fs1 and the witnessed fp_op selector change below.
    dut.fp_op.value = 0x5
    dut.rm.value = 0x1
    dut.fs1.value = 0x3F800000
    dut.fs2.value = fs2
    dut.int_rs1.value = 0x12345678

    operations = (
        ("FEQ.S", 0x5),
        ("FLT.S", 0x6),
        ("FLE.S", 0x7),
    )

    # (relation, fs1, expected result for each operation)
    relations = (
        (
            "fs1 < fs2",
            0x3F800000,  # 1.0
            {"FEQ.S": 0x00000000, "FLT.S": 0x00000001, "FLE.S": 0x00000001},
        ),
        (
            "fs1 = fs2",
            0x40000000,  # 2.0
            {"FEQ.S": 0x00000001, "FLT.S": 0x00000000, "FLE.S": 0x00000001},
        ),
        (
            "fs1 > fs2",
            0x40400000,  # 3.0
            {"FEQ.S": 0x00000000, "FLT.S": 0x00000000, "FLE.S": 0x00000000},
        ),
    )

    for relation, fs1, expected_results in relations:
        dut.fs1.value = fs1

        for name, fp_op in operations:
            dut.fp_op.value = fp_op
            await Timer(1, unit="ns")

            context = (
                f"{name} with {relation} "
                f"(fs1=0x{fs1:08X}, fs2=0x{fs2:08X})"
            )

            expected = expected_results[name]
            observed = int(dut.result.value)
            assert observed == expected, (
                f"{context}: expected result=0x{expected:08X}, "
                f"observed 0x{observed:08X}"
            )

            observed_flags = int(dut.flags.value)
            assert observed_flags == 0x00, (
                f"{context}: expected flags=0x00, "
                f"observed 0x{observed_flags:02X}"
            )
