import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def asynchronous_reset_clears_all_outputs(dut):
    dut.clk.value = 0
    dut.rst.value = 0
    dut.start.value = 0
    dut.consume.value = 0
    dut.operation.value = 0x0C
    dut.operand1.value = 0x3F800000
    dut.operand2.value = 0x40000000
    dut.rounding_mode.value = 0x0

    await Timer(1, unit="ns")
    dut.rst.value = 1
    await Timer(1, unit="ns")

    ready = int(dut.ready.value)
    busy = int(dut.busy.value)
    done = int(dut.done.value)
    result = int(dut.result.value)
    flags = int(dut.flags.value)

    assert ready == 1, f"Expected ready=1, observed {ready}"
    assert busy == 0, f"Expected busy=0, observed {busy}"
    assert done == 0, f"Expected done=0, observed {done}"
    assert result == 0x00000000, (
        f"Expected result=0x00000000, observed 0x{result:08X}"
    )
    assert flags == 0x00, f"Expected flags=0x00, observed 0x{flags:02X}"
