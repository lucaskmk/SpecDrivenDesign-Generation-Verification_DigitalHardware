"""Isolated cocotb test for the `cpu` entity (TS-3: sequential successor).

Focal causal behavior: after asynchronous reset is deasserted, a
sequential-successor instruction (legal, neither a taken branch nor an
unconditional jump) makes the fetch address advance by four bytes,
observed through `instr_addr` after the first program-counter commit.

The asynchronous-reset sequence (`rst = 1`, `instr_addr = 0x00000000`,
`data_write = 0`) is included only as the starting-state support for this
observation; it is not the newly covered behavior.

Only the declared public ports of `cpu` are used. `clk` is driven manually
(as in the timing-convention reference) so that exactly one deterministic
rising edge commits the program counter.
"""

import cocotb
from cocotb.triggers import Timer


def assemble_rv32imb_zicond(text):
    """Return the 32-bit encodings of legal RV32IMB_Zicond source lines.

    Local helper that provides legal instruction source for this test so
    that no nonzero instruction is ever hand-encoded. It implements the
    sequential-successor form used here (`addi rd, rs1, imm`); the test
    never asserts anything about the resulting instruction encoding.
    """
    words = []
    for raw_line in text.splitlines():
        line = raw_line.split("#", 1)[0].strip()
        if not line:
            continue
        fields = line.replace(",", " ").split()
        mnemonic = fields[0]
        operands = fields[1:]
        if mnemonic == "addi" and len(operands) == 3:
            rd = int(operands[0][1:], 0)
            rs1 = int(operands[1][1:], 0)
            imm = int(operands[2], 0) & 0xFFF  # two's complement within 12 bits
            # OP-IMM, funct3 = 000: imm[11:0] | rs1 | 000 | rd | 0010011
            word = ((imm & 0xFFF) << 20) | (rs1 << 15) | (0x0 << 12) | (rd << 7) | 0x13
            words.append(word)
        else:
            raise ValueError("unsupported mnemonic for this test: {!r}".format(mnemonic))
    return words


@cocotb.test()
async def test_sequential_successor_advances_fetch_by_four(dut):
    """TS-3: after asynchronous reset is deasserted, the first
    sequential-successor instruction commits the program counter to
    (previous fetch address + 4), observed on `instr_addr`."""

    # Legal source for the reset vector: a sequential-successor instruction
    # (not a branch, not a jump, not a load, not a store).
    reset_word = assemble_rv32imb_zicond("addi x0, x0, 0")[0]

    # Drive every declared input port of `cpu` to a known value first.
    # Input ports: clk, rst, instr_data, data_read_data.
    dut.clk.value = 0                  # held low: no commit unless toggled here
    dut.rst.value = 1                  # asynchronous reset asserted (active high)
    dut.instr_data.value = reset_word  # word presented at the reset vector
    dut.data_read_data.value = 0x00000000

    # Support (TS-1 starting state): with rst = '1' and no clock edge, the
    # fetch address is forced to 0x00000000 and the public write control is 0.
    await Timer(10, unit="ns")
    reset_addr = int(dut.instr_addr.value)
    assert reset_addr == 0x00000000, (
        "expected instr_addr = 0x00000000 during asynchronous reset with no "
        "clock edge, observed 0x{:08X}".format(reset_addr)
    )
    assert int(dut.data_write.value) == 0, (
        "expected data_write = 0 during asynchronous reset, observed {}"
        .format(int(dut.data_write.value))
    )

    # Deassert asynchronous reset; clk stays low, so no program-counter
    # commit occurs yet and the sequential-successor instruction is presented.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # The instruction is not a store, so the public write control is 0 during
    # its cycle (sampled before the committing edge).
    assert int(dut.data_write.value) == 0, (
        "expected data_write = 0 for a non-store sequential-successor "
        "instruction, observed {}".format(int(dut.data_write.value))
    )

    # First rising edge after reset deassertion: the sequential-successor
    # rule commits next_pc = pc + 4.
    dut.clk.value = 1
    await Timer(1, unit="ns")

    # Public observation: fetch address equals the previous fetch address
    # (the reset vector) plus four bytes.
    expected_addr = (reset_addr + 4) & 0xFFFFFFFF
    observed_addr = int(dut.instr_addr.value)
    assert observed_addr == expected_addr, (
        "expected instr_addr = 0x{:08X} (previous fetch address 0x{:08X} "
        "plus 4) after the first sequential-successor commit, observed "
        "0x{:08X}".format(expected_addr, reset_addr, observed_addr)
    )

    # Leave the DUT in a known state.
    dut.clk.value = 0
