import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_imm_gen_i_type_sign_extension(dut):
    """I-type immediate 0xFFF (instr[31:20] all ones) sign-extends to 0xFFFFFFFF."""
    # Drive every input to a known value before reading the output.
    dut.instr.value = 0xFFF00000
    dut.imm_sel.value = 0x0  # "000" selects I-type

    # Purely combinational DUT: wait a short delay, no clock edge.
    await Timer(1, unit="ns")

    observed = int(dut.imm.value)
    assert observed == 0xFFFFFFFF, (
        f"I-type sign extension: expected 0xFFFFFFFF, got {hex(observed)}"
    )
