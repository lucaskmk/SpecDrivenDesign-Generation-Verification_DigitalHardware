import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def smoke_imm_gen_i_type(dut):
    # Drive the only input, instr, to a known value: bit 31 set, bits 30:20 = 0x800.
    dut.instr.value = 0x80000000
    await Timer(1, unit="ns")
    # One direct public input-to-output relation: I-type immediate sign-extended to 32 bits.
    assert int(dut.imm_i.value) == 0xFFFFF800, (
        f"imm_i expected 0xFFFFF800, observed 0x{int(dut.imm_i.value):08X}"
    )
