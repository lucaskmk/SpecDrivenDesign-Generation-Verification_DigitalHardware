import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_decoder_addi_imm(dut):
    """Smoke test: ADDI x1, x2, -1 (0xFFF10093) yields the sign-extended I immediate."""
    # The only input port of the entity is `instr`; drive it to a known value.
    dut.instr.value = 0xFFF10093

    # Purely combinational: wait a non-zero simulation time before sampling.
    await Timer(1, unit="ns")

    observed = int(dut.imm.value)
    expected = 0xFFFFFFFF
    assert observed == expected, (
        f"imm for instr 0xFFF10093: expected 0x{expected:08X}, observed 0x{observed:08X}"
    )
