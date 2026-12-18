import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_compressed_addi_upper_halfword_independence(dut):
    # C.ADDI x10, 1; the second input has C.NOP in the upper halfword.
    for instr_data in (0x00000505, 0x00010505):
        dut.instr_data.value = instr_data
        await Timer(1, unit="ns")

        expanded = int(dut.expanded_instr.value)
        compressed = int(dut.is_compressed.value)
        illegal = int(dut.illegal.value)

        assert expanded == 0x00150513, (
            f"Input 0x{instr_data:08X}: expected expansion 0x00150513, "
            f"observed 0x{expanded:08X}"
        )
        assert compressed == 1, (
            f"Input 0x{instr_data:08X}: expected is_compressed 1, "
            f"observed {compressed}"
        )
        assert illegal == 0, (
            f"Input 0x{instr_data:08X}: expected illegal 0, observed {illegal}"
        )
