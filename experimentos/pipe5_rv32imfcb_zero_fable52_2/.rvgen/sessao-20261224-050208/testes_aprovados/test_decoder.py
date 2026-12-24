import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_decoder_addi_imm(dut):
    """Smoke test: ADDI x1, x2, -1 (0xFFF10093) yields I-type imm = 0xFFFFFFFF."""
    dut.instr.value = 0xFFF10093
    dut.c_illegal.value = 0
    dut.frm.value = 0x0
    dut.fs_off.value = 0

    await Timer(1, unit="ns")

    observed = int(dut.imm.value)
    assert observed == 0xFFFFFFFF, (
        f"imm mismatch for ADDI x1,x2,-1: expected 0xFFFFFFFF, "
        f"observed 0x{observed:08X}"
    )
