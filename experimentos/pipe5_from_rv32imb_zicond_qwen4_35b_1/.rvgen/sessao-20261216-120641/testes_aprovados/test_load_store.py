import cocotb
from cocotb.triggers import Timer

# Architectural RV32I encodings presented on the public opcode input.
LOAD_OPCODE = 0x03   # "0000011"
LW_FUNCT3 = 0x2      # "010"


@cocotb.test()
async def test_load_effective_address(dut):
    """Smoke test: with opcode = LOAD, data_addr = rs1_data + imm_i (modulo 2^32).

    The component is purely combinational (no clock, no reset, no state), so the
    outputs settle after a short simulation delay. imm_i and imm_s are driven to
    distinct values so that selecting the wrong immediate cannot pass.
    """
    # Drive every input port to a known value.
    dut.rs1_data.value = 0x10000000
    dut.rs2_data.value = 0x00000000
    dut.imm_i.value = 0x00000004
    dut.imm_s.value = 0x00000008
    dut.opcode.value = LOAD_OPCODE
    dut.funct3.value = LW_FUNCT3
    dut.data_read_data.value = 0xDEADBEEF

    # Allow the combinational logic to settle.
    await Timer(1, unit="ns")

    expected = 0x10000004
    observed = int(dut.data_addr.value)
    assert observed == expected, (
        "data_addr: expected 0x10000004 (rs1_data=0x10000000 + imm_i=0x00000004 "
        "for opcode=0x03 LOAD), observed 0x{:08X}".format(observed)
    )
