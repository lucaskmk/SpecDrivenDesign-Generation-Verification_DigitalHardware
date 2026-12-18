import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


@cocotb.test()
async def test_addi_x0_is_integer_source(dut):
    assembled = assemble_rv32imfcb_zicond_zicsr("addi x5, x0, -7")
    if isinstance(assembled, int):
        instruction = assembled
    elif isinstance(assembled, (bytes, bytearray)):
        instruction = int.from_bytes(assembled[:4], byteorder="little")
    else:
        instruction = assembled[0]

    dut.valid.value = 1
    dut.instr.value = instruction
    await Timer(1, unit="ns")

    rs1 = int(dut.rs1_index.value)
    kind = int(dut.src1_kind.value)
    assert rs1 == 0x00, f"Expected rs1_index 0x00, observed 0x{rs1:02X}"
    assert kind == 0x1, f"Expected integer src1_kind 0x1, observed 0x{kind:X}"
