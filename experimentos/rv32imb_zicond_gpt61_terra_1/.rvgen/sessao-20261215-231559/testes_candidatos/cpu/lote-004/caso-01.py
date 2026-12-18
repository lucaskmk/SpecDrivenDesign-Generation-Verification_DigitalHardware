import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imb_zicond


@cocotb.test()
async def test_addi_suppresses_data_write(dut):
    instruction = assemble_rv32imb_zicond("addi x1, x0, 1")[0]

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = instruction
    dut.data_read_data.value = 0x00000000
    cocotb.start_soon(Clock(dut.clk, 100, unit="ns").start(start_high=False))

    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    observed = dut.data_write.value
    assert observed.is_resolvable and int(observed) == 0, (
        f"Expected data_write 0 for ADDI outside reset, observed {observed}"
    )
