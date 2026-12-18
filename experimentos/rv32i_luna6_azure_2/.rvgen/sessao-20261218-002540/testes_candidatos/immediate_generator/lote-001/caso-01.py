import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_all_zero_instruction_produces_zero_immediates(dut):
    dut.instr.value = 0x00000000
    await Timer(1, unit="ns")

    for port_name in ("imm_i", "imm_s", "imm_b", "imm_u", "imm_j"):
        observed = int(getattr(dut, port_name).value)
        assert observed == 0x00000000, (
            f"expected {port_name}=0x00000000, observed 0x{observed:08X}"
        )
