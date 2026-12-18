import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_pc_seq(dut):
    # Drive every input to a known value.
    dut.pc.value = 0x00001000
    dut.imm_i.value = 0x00000000
    dut.imm_b.value = 0x00000000
    dut.imm_j.value = 0x00000000
    dut.rs1_data.value = 0x00000000
    dut.pc_src.value = 0x0
    dut.is_compr.value = 0
    dut.trap.value = 0
    dut.trap_vec.value = 0x00000000
    dut.mepc.value = 0x00000000
    dut.mret.value = 0

    # Allow the combinational logic to settle.
    await Timer(1, unit="ns")

    # pc_seq (renamed from pc_plus4) is the sequential next address:
    # pc + 4 for a 32-bit instruction (is_compr = 0), independent of
    # pc_src, immediates, trap and mret.
    assert int(dut.pc_seq.value) == 0x00001004, (
        f"expected pc_seq = 0x00001004, observed 0x{int(dut.pc_seq.value):08X}"
    )

    # With is_compr = 1 the sequential address is pc + 2 (IALIGN = 16).
    dut.is_compr.value = 1
    await Timer(1, unit="ns")

    assert int(dut.pc_seq.value) == 0x00001002, (
        f"expected pc_seq = 0x00001002 for compressed instruction, "
        f"observed 0x{int(dut.pc_seq.value):08X}"
    )
