import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_x0_write_ignored(dut):
    """A write to x0 is ignored; a subsequent store of x0 writes zero."""
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Asynchronous reset: drive all inputs to known values.
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000

    # Reset is asynchronous: no rising edge required.
    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0x00000000, (
        f"expected instr_addr=0x00000000 during reset, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )

    dut.rst.value = 0

    # Program: attempt to write nonzero to x0, then store x0.
    # The store exposes the value read from x0 on the public data bus.
    program = assemble_rv32i(
        "addi x0, x0, 5\n"
        "sw x0, 0(x0)\n"
        "jal x0, halt\n"
        "halt: jal x0, halt"
    )

    store_pc = 4  # addi at 0, sw at 4
    observed_store = False

    for _ in range(10):
        pc = int(dut.instr_addr.value)
        instr = program.get(pc, 0x00000000)
        dut.instr_data.value = instr
        await Timer(1, unit="ns")

        if pc == store_pc:
            # This is the store cycle.
            assert int(dut.data_write.value) == 1, (
                f"expected data_write=1 during store at PC=0x{pc:08X}, "
                f"observed {int(dut.data_write.value)}"
            )
            assert int(dut.data_write_data.value) == 0x00000000, (
                f"expected data_write_data=0x00000000 (x0 reads zero), "
                f"observed 0x{int(dut.data_write_data.value):08X}"
            )
            observed_store = True

        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

    assert observed_store, "store instruction was never observed"
