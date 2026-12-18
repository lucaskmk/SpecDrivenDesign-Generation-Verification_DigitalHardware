import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_rvc_decompressor_smoke(dut):
    """Smoke test for C.ADDI x10, 1 (0x0505) expansion to ADDI x10, x10, 1 (0x00150513)."""
    dut.instr_raw.value = 0x00000505
    await Timer(1, unit="ns")

    obs_instr_32 = int(dut.instr_32.value)
    obs_is_compressed = int(dut.is_compressed.value)
    obs_illegal_c = int(dut.illegal_c.value)

    assert (obs_instr_32, obs_is_compressed, obs_illegal_c) == (0x00150513, 1, 0), (
        f"Expected (instr_32=0x00150513, is_compressed=1, illegal_c=0), "
        f"got (instr_32=0x{obs_instr_32:08X}, is_compressed={obs_is_compressed}, illegal_c={obs_illegal_c})"
    )
