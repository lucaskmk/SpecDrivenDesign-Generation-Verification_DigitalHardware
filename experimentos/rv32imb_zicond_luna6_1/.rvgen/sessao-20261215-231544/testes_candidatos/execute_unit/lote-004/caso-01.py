import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imb_zicond


@cocotb.test()
async def test_ori_immediate_or(dut):
    program = assemble_rv32imb_zicond("ori x5, x6, 309")

    pc = 0x00000000
    rs1_value = 0xA5C39E71
    immediate = 0x00000135
    expected_result = 0xA5C39F75

    dut.instr.value = program[pc]
    dut.pc.value = pc
    dut.rs1_data.value = rs1_value
    dut.rs2_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000

    await Timer(1, unit="ns")

    observed = int(dut.rd_addr.value)
    assert observed == 5, f"Expected rd_addr 0x05, observed 0x{observed:02X}"

    observed = int(dut.rd_write.value)
    assert observed == 1, f"Expected rd_write 0x1, observed 0x{observed:X}"

    observed = int(dut.rd_data.value)
    assert observed == expected_result, (
        f"Expected rd_data 0x{expected_result:08X} "
        f"(0x{rs1_value:08X} OR 0x{immediate:08X}), "
        f"observed 0x{observed:08X}"
    )

    expected_next_pc = 0x00000004
    observed = int(dut.next_pc.value)
    assert observed == expected_next_pc, (
        f"Expected next_pc 0x{expected_next_pc:08X}, observed 0x{observed:08X}"
    )

    observed = int(dut.data_addr.value)
    assert observed == 0x00000000, (
        f"Expected data_addr 0x00000000, observed 0x{observed:08X}"
    )

    observed = int(dut.data_write.value)
    assert observed == 0, f"Expected data_write 0x0, observed 0x{observed:X}"

    observed = int(dut.data_width.value)
    assert observed == 0x2, f"Expected data_width 0x2, observed 0x{observed:X}"

    observed = int(dut.data_write_data.value)
    assert observed == 0x00000000, (
        f"Expected data_write_data 0x00000000, observed 0x{observed:08X}"
    )
