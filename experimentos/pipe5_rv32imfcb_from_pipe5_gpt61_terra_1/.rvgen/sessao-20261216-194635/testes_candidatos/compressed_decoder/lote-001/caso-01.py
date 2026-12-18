import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_addi_original_length(dut):
    dut.instr_data.value = 0x00000505  # C.ADDI x10, 1
    await Timer(1, unit="ns")

    length_flag = int(dut.is_compressed.value)
    illegal_flag = int(dut.illegal.value)
    expansion = int(dut.expanded_instr.value)

    assert length_flag == 1, (
        f"Expected is_compressed 1, observed {length_flag}"
    )
    assert illegal_flag == 0, f"Expected illegal 0, observed {illegal_flag}"
    assert expansion == 0x00150513, (
        f"Expected expanded_instr 0x00150513, observed 0x{expansion:08X}"
    )
