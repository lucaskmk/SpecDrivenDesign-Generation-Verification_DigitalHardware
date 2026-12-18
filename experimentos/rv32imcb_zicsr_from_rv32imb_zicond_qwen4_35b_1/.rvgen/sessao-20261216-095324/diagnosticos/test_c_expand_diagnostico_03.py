import cocotb
from cocotb.triggers import Timer

@cocotb.test()
async def test_c_addi_x8_zero(dut):
    """Drive ci=0x0401 (C.ADDI x8, 0) and verify the canonical 32-bit expansion."""
    # Initialize the only input port with the target compressed encoding.
    # ci=0x0401: quadrant 1, funct3=000, ci(12)=0, ci(11:7)=01000 (x8), ci(6:2)=00000.
    # Normative expansion: addi x8, x8, 0 = 0x00040413.
    dut.instr_fetch.value = 0x00000401
    # c_expand is purely combinational; wait for settling (no clock port exists).
    await Timer(1, unit="ns")

    exp_instr32  = 0x00040413
    exp_is_compr = 1
    exp_illegal  = 0

    obs_instr32  = int(dut.instr32.value)
    obs_is_compr = int(dut.is_compr.value)
    obs_illegal  = int(dut.illegal.value)

    assert (obs_instr32, obs_is_compr, obs_illegal) == (exp_instr32, exp_is_compr, exp_illegal), \
        f"ci=0x00000401 (C.ADDI x8, 0): " \
        f"expected instr32=0x{exp_instr32:08X} is_compr={exp_is_compr} illegal={exp_illegal}, " \
        f"observed instr32=0x{obs_instr32:08X} is_compr={obs_is_compr} illegal={obs_illegal}"
