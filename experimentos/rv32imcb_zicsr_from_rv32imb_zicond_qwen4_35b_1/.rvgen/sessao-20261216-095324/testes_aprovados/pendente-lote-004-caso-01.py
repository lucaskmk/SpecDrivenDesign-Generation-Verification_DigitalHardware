import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_load_effective_address_on_data_addr(dut):
    """
    Witness load-class effective-address routing onto the public data_addr port.

    A single legal word-aligned load instruction is placed at the reset vector
    after asynchronous reset deassertion. The base register reads its reset value
    zero, so the effective address equals the load's immediate operand exactly:
    the full 32-bit effective address, with the low bits neither masked nor
    truncated. The instruction is observed within its own cycle; no
    program-counter commit, no second instruction, and no prior architectural
    state are required.

    Support path (not counted as new coverage): asynchronous reset assertion and
    deassertion at the reset vector, presentation of the load word at the reset
    vector, and settling of the combinational datapath inside the load's own
    cycle.

    Guard (not counted as new coverage): data_write stays 0 during the load
    cycle, confirming the presented word is treated as a load rather than a
    store.
    """
    # Drive all inputs to known values before asserting reset.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000

    # Allow asynchronous reset to take effect (no clock edge required).
    await Timer(1, unit="ns")

    # Support witness: reset forces instr_addr to the reset vector and
    # data_write to 0. This path is already witnessed by passing reset cases
    # and is not counted as newly covered behavior.
    observed_instr_addr_reset = int(dut.instr_addr.value)
    assert observed_instr_addr_reset == 0x00000000, (
        f"Expected instr_addr = 0x00000000 during reset, "
        f"observed 0x{observed_instr_addr_reset:08X}"
    )

    observed_data_write_reset = int(dut.data_write.value)
    assert observed_data_write_reset == 0, (
        f"Expected data_write = 0 during reset, "
        f"observed {observed_data_write_reset}"
    )

    # Deassert reset. The fetch address remains at the reset vector and the
    # combinational datapath becomes live. No clock edge is applied.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Assemble a single legal word-aligned load instruction with a nonzero
    # word-aligned immediate. The base register is x0, which reads 0x00000000
    # after reset, so the effective address is determined solely by the
    # immediate operand.
    #
    # Instruction: lw x5, 0x100(x0)
    #   - opcode 0000011 (LOAD), funct3 010 (word)
    #   - rs1 = x0 (base, reads 0 after reset)
    #   - imm = 0x00000100 (nonzero, word-aligned)
    #   - rd  = x5 (destination; not observed here)
    #
    # I-type encoding: imm[11:0] | rs1 | funct3 | rd | opcode
    #   = 0x100 << 20 | 0 << 15 | 0x2 << 12 | 0x5 << 7 | 0x3
    #   = 0x10000000 | 0x00000000 | 0x00002000 | 0x00000280 | 0x00000003
    #   = 0x10002283
    #
    # Effective address = rs1 + imm = 0x00000000 + 0x00000100 = 0x00000100.
    instr_word = 0x10002283

    # Present the load word at the reset vector. The CPU reads instr_data
    # combinationally, so the entire datapath (decode, immediate generation,
    # ALU address computation, load_store address forwarding) settles within
    # this same cycle without any clock edge or PC commit.
    dut.instr_data.value = instr_word

    # Allow the combinational datapath to settle inside the load's own cycle.
    await Timer(1, unit="ns")

    # Focal observation: data_addr must equal the load's immediate operand
    # exactly. Because the base register (x0) contributes its reset value zero,
    # the full 32-bit effective address is 0x00000100 with no low-bit masking
    # and no truncation. This is the new factor: load-class effective-address
    # routing onto the public data_addr port.
    observed_data_addr = int(dut.data_addr.value)
    expected_data_addr = 0x00000100

    assert observed_data_addr == expected_data_addr, (
        f"Expected data_addr = 0x{expected_data_addr:08X} "
        f"(load immediate with zero base register), "
        f"observed 0x{observed_data_addr:08X}"
    )

    # Guard: data_write must remain 0 for a load instruction. This confirms the
    # presented word is treated as a load rather than a store. This guard is
    # not counted as new coverage of the load-exclusivity claim.
    observed_data_write_load = int(dut.data_write.value)
    assert observed_data_write_load == 0, (
        f"Expected data_write = 0 for load instruction, "
        f"observed {observed_data_write_load}"
    )
