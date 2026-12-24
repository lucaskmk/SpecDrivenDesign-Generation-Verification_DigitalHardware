import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_store_offset_from_x0_reaches_data_addr_sign_extended(dut):
    """A store based on x0 exposes the sign-extended, unmasked S offset on data_addr."""
    idle_program = assemble_rv32i("addi x0, x0, 0")
    store_program = assemble_rv32i("sb x0, -1363(x0)")
    expected_addr = 0xFFFFFAAD  # -1363 as a 32-bit value

    # Drive known values on every input; the clock stays low for the whole test.
    dut.clk.value = 0
    dut.instr_data.value = idle_program[0]
    dut.data_read_data.value = 0x00000000
    dut.rst.value = 1
    await Timer(1, unit="ns")

    # Release reset without any rising edge.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Present the store and let the combinational outputs settle.
    dut.instr_data.value = store_program[0]
    await Timer(1, unit="ns")

    observed_addr = int(dut.data_addr.value)
    assert observed_addr == expected_addr, (
        f"data_addr for byte store at x0 - 1363: "
        f"expected 0x{expected_addr:08X}, got 0x{observed_addr:08X}"
    )

    observed_write = int(dut.data_write.value)
    assert observed_write == 1, (
        f"data_write for byte store: expected 1, got {observed_write}"
    )

    observed_width = int(dut.data_width.value)
    assert observed_width == 0x0, (
        f"data_width for byte store: expected 0x0, got 0x{observed_width:X}"
    )
