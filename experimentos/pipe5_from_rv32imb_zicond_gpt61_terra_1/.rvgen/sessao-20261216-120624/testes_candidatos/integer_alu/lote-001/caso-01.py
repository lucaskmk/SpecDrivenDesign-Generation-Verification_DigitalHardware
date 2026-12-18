import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imb_zicond


@cocotb.test()
async def test_add_wraparound(dut):
    program = assemble_rv32imb_zicond("add x3, x1, x2")
    if isinstance(program, (bytes, bytearray)):
        instruction = int.from_bytes(program[:4], byteorder="little")
    else:
        instruction = program[0]

    a = 0x00000007
    b = 0xFFFFFFFF
    dut.instr.value = instruction
    dut.rs1_data.value = a
    dut.rs2_data.value = b

    await Timer(1, unit="ns")

    expected = (a + b) & 0xFFFFFFFF
    observed = int(dut.result.value)
    assert observed == expected, (
        f"Expected 0x{expected:08X}, observed 0x{observed:08X}"
    )
