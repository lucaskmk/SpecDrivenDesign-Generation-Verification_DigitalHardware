import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_addi_requests_register_write(dut):
    """Smoke test: one direct combinational input-to-output relation.

    The entity `ctrl` is purely combinational (no clock, no reset). Driving the
    single input `instr` with the word 0x00000013 (`addi x0, x0, 0`: opcode
    0010011, funct3 000) must assert `reg_write`, because an OP-IMM class
    instruction commits a value to `rd` (here rd = 00000, which must NOT
    suppress the enable).
    """
    # Drive every input of the DUT to a known value before reading anything.
    dut.instr.value = 0x00000013

    # No clock exists, so the outputs settle within the same time step;
    # wait one delta/short delay before sampling.
    await Timer(1, unit="ns")

    expected = 1
    observed = int(dut.reg_write.value)
    assert observed == expected, (
        "instr = 0x00000013 (addi) must request a register write: "
        f"expected reg_write = 1, observed {observed}"
    )
