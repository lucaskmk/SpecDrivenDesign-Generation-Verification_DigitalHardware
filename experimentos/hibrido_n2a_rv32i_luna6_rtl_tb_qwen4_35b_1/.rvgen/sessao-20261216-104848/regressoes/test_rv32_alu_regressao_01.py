import cocotb
from cocotb.triggers import Timer

# Operation encodings for rv32_alu (from the semantic contract)
OP_SLT  = "1000"
OP_SLTU = "1001"


@cocotb.test()
async def test_rv32_alu_slti_stale_flag(dut):
    """
    Regression for the official rv32ui-p-slti failure: SLTI with equal operands
    must return 0, not a stale less-than flag from a previous comparison.
    Also covers closely related edge cases for SLT and SLTU.
    """
    # --- Exact failure evidence: slti with rs1=0x00000001, imm=0x001 => result 0 ---
    # First, establish a previous less_signed=1 by performing SLT with 0 < 1.
    dut.operation.value = OP_SLT
    dut.operand_a.value = 0x00000000
    dut.operand_b.value = 0x00000001
    await Timer(1, unit="ns")
    assert int(dut.less_signed.value) == 1, (
        f"Setup: expected less_signed=1, observed {int(dut.less_signed.value)}"
    )
    assert int(dut.result.value) == 0x00000001, (
        f"Setup: expected result=0x00000001, observed 0x{int(dut.result.value):08x}"
    )

    # Now change to equal operands: slti with rs1=1, imm=1.
    # The ALU sees the same SLT operation with operand_a=1, operand_b=1.
    # Expected: less_signed=0, result=0.
    dut.operand_a.value = 0x00000001
    dut.operand_b.value = 0x00000001
    await Timer(1, unit="ns")
    assert int(dut.less_signed.value) == 0, (
        f"SLTI equal: expected less_signed=0, observed {int(dut.less_signed.value)}"
    )
    assert int(dut.result.value) == 0x00000000, (
        f"SLTI equal: expected result=0x00000000, observed 0x{int(dut.result.value):08x}"
    )

    # --- Edge case 1: previous less_signed=0, then a<b (0 < 1) must yield 1 ---
    # The previous state is now less_signed=0 from the equal case.
    dut.operand_a.value = 0x00000000
    dut.operand_b.value = 0x00000001
    await Timer(1, unit="ns")
    assert int(dut.less_signed.value) == 1, (
        f"SLT after equal: expected less_signed=1, observed {int(dut.less_signed.value)}"
    )
    assert int(dut.result.value) == 0x00000001, (
        f"SLT after equal: expected result=0x00000001, observed 0x{int(dut.result.value):08x}"
    )

    # --- Edge case 2: SLTU with previous less_unsigned=1, then equal operands must yield 0 ---
    # First, set less_unsigned=1 with 0 < 1.
    dut.operation.value = OP_SLTU
    dut.operand_a.value = 0x00000000
    dut.operand_b.value = 0x00000001
    await Timer(1, unit="ns")
    assert int(dut.less_unsigned.value) == 1, (
        f"SLTU setup: expected less_unsigned=1, observed {int(dut.less_unsigned.value)}"
    )
    assert int(dut.result.value) == 0x00000001, (
        f"SLTU setup: expected result=0x00000001, observed 0x{int(dut.result.value):08x}"
    )

    # Now equal operands: 1 < 1 unsigned is false.
    dut.operand_a.value = 0x00000001
    dut.operand_b.value = 0x00000001
    await Timer(1, unit="ns")
    assert int(dut.less_unsigned.value) == 0, (
        f"SLTU equal: expected less_unsigned=0, observed {int(dut.less_unsigned.value)}"
    )
    assert int(dut.result.value) == 0x00000000, (
        f"SLTU equal: expected result=0x00000000, observed 0x{int(dut.result.value):08x}"
    )

    # --- Edge case 3: SLTU with previous less_unsigned=0, then a<b must yield 1 ---
    # Previous state is less_unsigned=0 from the equal case.
    dut.operand_a.value = 0x00000000
    dut.operand_b.value = 0x00000001
    await Timer(1, unit="ns")
    assert int(dut.less_unsigned.value) == 1, (
        f"SLTU after equal: expected less_unsigned=1, observed {int(dut.less_unsigned.value)}"
    )
    assert int(dut.result.value) == 0x00000001, (
        f"SLTU after equal: expected result=0x00000001, observed 0x{int(dut.result.value):08x}"
    )
