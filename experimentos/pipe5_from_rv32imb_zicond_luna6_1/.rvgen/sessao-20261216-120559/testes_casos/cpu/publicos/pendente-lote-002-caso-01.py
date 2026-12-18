import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer

try:
    from riscv_asm import assemble_rv32imb_zicond
except ImportError:
    from rvgen.riscv_asm import assemble_rv32imb_zicond


def first_instruction_word(assembled):
    """Extract the first 32-bit instruction from common assembler result forms."""
    if isinstance(assembled, dict):
        if "words" in assembled:
            assembled = assembled["words"]
        else:
            assembled = [assembled[address] for address in sorted(assembled)]

    if isinstance(assembled, (bytes, bytearray)):
        return int.from_bytes(assembled[:4], byteorder="little")

    if isinstance(assembled, tuple) and assembled and not isinstance(assembled[0], int):
        assembled = assembled[0]

    first = assembled[0]
    if isinstance(first, (tuple, list)):
        first = first[-1]
    if isinstance(first, str):
        return int(first, 0)
    return int(first)


@cocotb.test()
async def test_fetch_advances_after_reset_release(dut):
    # Use the base instruction encoding for a no-op; the assembler does not
    # accept the "nop" pseudo-instruction.
    nop_word = first_instruction_word(
        assemble_rv32imb_zicond("addi x0, x0, 0\naddi x0, x0, 0\naddi x0, x0, 0\naddi x0, x0, 0\n")
    )

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = nop_word & 0xFFFFFFFF
    dut.data_read_data.value = 0x00000000

    clock = Clock(dut.clk, 10, unit="ns")
    clock.start(start_high=False)

    await Timer(1, unit="ns")
    observed = int(dut.instr_addr.value)
    assert observed == 0x00000000, (
        f"expected instr_addr 0x00000000 during reset, observed 0x{observed:08X}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    observed = int(dut.instr_addr.value)
    assert observed == 0x00000000, (
        f"expected instr_addr 0x00000000 while reset is asserted, "
        f"observed 0x{observed:08X}"
    )

    await FallingEdge(dut.clk)
    dut.rst.value = 0
    await Timer(1, unit="ns")
    observed = int(dut.instr_addr.value)
    assert observed == 0x00000000, (
        f"expected instr_addr 0x00000000 after reset deassertion alone, "
        f"observed 0x{observed:08X}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    observed = int(dut.instr_addr.value)
    assert observed == 0x00000004, (
        f"expected instr_addr 0x00000004 after the next rising edge, "
        f"observed 0x{observed:08X}"
    )
