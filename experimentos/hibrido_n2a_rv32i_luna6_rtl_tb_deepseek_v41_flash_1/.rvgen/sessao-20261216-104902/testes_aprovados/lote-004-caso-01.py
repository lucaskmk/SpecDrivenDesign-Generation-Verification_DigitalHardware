import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer, RisingEdge, FallingEdge
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_sb_selects_byte_width(dut):
    """SB must select byte access width (data_width = 0b00)."""
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Program: SB using x0 as base and source, then halt loop.
    program = assemble_rv32i("sb x0, 0(x0)\nhalt: jal x0, halt")

    # Reset
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000
    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0x00000000, (
        f"expected instr_addr=0x00000000 during reset, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )

    # Wait for a falling edge to ensure we are in the low phase before deasserting reset.
    await FallingEdge(dut.clk)

    # Deassert reset and present the SB instruction at PC 0.
    dut.rst.value = 0
    dut.instr_data.value = program[0]
    await Timer(1, unit="ns")

    # Now PC should be 0, executing the SB instruction.
    assert int(dut.instr_addr.value) == 0x00000000, (
        f"expected instr_addr=0x00000000 for SB, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )

    # Focal observation: data_width must indicate byte access (0b00).
    observed_width = int(dut.data_width.value)
    assert observed_width == 0x0, (
        f"expected data_width=0x0 for SB, observed 0x{observed_width:X}"
    )

    # Supporting witness: data_write must be asserted during the store cycle.
    assert int(dut.data_write.value) == 1, (
        "expected data_write=1 during SB store cycle"
    )

    # Execute the SB instruction.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # After SB, PC should advance to 4.
    assert int(dut.instr_addr.value) == 0x00000004, (
        f"expected instr_addr=0x00000004 after SB, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )
