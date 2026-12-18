import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


@cocotb.test()
async def test_addi_operation_selection(dut):
    program = assemble_rv32imfcb_zicond_zicsr("addi x5, x6, -7")
    if isinstance(program, (bytes, bytearray)):
        instruction = int.from_bytes(program[:4], byteorder="little")
    else:
        instruction = program[0]

    dut.valid.value = 1
    dut.instr.value = instruction
    await Timer(1, unit="ns")

    observed = int(dut.operation.value)
    assert observed == 0x50, (
        f"Expected ADDI operation 0x50, observed 0x{observed:02X}"
    )
