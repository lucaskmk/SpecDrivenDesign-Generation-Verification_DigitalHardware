import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def link_compressed_direct_jump(dut):
    """link equals pc + 2 for a 16-bit direct unconditional jump."""
    pc = 0x00001000
    compressed_length = 2

    # Drive every input; only is_compressed differs from the 32-bit link witness.
    dut.is_branch.value = 0
    dut.is_jal.value = 1
    dut.is_jalr.value = 0
    dut.funct3.value = 0x0
    dut.pc.value = pc
    dut.imm.value = 0x00000010
    dut.rs1_val.value = 0x00000000
    dut.rs2_val.value = 0x00000000
    dut.is_compressed.value = 1

    # The unit is combinational: a short settling time is enough.
    await Timer(1, unit="ns")

    expected = pc + compressed_length
    observed = int(dut.link.value)
    assert observed == expected, (
        f"link: expected 0x{expected:08X}, got 0x{observed:08X} "
        f"(pc=0x{pc:08X}, is_jal=1, is_compressed=1)"
    )
