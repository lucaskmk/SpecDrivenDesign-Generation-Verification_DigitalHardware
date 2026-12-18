import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_instruction_bit_zero_is_ignored(dut):
    dut.instr.value = 0x00000000
    await Timer(1, unit="ns")

    outputs = (dut.imm_i, dut.imm_s, dut.imm_b, dut.imm_u, dut.imm_j)
    names = ("imm_i", "imm_s", "imm_b", "imm_u", "imm_j")

    for name, signal in zip(names, outputs):
        observed = int(signal.value)
        assert observed == 0x00000000, (
            f"{name}: expected 0x00000000 for instr 0x00000000, "
            f"observed 0x{observed:08X}"
        )

    dut.instr.value = 0x00000001
    await Timer(1, unit="ns")

    for name, signal in zip(names, outputs):
        observed = int(signal.value)
        assert observed == 0x00000000, (
            f"{name}: expected 0x00000000 for instr 0x00000001, "
            f"observed 0x{observed:08X}"
        )
