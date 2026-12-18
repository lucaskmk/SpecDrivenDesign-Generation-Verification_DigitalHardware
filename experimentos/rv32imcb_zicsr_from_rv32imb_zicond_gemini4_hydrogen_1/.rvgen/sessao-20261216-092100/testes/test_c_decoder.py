import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_c_decoder_smoke(dut):
    """Smoke test: C.ADDI x10, 1 (0x00000505) expands to ADDI x10, x10, 1 (0x00150513)."""
    dut.instr_raw.value = 0x00000505
    await Timer(1, unit="ns")

    observed_instr = int(dut.instr_32.value)
    observed_comp = int(dut.is_compressed.value)
    observed_illegal = int(dut.c_illegal.value)

    assert (observed_instr, observed_comp, observed_illegal) == (0x00150513, 1, 0), (
        f"Expected (instr_32=0x00150513, is_compressed=1, c_illegal=0), "
        f"got (instr_32=0x{observed_instr:08X}, is_compressed={observed_comp}, c_illegal={observed_illegal})"
    )
