import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32imb_zicond


@cocotb.test()
async def test_store_write_enable_outside_reset(dut):
    program = assemble_rv32imb_zicond("sw x0, 0(x0)")
    if isinstance(program, (bytes, bytearray)):
        store_instruction = int.from_bytes(program[:4], "little")
    else:
        store_instruction = int(program[0])

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = store_instruction
    dut.data_read_data.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start(start_high=False))
    await Timer(1, unit="ns")

    dut.rst.value = 0
    await Timer(1, unit="ns")

    observed = dut.data_write.value
    assert observed.is_resolvable and int(observed) == 1, (
        f"Expected data_write 1 outside reset for SW, observed {observed}"
    )
