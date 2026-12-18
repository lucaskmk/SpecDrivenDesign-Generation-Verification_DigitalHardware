import cocotb
from cocotb.triggers import Timer

# Architectural RV32I encodings presented on the public opcode/funct3 inputs.
# STORE class opcode = "0100011" (0x23).  SW uses funct3 = "010" (0x2).
# These are the legal field values the parent decoder forwards to load_store;
# this component does not receive a full instruction word.
STORE_OPCODE = 0x23
SW_FUNCT3 = 0x2


@cocotb.test()
async def test_store_uses_imm_s_for_address(dut):
    """Focal behavior: when opcode selects the STORE class, data_addr is the
    full 32-bit modular sum rs1_data + imm_s (low bits left unmasked), and is
    distinct from the LOAD-side sum rs1_data + imm_i.

    This is a component-level observation of load_store driven directly at its
    public ports; it is not a CPU public-port test.  The component is purely
    combinational (no clock, no reset, no state), so every input is driven to a
    known value before outputs are sampled after a short settling delay.
    """
    # Drive every input port to a known value.
    # The three address operands are mutually distinct so that selecting the
    # wrong immediate cannot pass:
    #   rs1_data = 0x00000006
    #   imm_i    = 0x00000004  -> LOAD-side sum  = 0x0000000A
    #   imm_s    = 0x00000003  -> STORE-side sum = 0x00000009
    # The expected STORE address 0x00000009 has non-zero low bits, so a unit
    # that incorrectly masked data_addr(1:0) would produce 0x00000008 instead.
    dut.rs1_data.value = 0x00000006
    dut.rs2_data.value = 0x00000000
    dut.imm_i.value = 0x00000004
    dut.imm_s.value = 0x00000003
    dut.opcode.value = STORE_OPCODE
    dut.funct3.value = SW_FUNCT3
    dut.data_read_data.value = 0x00000000

    # Allow the combinational logic to settle.
    await Timer(1, unit="ns")

    expected = 0x00000009  # rs1_data + imm_s = 0x00000006 + 0x00000003
    observed = int(dut.data_addr.value)
    assert observed == expected, (
        "data_addr: expected 0x00000009 (rs1_data=0x00000006 + imm_s=0x00000003 "
        "for opcode=0x23 STORE), observed 0x{:08X}".format(observed)
    )

    # Confirm the observed address is distinct from the LOAD-side sum, which
    # would be 0x0000000A if imm_i were mistakenly selected for the STORE class.
    load_side_sum = 0x0000000A
    assert observed != load_side_sum, (
        "data_addr must not equal the LOAD-side sum 0x{:08X} (imm_i path); "
        "observed 0x{:08X}".format(load_side_sum, observed)
    )
