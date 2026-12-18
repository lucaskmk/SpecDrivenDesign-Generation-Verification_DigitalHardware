import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_reserved_compressed_encoding_illegal_nop_expansion(dut):
    # Focal behavior (strategy E5): when the 16-bit fetch word is a reserved
    # compressed encoding, the illegal output must be asserted and instr32
    # must be driven with the benign NOP expansion addi x0, x0, 0
    # (0x00000013), rather than a pass-through or a different canonical form.
    #
    # Stimulus: the all-zero fetch word, the simplest instance of a reserved
    # compressed encoding (quadrant 0, funct3 = 000, nzuimm = 0). This is not
    # a legal RV32I instruction input, so no assembler is required; the
    # expected instr32 is the constant benign-NOP expansion fixed by the
    # component contract.
    #
    # c_expand is purely combinational: it has no clock, no reset and no
    # state. Initialization consists of driving the single input port to a
    # fully defined value; the outputs are then sampled after settling.
    stimulus = 0x00000000
    dut.instr_fetch.value = stimulus
    await Timer(1, unit="ns")

    observed_illegal = int(dut.illegal.value)
    observed_is_compr = int(dut.is_compr.value)
    observed_instr32 = int(dut.instr32.value)

    # Fact 1: the reserved-compressed-encoding predicate is asserted.
    assert observed_illegal == 1, (
        f"instr_fetch = 0x{stimulus:08x}: expected illegal = 1 "
        f"(reserved compressed encoding); observed illegal = {observed_illegal}"
    )

    # Fact 2: the word is still classified as a 16-bit instruction.
    assert observed_is_compr == 1, (
        f"instr_fetch = 0x{stimulus:08x}: expected is_compr = 1 "
        f"(16-bit fetch class); observed is_compr = {observed_is_compr}"
    )

    # Fact 3: instr32 carries the benign NOP expansion addi x0, x0, 0.
    expected_instr32 = 0x00000013  # addi x0, x0, 0
    assert observed_instr32 == expected_instr32, (
        f"instr_fetch = 0x{stimulus:08x}: expected instr32 = "
        f"0x{expected_instr32:08x} (addi x0, x0, 0); observed instr32 = "
        f"0x{observed_instr32:08x}"
    )
