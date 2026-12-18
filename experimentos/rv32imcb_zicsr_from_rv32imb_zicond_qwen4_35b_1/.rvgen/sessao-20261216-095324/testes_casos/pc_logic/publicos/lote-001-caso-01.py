import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_compressed_sequential_step(dut):
    """Class A2: is_compr='1' selects pc+2 for pc_seq; sequential route next_pc equals pc_seq."""

    # Distinguishing input set S2 with is_compr='1'.
    # Selector at sequential code ("00"), all override inputs inactive.
    # Operands on non-selected paths carry values from the distinguishing set
    # so that any leakage onto the sequential route would be detectable.
    dut.pc.value = 0x00001000
    dut.imm_i.value = 0x00000030
    dut.imm_b.value = 0x00000020
    dut.imm_j.value = 0x00000010
    dut.rs1_data.value = 0x00002000
    dut.pc_src.value = 0x0          # "00" = sequential / not taken
    dut.is_compr.value = 1          # 16-bit compressed instruction -> pc + 2
    dut.trap.value = 0
    dut.trap_vec.value = 0x00003000
    dut.mepc.value = 0x00004000
    dut.mret.value = 0

    # pc_logic is purely combinational (no clk, no rst): let the outputs settle.
    await Timer(1, unit="ns")

    expected_pc_seq = 0x00001002   # pc + 2 for a 16-bit compressed instruction
    expected_next_pc = 0x00001002  # sequential route: next_pc == pc_seq

    observed_pc_seq = int(dut.pc_seq.value)
    observed_next_pc = int(dut.next_pc.value)

    # Focal observation: pc_seq must equal pc + 2 when is_compr = '1'.
    assert observed_pc_seq == expected_pc_seq, (
        "expected pc_seq == 0x%08X, observed 0x%08X"
        % (expected_pc_seq, observed_pc_seq)
    )

    # Support observation: on the sequential route next_pc equals pc_seq.
    assert observed_next_pc == expected_next_pc, (
        "expected next_pc == 0x%08X, observed 0x%08X"
        % (expected_next_pc, observed_next_pc)
    )
    assert observed_next_pc == observed_pc_seq, (
        "expected next_pc == pc_seq == 0x%08X, observed next_pc=0x%08X, "
        "pc_seq=0x%08X"
        % (expected_pc_seq, observed_next_pc, observed_pc_seq)
    )
