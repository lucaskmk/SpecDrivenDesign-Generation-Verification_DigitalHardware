import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


@cocotb.test()
async def test_addi_destination_is_integer(dut):
    program = assemble_rv32imfcb_zicond_zicsr("addi x5, x6, 7")
    dut.valid.value = 1
    dut.instr.value = program[0]
    await Timer(1, unit="ns")

    observed = int(dut.dst_kind.value)
    assert observed == 0x1, (
        f"Expected integer destination kind 0x1, observed 0x{observed:X}"
    )
