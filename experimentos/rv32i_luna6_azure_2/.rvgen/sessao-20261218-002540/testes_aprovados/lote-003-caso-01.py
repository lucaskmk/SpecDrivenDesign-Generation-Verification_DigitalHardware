import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def jal_selects_forward_direct_target(dut):
    program = assemble_rv32i(
        "jal x0, target\n"
        "addi x0, x0, 0\n"
        "target: jal x0, target"
    )

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = program[0x00000000]
    dut.data_read_data.value = 0x00000000

    clock = Clock(dut.clk, 10, unit="ns")
    clock.start()

    await Timer(1, unit="ns")
    reset_pc = int(dut.instr_addr.value)
    assert reset_pc == 0x00000000, (
        f"expected reset instr_addr 0x00000000, observed 0x{reset_pc:08X}"
    )

    dut.rst.value = 0
    await FallingEdge(dut.clk)

    jal_pc = int(dut.instr_addr.value)
    dut.instr_data.value = program[jal_pc]
    await Timer(1, unit="ns")

    observed_before_edge = int(dut.instr_addr.value)
    assert observed_before_edge == 0x00000000, (
        f"expected JAL instr_addr before its edge 0x00000000, "
        f"observed 0x{observed_before_edge:08X}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    target_pc = int(dut.instr_addr.value)
    assert target_pc == 0x00000008, (
        f"expected JAL direct target instr_addr 0x00000008, "
        f"observed 0x{target_pc:08X}"
    )

    dut.instr_data.value = program[target_pc]
    await Timer(1, unit="ns")
