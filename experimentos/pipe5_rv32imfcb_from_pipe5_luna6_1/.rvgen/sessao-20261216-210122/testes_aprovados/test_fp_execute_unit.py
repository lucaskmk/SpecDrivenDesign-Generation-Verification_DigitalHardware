import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def smoke_fmv_x_w(dut):
    dut.instr.value = 0xE00182D3  # FMV.X.W x5, f3
    dut.valid.value = 1
    dut.fs_enabled.value = 1
    dut.frm.value = 0
    dut.fs1_data.value = 0x7FC12345
    dut.fs2_data.value = 0x00000000
    dut.fs3_data.value = 0x00000000
    dut.x_rs1_data.value = 0x00000000

    await Timer(1, unit="ns")

    assert (
        int(dut.result.value),
        int(dut.writes_fp.value),
        int(dut.writes_x.value),
        int(dut.rd_addr.value),
        int(dut.flags.value),
        int(dut.flags_valid.value),
        int(dut.illegal.value),
    ) == (0x7FC12345, 0, 1, 5, 0, 0, 0), "FMV.X.W should copy f3 bits to x5 without flags"
