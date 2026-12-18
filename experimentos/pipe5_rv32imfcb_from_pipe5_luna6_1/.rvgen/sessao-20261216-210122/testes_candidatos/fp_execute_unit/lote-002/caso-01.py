import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def fmv_x_w_disabled_suppresses_effects(dut):
    dut.instr.value = 0xE00182D3  # FMV.X.W x5, f3
    dut.valid.value = 1
    dut.fs_enabled.value = 0
    dut.frm.value = 0
    dut.fs1_data.value = 0x7FC12345
    dut.fs2_data.value = 0x00000000
    dut.fs3_data.value = 0x00000000
    dut.x_rs1_data.value = 0x00000000

    await Timer(1, unit="ns")

    observed = (
        int(dut.result.value),
        int(dut.writes_fp.value),
        int(dut.writes_x.value),
        int(dut.rd_addr.value),
        int(dut.flags.value),
        int(dut.flags_valid.value),
        int(dut.illegal.value),
    )
    expected = (0x00000000, 0, 0, 0, 0, 0, 1)
    assert observed == expected, (
        f"With FP disabled, expected illegal with all effects suppressed: "
        f"{expected}; observed {observed}"
    )
