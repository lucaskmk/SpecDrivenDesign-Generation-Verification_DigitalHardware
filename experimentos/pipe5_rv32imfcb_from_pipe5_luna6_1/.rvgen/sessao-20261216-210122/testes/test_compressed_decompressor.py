import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_32bit_instruction_passthrough(dut):
    dut.instr_data.value = 0xA5C37E13
    await Timer(1, unit="ns")

    observed = (
        int(dut.instr_canonical.value),
        int(dut.instr_raw.value),
        int(dut.is_compressed.value),
        int(dut.illegal.value),
    )
    expected = (0xA5C37E13, 0xA5C37E13, 0, 0)
    assert observed == expected, f"expected {expected}, observed {observed}"
