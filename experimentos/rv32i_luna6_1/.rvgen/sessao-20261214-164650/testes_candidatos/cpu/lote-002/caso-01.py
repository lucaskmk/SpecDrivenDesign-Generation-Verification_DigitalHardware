import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_sequential_pc_advances_after_instruction(dut):
    program = assemble_rv32i(
        "addi x1, x0, 1\n"
        "addi x2, x0, 2"
    )

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = program[0x00000000]
    dut.data_read_data.value = 0x00000000

    await Timer(1, unit="ns")
    observed = int(dut.instr_addr.value)
    assert observed == 0x00000000, (
        f"expected instr_addr=0x00000000 during reset, observed 0x{observed:08X}"
    )

    dut.rst.value = 0
    await Timer(1, unit="ns")
    observed = int(dut.instr_addr.value)
    assert observed == 0x00000000, (
        f"expected instr_addr=0x00000000 after reset release, observed 0x{observed:08X}"
    )

    clock = Clock(dut.clk, 10, unit="ns")
    clock.start(start_high=False)

    observed = int(dut.instr_addr.value)
    assert observed == 0x00000000, (
        f"expected current instruction address 0x00000000 before execution, "
        f"observed 0x{observed:08X}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    observed = int(dut.instr_addr.value)
    assert observed == 0x00000004, (
        f"expected next sequential instruction address 0x00000004, "
        f"observed 0x{observed:08X}"
    )

    dut.instr_data.value = program[observed]
    await Timer(1, unit="ns")
