import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


def encode_jal(rd, offset):
    """Encode a RV32 JAL instruction (opcode 0x6F) with a byte offset.

    J-type layout: imm[20|10:1|11|19:12] | rd | opcode(1101111)
    imm[0] is always 0, so offsets must be even.
    """
    instr = 0x6F                      # opcode = 1101111
    instr |= (rd & 0x1F) << 7         # rd = instr[11:7]
    instr |= ((offset >> 20) & 0x1) << 31      # imm[20]   -> instr[31]
    instr |= ((offset >> 1) & 0x3FF) << 21     # imm[10:1] -> instr[30:21]
    instr |= ((offset >> 11) & 0x1) << 20      # imm[11]   -> instr[20]
    instr |= ((offset >> 12) & 0xFF) << 12     # imm[19:12]-> instr[19:12]
    return instr & 0xFFFFFFFF


@cocotb.test()
async def test_halt_loop_pc_unchanged(dut):
    """TS-6 Halt loop: jal x0, 0 at the reset vector commits next_pc = pc,
    so instr_addr remains constant at 0x00000000 across successive rising
    edges after reset deassertion."""

    # Start a single clock for the DUT
    clk = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clk.start())

    # Assemble the halt-loop instruction inline (no external assembler module).
    # The label 'halt' resolves to address 0x00000000 (the reset vector),
    # so 'jal x0, halt' encodes a jump to offset 0 from the current PC.
    # rd = x0, offset = 0 -> the word 0x0000006F.
    halt_word = encode_jal(0, 0)
    assert halt_word == 0x0000006F, (
        "expected jal x0, 0 to encode as 0x0000006F, "
        "observed 0x{:08X}".format(halt_word)
    )

    # Drive all input ports to known values before any observation
    dut.instr_data.value = halt_word
    dut.data_read_data.value = 0x00000000

    # Assert asynchronous reset (active high, no clock edge required)
    dut.rst.value = 1
    await Timer(10, unit="ns")

    # Verify reset prerequisite: instr_addr must be 0x00000000
    observed = int(dut.instr_addr.value)
    assert observed == 0x00000000, (
        "expected instr_addr = 0x00000000 during asynchronous reset, "
        "observed 0x{:08X}".format(observed)
    )

    # Deassert reset and allow settling
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Observe across at least ten consecutive rising edges.
    # The halt loop (jal x0, 0) must hold instr_addr at 0x00000000
    # because next_pc = pc + 0 = pc.
    for edge_idx in range(10):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")  # allow sequential logic to settle
        observed = int(dut.instr_addr.value)
        assert observed == 0x00000000, (
            "rising edge {}: expected instr_addr = 0x00000000 "
            "(halt loop holds PC constant), observed 0x{:08X}".format(
                edge_idx, observed
            )
        )
