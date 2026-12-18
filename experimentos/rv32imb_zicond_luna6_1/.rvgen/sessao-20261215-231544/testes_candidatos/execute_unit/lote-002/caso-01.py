import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imb_zicond


@cocotb.test()
async def test_lui_upper_immediate_writeback(dut):
    pc = 0x00000000
    program = assemble_rv32imb_zicond("lui x17, 0x54321")

    dut.instr.value = program[pc]
    dut.pc.value = pc
    dut.rs1_data.value = 0x00000000
    dut.rs2_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000

    await Timer(1, unit="ns")

    assert int(dut.rd_addr.value) == 0x11, (
        f"Expected rd_addr 0x11, observed 0x{int(dut.rd_addr.value):02X}"
    )
    assert int(dut.rd_write.value) == 1, (
        f"Expected rd_write 1, observed {int(dut.rd_write.value)}"
    )
    assert int(dut.rd_data.value) == 0x54321000, (
        f"Expected rd_data 0x54321000, observed 0x{int(dut.rd_data.value):08X}"
    )
    assert int(dut.next_pc.value) == 0x00000004, (
        f"Expected next_pc 0x00000004, observed 0x{int(dut.next_pc.value):08X}"
    )
    assert int(dut.data_addr.value) == 0x00000000, (
        f"Expected data_addr 0x00000000, observed 0x{int(dut.data_addr.value):08X}"
    )
    assert int(dut.data_write.value) == 0, (
        f"Expected data_write 0, observed {int(dut.data_write.value)}"
    )
    assert int(dut.data_width.value) == 0x2, (
        f"Expected data_width 0x2, observed 0x{int(dut.data_width.value):X}"
    )
    assert int(dut.data_write_data.value) == 0x00000000, (
        "Expected data_write_data 0x00000000, "
        f"observed 0x{int(dut.data_write_data.value):08X}"
    )
