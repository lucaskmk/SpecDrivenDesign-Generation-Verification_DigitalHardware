import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_non_store_data_write_deasserted(dut):
    """A legal non-store instruction must leave data_write deasserted."""
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Legal arithmetic non-store instruction: ADDI using x0 operands.
    program = assemble_rv32i("addi x0, x0, 0")

    # Drive all inputs to known values.
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000

    # Asynchronous reset: no clock edge required.
    await Timer(1, unit="ns")
    dut.rst.value = 0

    # After reset, PC is 0. Present the ADDI instruction at address 0.
    dut.instr_data.value = program[0]
    await Timer(1, unit="ns")

    # The non-store instruction is presented; data_write must be 0.
    assert int(dut.data_write.value) == 0, (
        f"expected data_write=0 for non-store instruction, "
        f"observed {int(dut.data_write.value)}"
    )
