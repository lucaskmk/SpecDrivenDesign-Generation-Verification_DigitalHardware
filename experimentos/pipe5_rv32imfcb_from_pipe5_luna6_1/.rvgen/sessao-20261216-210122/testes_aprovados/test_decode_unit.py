import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def smoke_load_decode(dut):
    instr = ((0xFFF << 20) | (5 << 15) | (2 << 12) | (3 << 7) | 0x03) & 0xFFFFFFFF
    dut.instr.value = instr
    dut.valid.value = 1

    await Timer(1, unit="ns")

    assert (
        int(dut.rs1_addr.value),
        int(dut.rs2_addr.value),
        int(dut.rd_addr.value),
        int(dut.imm_i.value),
        int(dut.imm_s.value),
        int(dut.uses_x_rs1.value),
        int(dut.uses_x_rs2.value),
        int(dut.is_load.value),
    ) == (5, 31, 3, 0xFFFFFFFF, 0xFFFFFFE3, 1, 0, 1), (
        "Expected LW decode (rs1=5, rs2=31, rd=3, imm_i=0xFFFFFFFF, "
        "imm_s=0xFFFFFFE3, uses_x_rs1=1, uses_x_rs2=0, is_load=1)"
    )
