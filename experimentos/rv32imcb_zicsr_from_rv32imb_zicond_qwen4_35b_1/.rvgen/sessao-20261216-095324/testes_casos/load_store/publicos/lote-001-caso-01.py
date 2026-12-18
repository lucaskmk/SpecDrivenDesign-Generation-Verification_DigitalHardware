import cocotb
from cocotb.triggers import Timer

# Architectural RV32I STORE opcode encoding presented on the public opcode input.
STORE_OPCODE = 0x23  # "0100011"
# Representative store width selector (SW); held fixed here, not swept, because
# width encoding is a separate focal behavior covered by a later case.
SW_FUNCT3 = 0x2      # "010"


@cocotb.test()
async def test_store_opcode_asserts_data_write(dut):
    """Positive branch of the write-control contract: opcode = STORE drives
    data_write to the asserted level ('1').

    This is a component-level test that drives `load_store` directly through
    its declared public ports; it is not a CPU public-port test. The component
    is purely combinational (no clock, no reset, no state), so after the inputs
    settle the write-control output is observed directly. Only the
    write-control fact is asserted; data_width, data_write_data, data_addr, and
    load_data are deliberately left unchecked because they are the subject of
    distinct later cases.
    """
    # Drive every input port to a known, fixed arbitrary value. opcode selects
    # the architectural STORE class; funct3 is held fixed (not swept) since
    # width encoding is a separate focal behavior.
    dut.rs1_data.value = 0x10000000
    dut.rs2_data.value = 0xA5A55A5A
    dut.imm_i.value = 0x00000004
    dut.imm_s.value = 0x00000008
    dut.opcode.value = STORE_OPCODE
    dut.funct3.value = SW_FUNCT3
    dut.data_read_data.value = 0xDEADBEEF

    # Allow the combinational logic to settle (zero-delay propagation).
    await Timer(1, unit="ns")

    # The single observable fact for this case: data_write is asserted.
    observed = int(dut.data_write.value)
    assert observed == 1, (
        "data_write: expected 1 (asserted level for opcode=0x23 STORE), "
        "observed {} (opcode=0x{:02X}, funct3=0x{:X})".format(
            observed, STORE_OPCODE, SW_FUNCT3)
    )
