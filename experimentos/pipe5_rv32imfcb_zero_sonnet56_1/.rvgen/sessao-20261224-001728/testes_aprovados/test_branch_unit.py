import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def smoke_link_uncompressed(dut):
    """link equals pc + 4 for a 32-bit instruction."""
    dut.is_branch.value = 0
    dut.is_jal.value = 1
    dut.is_jalr.value = 0
    dut.funct3.value = 0x0
    dut.pc.value = 0x00001000
    dut.imm.value = 0x00000010
    dut.rs1_val.value = 0x00000000
    dut.rs2_val.value = 0x00000000
    dut.is_compressed.value = 0

    await Timer(1, unit="ns")

    observed = int(dut.link.value)
    assert observed == 0x00001004, f"link: expected 0x00001004, got 0x{observed:08X}"
