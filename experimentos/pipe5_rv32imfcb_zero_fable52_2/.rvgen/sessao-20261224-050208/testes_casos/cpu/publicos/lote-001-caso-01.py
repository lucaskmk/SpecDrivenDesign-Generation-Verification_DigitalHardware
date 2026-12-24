import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


RESET_ADDRESS = 0x00000000


def _fetch_word(program, address):
    """Return the program word at a fetch address (unmapped reads as zero)."""
    return program.get(address & 0xFFFFFFFF, 0x00000000) & 0xFFFFFFFF


@cocotb.test()
async def test_reset_presents_zero_fetch_address(dut):
    """With rst high and no clock edge, instr_addr is resolved and equals zero."""
    # Support only: a legal no-operation instruction placed at address 0.
    program = assemble_rv32imfcb_zicond_zicsr("addi x0, x0, 0\nhalt: jal x0, halt")
    nop_word = _fetch_word(program, RESET_ADDRESS)

    # Drive every input to a defined value. The clock is held low for the
    # whole test, so no rising edge ever occurs.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = nop_word
    dut.data_read_data.value = 0x00000000

    # Asynchronous reset: only simulation time elapses.
    await Timer(1, unit="ns")

    # Sample more than once while reset stays asserted and the clock stays low.
    for sample in range(3):
        text = str(dut.instr_addr.value)

        # Observation 1: fully resolved (only 0/1 characters, 32 bits wide).
        assert len(text) == 32, (
            f"sample {sample}: instr_addr width expected 0x20 bits, "
            f"observed {len(text)} bits ({text})"
        )
        unresolved = sorted(set(text) - {"0", "1"})
        assert not unresolved, (
            f"sample {sample}: instr_addr during reset must be fully resolved, "
            f"expected 0x{RESET_ADDRESS:08X}, observed {text} "
            f"(metavalues {unresolved})"
        )

        observed = int(dut.instr_addr.value)

        # Observation 2: per-cycle invariant, bit 0 of the fetch address is low.
        assert (observed & 0x1) == 0x0, (
            f"sample {sample}: instr_addr bit 0 expected 0, "
            f"observed {observed & 0x1} (instr_addr = 0x{observed:08X})"
        )

        # Observation 3: the fetch address is the reset address zero.
        assert observed == RESET_ADDRESS, (
            f"sample {sample}: instr_addr during asynchronous reset: "
            f"expected 0x{RESET_ADDRESS:08X}, observed 0x{observed:08X}"
        )

        # Keep the instruction input consistent with the presented address
        # (support only), then let more time pass with no clock edge.
        dut.instr_data.value = _fetch_word(program, observed)
        await Timer(1, unit="ns")
