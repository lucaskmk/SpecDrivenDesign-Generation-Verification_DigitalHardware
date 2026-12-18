import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def non_store_instruction_deasserts_data_write_outside_reset(dut):
    # One legal non-store, non-branch RV32I instruction at the reset PC.
    program = assemble_rv32i("addi x1, x0, 1")
    reset_pc = 0x00000000

    # Drive every input to a known value before any observation.
    dut.rst.value = 1
    dut.instr_data.value = program[reset_pc]
    dut.data_read_data.value = 0x12345678
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Asynchronous reset holds the reset PC before any clock edge.
    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == reset_pc, (
        f"expected instr_addr=0x{reset_pc:08X} during reset, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )

    # Keep the virtual ROM word for the DUT PC visible while reset is released.
    dut.instr_data.value = program[int(dut.instr_addr.value)]

    # Release reset mid-cycle, before the first post-release rising edge.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Support observation: the reset PC is still presented in the first normal cycle.
    assert int(dut.instr_addr.value) == reset_pc, (
        f"expected instr_addr=0x{reset_pc:08X} after reset release, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )

    # Focal observation: a legal non-store instruction outside reset must not issue a data write.
    assert int(dut.data_write.value) == 0, (
        f"expected data_write=0 for a non-store instruction outside reset, "
        f"observed {int(dut.data_write.value)}"
    )
