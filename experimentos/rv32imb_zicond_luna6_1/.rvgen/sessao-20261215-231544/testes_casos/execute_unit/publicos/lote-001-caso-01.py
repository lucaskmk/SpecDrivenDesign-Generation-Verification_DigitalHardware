import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imb_zicond


@cocotb.test()
async def test_addi_rd_destination_routing(dut):
    program = assemble_rv32imb_zicond(
        "addi x3, x5, 7\n"
        "addi x19, x5, 7"
    )

    dut.instr.value = program[0x00000000]
    dut.pc.value = 0x00001000
    dut.rs1_data.value = 0x12345678
    dut.rs2_data.value = 0x87654321
    dut.data_read_data.value = 0xA5C39E71

    await Timer(1, unit="ns")

    assert int(dut.rd_addr.value) == 0x03, (
        f"Expected rd_addr 0x03, observed 0x{int(dut.rd_addr.value):02X}"
    )
    assert int(dut.rd_data.value) == 0x1234567F, (
        f"Expected ADDI witness result 0x1234567F, "
        f"observed 0x{int(dut.rd_data.value):08X}"
    )
    assert int(dut.rd_write.value) == 1, (
        f"Expected rd_write 1, observed {int(dut.rd_write.value)}"
    )
    assert int(dut.next_pc.value) == 0x00001004, (
        f"Expected next_pc 0x00001004, "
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

    dut.instr.value = program[0x00000004]
    await Timer(1, unit="ns")

    assert int(dut.rd_addr.value) == 0x13, (
        f"Expected rd_addr 0x13, observed 0x{int(dut.rd_addr.value):02X}"
    )
    assert int(dut.rd_data.value) == 0x1234567F, (
        f"Expected ADDI witness result 0x1234567F, "
        f"observed 0x{int(dut.rd_data.value):08X}"
    )
    assert int(dut.rd_write.value) == 1, (
        f"Expected rd_write 1, observed {int(dut.rd_write.value)}"
    )
    assert int(dut.next_pc.value) == 0x00001004, (
        f"Expected next_pc 0x00001004, "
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
