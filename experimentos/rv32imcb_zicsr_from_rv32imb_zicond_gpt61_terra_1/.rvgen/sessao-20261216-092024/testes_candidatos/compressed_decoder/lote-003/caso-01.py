import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_compressed_upper_half_independence(dut):
    # C.ADDI x10, 1, first alone and then followed by C.NOP.
    for fetch_window in (0x00000505, 0x00010505):
        dut.instr_in.value = fetch_window
        await Timer(1, unit="ns")

        observed = int(dut.instr_out.value)
        assert observed == 0x00150513, (
            f"Input 0x{fetch_window:08X}: expected instr_out=0x00150513, "
            f"observed 0x{observed:08X}"
        )

        observed = int(dut.is_compressed.value)
        assert observed == 1, (
            f"Input 0x{fetch_window:08X}: expected is_compressed=1, "
            f"observed {observed}"
        )

        observed = int(dut.illegal.value)
        assert observed == 0, (
            f"Input 0x{fetch_window:08X}: expected illegal=0, "
            f"observed {observed}"
        )
