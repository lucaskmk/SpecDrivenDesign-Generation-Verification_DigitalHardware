import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

from rvgen.riscv_asm import assemble_rv32imb_zicond


@cocotb.test()
async def test_cpu_sw_data_bus_transaction(dut):
    """Verify SW drives data_write, data_width=0x2, signed effective data_addr, and rs2 on data_write_data."""
    program = assemble_rv32imb_zicond(
        "addi x1, x0, 1024\n"
        "addi x2, x0, -1451\n"
        "slli x2, x2, 16\n"
        "addi x2, x2, 1110\n"
        "sw x2, -12(x1)\n"
        "addi x0, x0, 0"
    )

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    await Timer(1, unit="ns")
    reset_pc = int(dut.instr_addr.value)
    assert reset_pc == 0x00000000, (
        f"Expected instr_addr=0x00000000 during reset, got 0x{reset_pc:08X}"
    )
    reset_write = int(dut.data_write.value)
    assert reset_write == 0, (
        f"Expected data_write=0 during reset, got {reset_write}"
    )

    dut.rst.value = 0

    for expected_pc in (0x00000000, 0x00000004, 0x00000008, 0x0000000C):
        pc = int(dut.instr_addr.value)
        assert pc == expected_pc, (
            f"Expected instr_addr=0x{expected_pc:08X}, got 0x{pc:08X}"
        )
        dut.instr_data.value = program[pc]
        await Timer(1, unit="ns")

        write_en = int(dut.data_write.value)
        assert write_en == 0, (
            f"Expected data_write=0 on non-store instruction at 0x{pc:08X}, got {write_en}"
        )

        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        next_pc = int(dut.instr_addr.value)
        assert next_pc == expected_pc + 4, (
            f"Expected sequential instr_addr=0x{expected_pc + 4:08X}, got 0x{next_pc:08X}"
        )

    store_pc = int(dut.instr_addr.value)
    assert store_pc == 0x00000010, (
        f"Expected instr_addr=0x00000010 before SW, got 0x{store_pc:08X}"
    )
    dut.instr_data.value = program[store_pc]
    await Timer(1, unit="ns")

    sw_write = int(dut.data_write.value)
    assert sw_write == 1, f"Expected data_write=1 during SW, got {sw_write}"

    sw_width = int(dut.data_width.value)
    assert sw_width == 0x2, f"Expected data_width=0x2 during SW, got 0x{sw_width:X}"

    sw_addr = int(dut.data_addr.value)
    assert sw_addr == 0x000003F4, (
        f"Expected data_addr=0x000003F4 during SW, got 0x{sw_addr:08X}"
    )

    sw_data = int(dut.data_write_data.value)
    assert sw_data == 0xFA550456, (
        f"Expected data_write_data=0xFA550456 during SW, got 0x{sw_data:08X}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    post_store_pc = int(dut.instr_addr.value)
    assert post_store_pc == 0x00000014, (
        f"Expected instr_addr=0x00000014 after SW, got 0x{post_store_pc:08X}"
    )

    dut.instr_data.value = program[post_store_pc]
    await Timer(1, unit="ns")

    trailing_write = int(dut.data_write.value)
    assert trailing_write == 0, (
        f"Expected data_write=0 on trailing non-store instruction, got {trailing_write}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    final_pc = int(dut.instr_addr.value)
    assert final_pc == 0x00000018, (
        f"Expected instr_addr=0x00000018 after trailing instruction, got 0x{final_pc:08X}"
    )
