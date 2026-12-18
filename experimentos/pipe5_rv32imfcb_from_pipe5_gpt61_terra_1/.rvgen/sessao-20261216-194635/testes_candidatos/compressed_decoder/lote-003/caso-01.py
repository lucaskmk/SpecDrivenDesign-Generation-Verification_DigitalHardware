import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_c_addi_negative_immediate(dut):
    # C.ADDI x10, -1
    dut.instr_data.value = 0x0000157D
    await Timer(1, unit="ns")

    expanded = int(dut.expanded_instr.value)
    compressed = int(dut.is_compressed.value)
    illegal = int(dut.illegal.value)

    assert expanded == 0xFFF50513, (
        f"Expected expanded_instr 0xFFF50513, observed 0x{expanded:08X}"
    )
    assert compressed == 1, f"Expected is_compressed 1, observed {compressed}"
    assert illegal == 0, f"Expected illegal 0, observed {illegal}"
