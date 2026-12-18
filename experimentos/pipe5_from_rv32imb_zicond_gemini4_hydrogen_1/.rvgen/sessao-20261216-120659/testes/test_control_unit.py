import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_control_unit_sub_smoke(dut):
    """Verify combinational decoding of SUB instruction to alu_op."""
    # SUB x3, x1, x2: opcode=0x33, funct3=0x0, funct7=0x20
    dut.instr.value = 0x402081B3
    await Timer(1, unit="ns")

    observed = int(dut.alu_op.value)
    expected = 0x01
    assert observed == expected, (
        f"Expected alu_op=0x{expected:02X} for SUB (0x402081B3), "
        f"got 0x{observed:02X}"
    )
