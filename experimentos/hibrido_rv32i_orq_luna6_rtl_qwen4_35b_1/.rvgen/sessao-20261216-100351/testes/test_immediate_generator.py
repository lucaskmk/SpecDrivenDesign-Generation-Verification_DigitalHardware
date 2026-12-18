import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_immediate_generator_smoke(dut):
    dut.instr.value = 0x80000000
    await Timer(1, unit="ns")

    expected = (0xFFFFF800, 0xFFFFF800, 0xFFFFF000, 0x80000000, 0xFFF00000)
    observed = (
        int(dut.imm_i.value),
        int(dut.imm_s.value),
        int(dut.imm_b.value),
        int(dut.imm_u.value),
        int(dut.imm_j.value),
    )
    assert observed == expected, f"expected {expected}, observed {observed}"
