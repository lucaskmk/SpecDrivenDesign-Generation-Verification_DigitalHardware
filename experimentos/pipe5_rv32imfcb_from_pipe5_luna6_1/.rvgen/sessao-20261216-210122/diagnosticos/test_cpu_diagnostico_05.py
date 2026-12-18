import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer


@cocotb.test()
async def test_cpu_diagnostico_05(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000013
    dut.data_read_data.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(12, unit="ns")
    dut.rst.value = 0

    program = {
        0x00: 0x04000093,  # addi x1, x0, 64
        0x04: 0x05A00113,  # addi x2, x0, 90
        0x08: 0x0020A223,  # sw x2, 4(x1)
    }
    observed_store = None

    for _ in range(16):
        await FallingEdge(dut.clk)
        pc = int(dut.instr_addr.value)
        dut.instr_data.value = program.get(pc, 0x00000013)
        await Timer(1, unit="ns")

        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        if int(dut.data_write.value) == 1:
            observed_store = (
                int(dut.data_addr.value),
                int(dut.data_width.value),
                int(dut.data_write_data.value),
            )

    expected_store = (0x00000044, 0x2, 0x0000005A)
    assert observed_store == expected_store, (
        f"Expected store {expected_store}, observed {observed_store}"
    )
