import cocotb
from cocotb.triggers import Timer

# Architectural RV32I STORE opcode presented on the public opcode input.
STORE_OPCODE = 0x23  # "0100011"
# Fixed store-size selector for this case: SW ("010"). opcode and funct3 are
# held constant for the whole sweep; only rs2_data varies.
SW_FUNCT3 = 0x2      # "010"


@cocotb.test()
async def test_store_write_data_passthrough(dut):
    """Store write-data passthrough: for opcode = STORE, data_write_data is a
    bit-for-bit copy of rs2_data across the full 32-bit width, independent of
    the store-size selector. The unit performs no truncation and no high-bit
    clearing.

    The component is purely combinational (no clock, no reset, no state), so
    the outputs settle after a short simulation delay. The STORE class and a
    single fixed size selector are held; the rs2_data operand is swept across
    patterns that would expose truncation or high-bit zeroing (all-zero,
    all-one, and mixed-bit patterns).
    """
    # Drive every input port to a known value. opcode and funct3 stay fixed
    # for the whole sweep; only rs2_data changes.
    dut.rs1_data.value = 0x10000000
    dut.rs2_data.value = 0x00000000
    dut.imm_i.value = 0x00000004
    dut.imm_s.value = 0x00000008
    dut.opcode.value = STORE_OPCODE
    dut.funct3.value = SW_FUNCT3
    dut.data_read_data.value = 0xDEADBEEF

    # Patterns chosen to expose truncation or high-bit zeroing:
    # all-zero, all-one, and mixed-bit patterns.
    patterns = (
        0x00000000,
        0xFFFFFFFF,
        0xA5A55A5A,
        0xDEADBEEF,
    )

    for rs2 in patterns:
        dut.rs2_data.value = rs2

        # Allow the combinational logic to settle.
        await Timer(1, unit="ns")

        observed = int(dut.data_write_data.value)
        assert observed == rs2, (
            "data_write_data: expected 0x{:08X} (bit-for-bit copy of "
            "rs2_data=0x{:08X} for opcode=0x23 STORE with fixed size "
            "selector, no truncation, no high-bit clearing), observed "
            "0x{:08X}".format(rs2, rs2, observed)
        )
