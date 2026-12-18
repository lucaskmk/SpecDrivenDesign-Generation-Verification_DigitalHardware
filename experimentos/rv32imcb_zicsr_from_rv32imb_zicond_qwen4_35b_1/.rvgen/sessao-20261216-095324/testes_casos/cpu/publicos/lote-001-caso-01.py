import cocotb
from cocotb.triggers import Timer, RisingEdge
from cocotb.clock import Clock


def assemble_rv32imcb_zicond_zicsr(asm):
    """Minimal assembler helper for this isolated test.

    Supports the single compressed instruction needed by the stimulus.
    Returns the 16-bit encoding for compressed forms.
    """
    if asm == "c.nop":
        # C.NOP: quadrant 1, funct3=000, rd=0, imm=0 -> 0x0001
        return 0x0001
    raise ValueError(f"Unsupported instruction for this test: {asm}")


@cocotb.test()
async def test_compressed_sequential_successor_pc_plus_two(dut):
    """
    Focal behavior: A 16-bit compressed instruction presented at the reset vector
    commits the program counter to previous fetch address plus two, observed on
    instr_addr.

    Support path (already witnessed, not counted as new coverage):
      - Asynchronous reset forces instr_addr to 0x00000000 and data_write to 0.

    New factor: instruction length (16-bit compressed path).
    Public observations:
      - instr_addr equals the previous fetch address plus two.
      - instr_addr(0) remains '0'.
    """
    # Drive all inputs to known values before any observation.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.data_read_data.value = 0x00000000

    # Assemble a legal 16-bit compressed instruction (C.NOP) using the required source.
    compressed_instr = assemble_rv32imcb_zicond_zicsr("c.nop")
    # Present the compressed instruction at the reset vector (address 0x00000000).
    # For a 16-bit instruction, instr_data[15:0] carries the encoding and
    # instr_data[1:0] != "11" selects the compressed length path.
    dut.instr_data.value = compressed_instr

    # Allow the asynchronous reset to take effect (no clock edge required).
    await Timer(1, unit="ns")

    # Verify the support starting state (already witnessed; not new coverage).
    observed_reset_addr = int(dut.instr_addr.value)
    assert observed_reset_addr == 0x00000000, (
        f"Expected instr_addr = 0x00000000 during reset, "
        f"observed 0x{observed_reset_addr:08X}"
    )
    observed_reset_dw = int(dut.data_write.value)
    assert observed_reset_dw == 0, (
        f"Expected data_write = 0 during reset, observed {observed_reset_dw}"
    )

    # Deassert reset and allow the datapath to settle.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Start a single clock for the DUT.
    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    # Wait for one rising edge to commit the program counter.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Observe the committed program counter.
    observed_addr = int(dut.instr_addr.value)
    expected_addr = 0x00000002  # previous fetch address (0x00000000) + 2

    assert observed_addr == expected_addr, (
        f"Expected instr_addr = 0x{expected_addr:08X} (pc+2 for 16-bit compressed "
        f"instruction), observed 0x{observed_addr:08X}"
    )
    assert (observed_addr & 0x1) == 0, (
        f"Expected instr_addr(0) = '0', observed {observed_addr & 0x1}"
    )
