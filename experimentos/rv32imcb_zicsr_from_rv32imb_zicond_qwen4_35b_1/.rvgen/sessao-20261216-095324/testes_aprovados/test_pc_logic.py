import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_sequential_path_next_pc_follows_pc_seq(dut):
    """Smoke test: trap='0', mret='0', pc_src="00" -> next_pc equals pc_seq."""

    # Drive every declared input port to a known value. The operands on the
    # non-selected paths are deliberately hostile: with pc_src="00" they must
    # not influence next_pc.
    dut.pc.value = 0x00001000
    dut.imm_i.value = 0x00000001
    dut.imm_b.value = 0xDEADBEEF
    dut.imm_j.value = 0x12345678
    dut.rs1_data.value = 0xA5A5A5A5
    dut.pc_src.value = 0x0          # "00" = sequential / not taken
    dut.is_compr.value = 0          # 32-bit instruction -> pc + 4
    dut.trap.value = 0
    dut.trap_vec.value = 0xFFFFFFFF
    dut.mepc.value = 0xA5A5A5A5
    dut.mret.value = 0

    # pc_logic is purely combinational (no clk, no rst): let the outputs settle.
    await Timer(1, unit="ns")

    expected = 0x00001004  # pc + 4 for a 32-bit instruction
    assert int(dut.next_pc.value) == int(dut.pc_seq.value) == expected, (
        "expected next_pc == pc_seq == 0x%08X, observed next_pc=0x%08X, "
        "pc_seq=0x%08X"
        % (expected, int(dut.next_pc.value), int(dut.pc_seq.value))
    )
