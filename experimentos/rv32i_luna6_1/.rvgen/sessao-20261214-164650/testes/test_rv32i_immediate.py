import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_immediate_sign_bit(dut):
    dut.instr.value = 0x80000000
    await Timer(1, unit="ns")

    observed = (
        int(dut.imm_i.value),
        int(dut.imm_s.value),
        int(dut.imm_b.value),
        int(dut.imm_u.value),
        int(dut.imm_j.value),
    )
    expected = (0xFFFFF800, 0xFFFFF800, 0xFFFFF000, 0x80000000, 0xFFF00000)

    assert observed == expected, (
        f"expected {[f'0x{x:08X}' for x in expected]}, "
        f"observed {[f'0x{x:08X}' for x in observed]}"
    )
