import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_store_asserts_data_write_outside_reset(dut):
    """A legal byte store outside reset raises data_write in its own cycle."""
    idle_program = assemble_rv32i("addi x0, x0, 0")
    store_program = assemble_rv32i("sb x0, 0(x0)")

    # Drive every input to a known value and apply an asynchronous reset pulse.
    dut.clk.value = 0
    dut.instr_data.value = idle_program[0]
    dut.data_read_data.value = 0x00000000
    dut.rst.value = 1
    await Timer(1, unit="ns")

    # Release reset without any clock edge, so the PC stays at its reset value.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    pc = int(dut.instr_addr.value)
    assert pc == 0x00000000, (
        f"instr_addr after reset release: expected 0x00000000, got 0x{pc:08X}"
    )

    # Present the store and let the combinational outputs settle.
    dut.instr_data.value = store_program[pc]
    await Timer(1, unit="ns")

    assert dut.data_write.value == 1, (
        f"data_write for 'sb x0, 0(x0)' at PC 0x{pc:08X} with rst=0: "
        f"expected 1, got {dut.data_write.value}"
    )
    assert dut.data_width.value == 0x0, (
        f"data_width for 'sb x0, 0(x0)' at PC 0x{pc:08X}: "
        f"expected 0x0 (byte), got {dut.data_width.value}"
    )
