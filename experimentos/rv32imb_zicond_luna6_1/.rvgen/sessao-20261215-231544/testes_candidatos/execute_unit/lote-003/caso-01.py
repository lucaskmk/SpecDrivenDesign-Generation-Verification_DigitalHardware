import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imb_zicond


@cocotb.test()
async def test_register_register_add_uses_rs2_data(dut):
    program = assemble_rv32imb_zicond("add x9, x5, x12")
    pc = next(iter(program))

    rs1_value = 0x12345678
    rs2_value = 0x23456789
    expected_sum = 0x3579BE01

    dut.instr.value = program[pc]
    dut.pc.value = pc
    dut.rs1_data.value = rs1_value
    dut.rs2_data.value = rs2_value
    dut.data_read_data.value = 0x00000000

    await Timer(1, unit="ns")

    assert int(dut.rd_addr.value) == 0x09, (
        f"Expected rd_addr 0x09, observed 0x{int(dut.rd_addr.value):02X}"
    )
    assert int(dut.rd_data.value) == expected_sum, (
        f"Expected rd_data 0x{expected_sum:08X}, "
        f"observed 0x{int(dut.rd_data.value):08X}"
    )
    assert int(dut.rd_write.value) == 1, (
        f"Expected rd_write 1, observed {int(dut.rd_write.value)}"
    )
    expected_next_pc = (pc + 4) & 0xFFFFFFFF
    assert int(dut.next_pc.value) == expected_next_pc, (
        f"Expected next_pc 0x{expected_next_pc:08X}, "
        f"observed 0x{int(dut.next_pc.value):08X}"
    )
    assert int(dut.data_addr.value) == 0x00000000, (
        f"Expected data_addr 0x00000000, "
        f"observed 0x{int(dut.data_addr.value):08X}"
    )
    assert int(dut.data_write.value) == 0, (
        f"Expected data_write 0, observed {int(dut.data_write.value)}"
    )
    assert int(dut.data_width.value) == 0x2, (
        f"Expected data_width 0x2, observed 0x{int(dut.data_width.value):X}"
    )
    assert int(dut.data_write_data.value) == 0x00000000, (
        f"Expected data_write_data 0x00000000, "
        f"observed 0x{int(dut.data_write_data.value):08X}"
    )
