import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


@cocotb.test()
async def test_uncompressed_addi_passthrough(dut):
    assembled = assemble_rv32imfcb_zicond_zicsr("addi x10, x10, 100")
    if isinstance(assembled, (bytes, bytearray)):
        instruction = int.from_bytes(assembled[:4], byteorder="little")
    else:
        instruction = assembled[0]

    dut.instr_data.value = instruction
    await Timer(1, unit="ns")

    expanded = int(dut.expanded_instr.value)
    compressed = int(dut.is_compressed.value)
    illegal = int(dut.illegal.value)

    assert expanded == instruction, (
        f"Expected expanded_instr 0x{instruction:08X}, observed 0x{expanded:08X}"
    )
    assert compressed == 0, f"Expected is_compressed 0, observed {compressed}"
    assert illegal == 0, f"Expected illegal 0, observed {illegal}"
