import cocotb
from cocotb.triggers import Timer


def assemble_rv32imb_zicond(mnemonic, rs1=0, rs2=0, imm=0):
    """Assemble a single RV32IMB_Zicond instruction.

    Local helper for this standalone test module. Supports the three legal
    store instructions (SB, SH, SW) required by the reset-qualification
    sub-case. Uses the S-type encoding layout defined in the ISA reference.
    """
    store_funct3 = {"sb": 0b000, "sh": 0b001, "sw": 0b010}
    if mnemonic not in store_funct3:
        raise ValueError("Unsupported mnemonic for this test: {}".format(mnemonic))

    funct3 = store_funct3[mnemonic]
    opcode = 0b0100011  # STORE opcode (0x23)

    # S-type immediate split: imm[11:5] -> bits [31:25], imm[4:0] -> bits [11:7]
    imm_11_5 = (imm >> 5) & 0x7F
    imm_4_0 = imm & 0x1F

    # S-type layout: imm[11:5] | rs2 | rs1 | funct3 | imm[4:0] | opcode
    instr = (
        (imm_11_5 << 25)
        | (rs2 << 20)
        | (rs1 << 15)
        | (funct3 << 12)
        | (imm_4_0 << 7)
        | opcode
    )

    return instr & 0xFFFFFFFF


@cocotb.test()
async def test_reset_qualifies_data_write_for_store_at_reset_vector(dut):
    """TS-1 reset-qualification sub-case: with rst asserted and no clock edge,
    the public data_write must read '0' even when a legal store instruction
    (SB, SH, or SW) is presented at the reset vector.

    Focal witness: data_write = '0' during reset with a store word at address 0.
    Support witness: instr_addr = 0x00000000 during reset (already witnessed by
    the passing suite; not counted as new coverage).
    """

    # Drive every declared input port to a known value before first observation.
    # clk is held low: no clock edge is applied (asynchronous reset needs no edge).
    dut.clk.value = 0
    dut.rst.value = 1  # asynchronous reset asserted (active high)
    dut.data_read_data.value = 0x00000000

    # Test each legal store instruction at the reset vector.
    # Distinct register and immediate values ensure distinct encodings.
    store_cases = [
        ("sb", 1, 2, 0x004),  # sb x2, 4(x1)
        ("sh", 3, 4, 0x008),  # sh x4, 8(x3)
        ("sw", 5, 6, 0x010),  # sw x6, 16(x5)
    ]

    for mnemonic, rs1, rs2, imm in store_cases:
        # Present the legal store instruction at the reset vector.
        instr = assemble_rv32imb_zicond(mnemonic, rs1=rs1, rs2=rs2, imm=imm)
        dut.instr_data.value = instr

        # Allow combinational logic to settle; no clock edge is required.
        await Timer(10, unit="ns")

        # Support witness: instr_addr reads the reset vector during reset.
        # Already witnessed by the passing suite; not counted as new coverage.
        assert int(dut.instr_addr.value) == 0x00000000, (
            "expected instr_addr = 0x00000000 during asynchronous reset, "
            "observed 0x{:08X}".format(int(dut.instr_addr.value))
        )

        # Focal witness: data_write must be '0' despite the store instruction,
        # because the public write control is qualified by (NOT rst).
        assert int(dut.data_write.value) == 0, (
            "expected data_write = 0 during reset with {} at reset vector, "
            "observed data_write = {}".format(mnemonic.upper(), int(dut.data_write.value))
        )
