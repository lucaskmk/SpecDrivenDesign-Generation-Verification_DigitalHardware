import cocotb
import cocotb.triggers

@cocotb.test()
async def smoke_control_lui(dut):
    # Drive the only input port, instr, to a known LUI encoding (rd=1, imm=0x12345).
    # Mask to the declared 32-bit instruction width.
    dut.instr.value = 0x123450B7 & 0xFFFFFFFF
    await cocotb.triggers.Timer(1, unit="ns")
    # LUI must assert reg_write
    assert int(dut.reg_write.value) == 1, f"reg_write expected 1, got {dut.reg_write.value}"
