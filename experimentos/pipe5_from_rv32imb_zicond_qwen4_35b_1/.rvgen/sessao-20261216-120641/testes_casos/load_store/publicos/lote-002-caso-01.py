import cocotb
from cocotb.triggers import Timer

# Architectural RV32I encodings presented on the public opcode input.
LOAD_OPCODE = 0x03   # "0000011"
LW_FUNCT3 = 0x2      # "010"


@cocotb.test()
async def test_load_never_asserts_data_write(dut):
    """Verify that data_write is de-asserted ('0') when opcode is in the LOAD class.

    The component is purely combinational (no clock, no reset, no state), so the
    outputs settle after a short simulation delay. A stuck-asserted write control
    or one that floats high for loads would fail this test.
    """
    # Drive every input port to a known value.
    # Base register operand: nonzero in-range value.
    # Load immediate: small nonnegative offset.
    # Store immediate: different value so candidate sums differ.
    # Memory read word: pattern with MSB set.
    dut.rs1_data.value = 0x10000000
    dut.rs2_data.value = 0x00000000
    dut.imm_i.value = 0x00000004
    dut.imm_s.value = 0x00000008
    dut.opcode.value = LOAD_OPCODE
    dut.funct3.value = LW_FUNCT3
    dut.data_read_data.value = 0x80000000

    # Allow the combinational logic to settle.
    await Timer(1, unit="ns")

    # Single focal observation: data_write must be de-asserted for LOAD class.
    observed = int(dut.data_write.value)
    assert observed == 0, (
        "data_write: expected 0 (de-asserted for opcode=0x03 LOAD class), "
        "observed {}".format(observed)
    )
