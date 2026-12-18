import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_32bit_instruction_passthrough(dut):
    value = 0x1234567B
    dut.instr_data.value = value
    await Timer(1, unit="ns")

    assert (
        int(dut.instr.value),
        int(dut.is_compressed.value),
        int(dut.illegal.value),
    ) == (value, 0, 0), "Expected 32-bit pass-through with is_compressed=0 and illegal=0"
