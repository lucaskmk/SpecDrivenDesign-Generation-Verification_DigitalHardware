import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


@cocotb.test()
async def valid_low_neutralizes_fmv_x_w(dut):
    assembled = assemble_rv32imfcb_zicond_zicsr("fmv.x.w x5, f3")

    if isinstance(assembled, int):
        instr = assembled
    elif isinstance(assembled, (bytes, bytearray)):
        instr = int.from_bytes(assembled[:4], "little")
    else:
        instr = int(assembled[0])

    dut.instr.value = instr
    dut.valid.value = 0
    dut.fs_enabled.value = 1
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
    expected = (0x00000000, 0, 0, 0, 0x00, 0, 0)

    assert observed == expected, (
        f"With valid low, FMV.X.W outputs should be neutral: "
        f"expected {expected}, observed {observed}"
    )
