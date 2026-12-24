import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_reset_suppresses_data_write_for_held_store(dut):
    """Asserted reset forces data_write to 0 while a legal store is held."""
    program = assemble_rv32i("sw x0, 0(x0)")
    store_word = program[0x00000000]

    # Drive every input to a known value. clk stays low for the whole test,
    # so no instruction completes and only the rst level changes.
    dut.clk.value = 0
    dut.data_read_data.value = 0x00000000
    dut.instr_data.value = store_word
    dut.rst.value = 1
    await Timer(1, unit="ns")

    # Support only: outside reset, the held store requests a write.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    observed = dut.data_write.value
    assert observed == 1, (
        f"support: data_write with rst=0 and held store "
        f"SW x0, 0(x0) (instr_data=0x{store_word:08X}): "
        f"expected 1, observed {observed}"
    )

    # Focal: reasserting rst alone suppresses the write, with no clock edge.
    dut.rst.value = 1
    await Timer(1, unit="ns")

    observed = dut.data_write.value
    assert observed == 0, (
        f"data_write with rst=1 and held store "
        f"SW x0, 0(x0) (instr_data=0x{store_word:08X}), no clock edge: "
        f"expected 0, observed {observed}"
    )
