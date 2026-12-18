import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


@cocotb.test()
async def test_frm_async_reset_persists_after_release(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr.value = 0x00000000
    dut.pc.value = 0x00000100
    dut.valid.value = 0
    dut.rs1_data.value = 0x00000000
    dut.csr_commit.value = 0
    dut.fp_flags_valid.value = 0
    dut.fp_flags.value = 0x0
    dut.fp_state_dirty.value = 0
    dut.external_exception_valid.value = 0
    dut.external_exception_cause.value = 0x00000000
    dut.external_exception_tval.value = 0x00000000
    dut.retire_valid.value = 0

    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    assembled = assemble_rv32imfcb_zicond_zicsr("csrrwi x0, frm, 3")
    if isinstance(assembled, int):
        write_instruction = assembled
    else:
        word = assembled[0]
        write_instruction = int(word, 0) if isinstance(word, str) else int(word)

    dut.instr.value = write_instruction
    dut.valid.value = 1
    dut.csr_commit.value = 1
    await Timer(1, unit="ns")

    dut.clk.value = 1
    await Timer(1, unit="ns")
    assert int(dut.frm.value) == 0x3, (
        f"Expected setup write to establish frm=0x3, observed 0x{int(dut.frm.value):x}"
    )

    dut.clk.value = 0
    dut.valid.value = 0
    dut.csr_commit.value = 0
    dut.instr.value = 0x00000000
    await Timer(1, unit="ns")

    dut.rst.value = 1
    await Timer(1, unit="ns")
    assert int(dut.frm.value) == 0x0, (
        f"Expected asynchronous reset to clear frm to 0x0, observed 0x{int(dut.frm.value):x}"
    )

    dut.rst.value = 0
    await Timer(1, unit="ns")
    assert int(dut.frm.value) == 0x0, (
        f"Expected frm=0x0 to persist after reset release, observed 0x{int(dut.frm.value):x}"
    )
