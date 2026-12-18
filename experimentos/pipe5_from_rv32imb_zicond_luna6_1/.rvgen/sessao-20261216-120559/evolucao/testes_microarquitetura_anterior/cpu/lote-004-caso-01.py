import cocotb
from cocotb.triggers import Timer

try:
    from rvgen.riscv_asm import assemble_rv32imb_zicond
except ImportError:
    from riscv_asm import assemble_rv32imb_zicond


@cocotb.test()
async def test_addi_deasserts_data_write(dut):
    assembled = assemble_rv32imb_zicond("addi x1, x0, 7\n")
    if isinstance(assembled, int):
        instruction = assembled
    elif isinstance(assembled, (bytes, bytearray)):
        instruction = int.from_bytes(assembled[:4], byteorder="little")
    else:
        instruction = assembled[0]

    dut.clk.value = 0
    dut.rst.value = 0
    dut.instr_data.value = instruction
    dut.data_read_data.value = 0x00000000
    await Timer(1, unit="ns")

    dut.rst.value = 1
    await Timer(1, unit="ns")

    assert int(dut.instr_addr.value) == 0x00000000, (
        f"expected instr_addr 0x00000000 after async reset, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )

    dut.rst.value = 0
    await Timer(1, unit="ns")

    assert int(dut.data_write.value) == 0, (
        f"expected data_write 0 for ADDI, "
        f"observed 0x{int(dut.data_write.value):X}"
    )
