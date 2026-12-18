import cocotb
from cocotb.triggers import Timer

try:
    from rvgen.riscv_asm import assemble_rv32imcb_zicond_zicsr
except ImportError:
    from riscv_asm import assemble_rv32imcb_zicond_zicsr


@cocotb.test()
async def test_fence_family_executes_as_architectural_nop(dut):
    # Focal causal behavior: a FENCE-family word (opcode 0001111, funct3 000)
    # with non-zero hint fields is accepted as an architectural NOP. It must
    # not trap, must commit no register or memory side effect, and the program
    # counter must advance by four bytes.
    #
    # Stimulus: the FENCE word is placed at the reset vector (0x00000000).
    # After asynchronous reset deassertion, exactly one rising edge is applied.
    # During the FENCE cycle data_write stays 0; after the edge instr_addr
    # equals the previous fetch address plus four.

    # Legal-source assembly of the FENCE stimulus (never hand-encoded).
    # The assembler returns a program image dict {address: word}; the FENCE
    # word is the entry stored at the reset vector. Extract it as a 32-bit
    # value so it fits the declared width of the instr_data port.
    program_image = assemble_rv32imcb_zicond_zicsr("fence")
    fence_word = int(program_image[0x00000000]) & 0xFFFFFFFF

    # Drive every input port to a known value before the first observation.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = fence_word
    dut.data_read_data.value = 0x00000000

    # Asynchronous reset is active-high and requires no clock edge.
    await Timer(1, unit="ns")

    observed = int(dut.instr_addr.value)
    assert observed == 0x00000000, (
        f"expected instr_addr = 0x00000000 while rst = 1, "
        f"observed 0x{observed:08X}"
    )

    observed = int(dut.data_write.value)
    assert observed == 0, (
        f"expected data_write = 0 while rst = 1, observed {observed}"
    )

    # Deassert reset. The FENCE word at the reset vector is now fetched and
    # evaluated combinationally; no clock edge has occurred yet.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # During the FENCE cycle the instruction must not request a memory write.
    observed = int(dut.data_write.value)
    assert observed == 0, (
        f"expected data_write = 0 during the FENCE cycle, observed {observed}"
    )

    # Single-cycle machine: allow exactly one program-counter commit.
    dut.clk.value = 1
    await Timer(1, unit="ns")

    # The FENCE NOP advances the PC by four bytes (32-bit instruction).
    observed = int(dut.instr_addr.value)
    assert observed == 0x00000004, (
        f"expected instr_addr = 0x00000004 after the FENCE NOP commit, "
        f"observed 0x{observed:08X}"
    )
