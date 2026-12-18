import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32imcb_zicond_zicsr


@cocotb.test()
async def test_fence_advances_sequentially_without_trapping(dut):
    program = assemble_rv32imcb_zicond_zicsr(
        "fence\n"
        "halt: jal x0, halt"
    )

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = program[0x00000000]
    dut.data_read_data.value = 0x00000000

    clock = Clock(dut.clk, 10, unit="ns")
    clock.start(start_high=False)

    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0x00000000, (
        f"expected instr_addr=0x00000000 during reset, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )
    assert int(dut.data_write.value) == 0, (
        f"expected data_write=0 during reset, observed {int(dut.data_write.value)}"
    )

    dut.rst.value = 0
    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0x00000000, (
        f"expected instr_addr=0x00000000 before the first rising edge, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )
    assert int(dut.data_write.value) == 0, (
        f"expected data_write=0 for FENCE, observed {int(dut.data_write.value)}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    pc = int(dut.instr_addr.value)
    assert pc == 0x00000004, (
        f"expected FENCE to advance instr_addr to 0x00000004 without trapping, "
        f"observed 0x{pc:08X}"
    )

    dut.instr_data.value = program[pc]
    await Timer(1, unit="ns")
    assert int(dut.data_write.value) == 0, (
        f"expected data_write=0 after FENCE, observed {int(dut.data_write.value)}"
    )
