import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_jal_selects_forward_pc_relative_target(dut):
    program = assemble_rv32i(
        """
        addi x0, x0, 0
        jal x0, target
        addi x0, x0, 0
        target: jal x0, target
        """
    )

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = program[0]
    dut.data_read_data.value = 0x00000000

    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    await Timer(1, unit="ns")
    observed = int(dut.instr_addr.value)
    assert observed == 0x00000000, (
        f"expected instr_addr=0x00000000 during reset, observed 0x{observed:08X}"
    )

    dut.rst.value = 0
    await Timer(1, unit="ns")
    observed = int(dut.instr_addr.value)
    assert observed == 0x00000000, (
        f"expected instr_addr=0x00000000 before a clock edge, observed 0x{observed:08X}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    observed = int(dut.instr_addr.value)
    assert observed == 0x00000004, (
        f"expected sequential instr_addr=0x00000004, observed 0x{observed:08X}"
    )

    dut.instr_data.value = program[observed]
    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0x00000004, (
        f"expected JAL instruction at instr_addr=0x00000004, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    observed = int(dut.instr_addr.value)
    assert observed == 0x0000000C, (
        f"expected JAL target instr_addr=0x0000000C, observed 0x{observed:08X}"
    )
