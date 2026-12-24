import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_sub_smoke(dut):
    """Smoke test: SUB (opcode 0x33, funct3 0x0, funct7 0x20) computes a - b."""
    # SUB x3, x1, x2 -> funct7=0x20, rs2=2, rs1=1, funct3=0, rd=3, opcode=0x33
    instr = 0x402081B3
    a = 0xF0F000FF
    b = 0x00FF000F
    expected = (a - b) & 0xFFFFFFFF  # 0xEFF100F0

    dut.instr.value = instr
    dut.a.value = a
    dut.b.value = b

    await Timer(1, unit="ns")

    observed = int(dut.result.value)
    assert observed == expected, (
        f"SUB mismatch: instr=0x{instr:08X} a=0x{a:08X} b=0x{b:08X} "
        f"expected=0x{expected:08X} observed=0x{observed:08X}"
    )
