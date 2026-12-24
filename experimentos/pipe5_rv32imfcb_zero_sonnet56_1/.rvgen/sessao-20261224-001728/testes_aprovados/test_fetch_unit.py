import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def smoke_async_reset_outputs(dut):
    """Asynchronous reset forces all outputs to zero without a clock edge."""
    dut.clk.value = 0
    dut.stall.value = 0
    dut.redirect.value = 0
    dut.redirect_pc.value = 0x00000000
    dut.instr_data.value = 0x00000013
    dut.rst.value = 1
    await Timer(1, unit="ns")

    observed = (
        int(dut.instr_addr.value),
        int(dut.id_valid.value),
        int(dut.id_pc.value),
        int(dut.id_raw.value),
    )
    expected = (0x00000000, 0, 0x00000000, 0x00000000)
    assert observed == expected, (
        "reset outputs (instr_addr, id_valid, id_pc, id_raw): "
        f"expected {expected}, observed {observed}"
    )
