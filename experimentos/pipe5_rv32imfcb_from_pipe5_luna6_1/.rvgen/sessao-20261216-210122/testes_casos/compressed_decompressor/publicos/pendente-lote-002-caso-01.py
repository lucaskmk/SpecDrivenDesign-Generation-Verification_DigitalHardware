import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_c_slli_expands_to_canonical_slli(dut):
    # C.SLLI x9, 7: quadrant 2, rd=x9, shamt=7.
    compressed = 0x049E
    dut.instr_data.value = compressed & 0xFFFF
    await Timer(1, unit="ns")

    observed = (
        int(dut.instr_canonical.value),
        int(dut.instr_raw.value),
        int(dut.is_compressed.value),
        int(dut.illegal.value),
    )
    expected = (0x00749493, compressed, 1, 0)
    assert observed == expected, f"expected {expected}, observed {observed}"
