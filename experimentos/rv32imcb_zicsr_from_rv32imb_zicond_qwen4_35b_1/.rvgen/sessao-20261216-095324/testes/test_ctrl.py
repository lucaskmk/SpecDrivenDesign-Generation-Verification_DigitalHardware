import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_ecall_decodes_to_sys_op_ecall(dut):
    # Single direct input-to-output relation: the exact ECALL word
    # 0x00000073 (opcode 1110011, funct3 000, funct12 0x000, rs1 = rd = 00000)
    # must drive sys_op = 0x7. ctrl is purely combinational and has no clk or
    # rst port, so driving all three inputs and waiting one settling interval
    # is sufficient; no clock, no reset and no instruction sequence is used.
    dut.instr.value = 0x00000073
    dut.rs1_data.value = 0x00000000
    dut.rs2_data.value = 0xFFFFFFFF

    await Timer(1, unit="ns")

    observed = int(dut.sys_op.value)
    assert observed == 0x7, (
        f"ECALL (instr = 0x00000073) must decode to sys_op = 0x7, "
        f"observed sys_op = 0x{observed:x}"
    )
