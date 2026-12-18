import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_sltu_unsigned_comparison_writes_one(dut):
    program = assemble_rv32i(
        """
        lui x2, 0xffff8
        sltu x3, x0, x2
        sw x3, 0(x0)
    halt: jal x0, halt
        """
    )

    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000
    clock = Clock(dut.clk, 10, unit="ns")
    clock.start(start_high=False)

    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0x00000000, (
        f"expected reset PC 0x00000000, observed 0x{int(dut.instr_addr.value):08X}"
    )
    assert int(dut.data_write.value) == 0, (
        f"expected data_write 0, observed {int(dut.data_write.value)}"
    )

    await FallingEdge(dut.clk)
    dut.rst.value = 0

    expected_pcs = [0x00000000, 0x00000004, 0x00000008, 0x0000000C]
    memory = {0x00000000: 0x00000000}

    for pc in expected_pcs:
        observed_pc = int(dut.instr_addr.value)
        assert observed_pc == pc, (
            f"expected instruction address 0x{pc:08X}, observed 0x{observed_pc:08X}"
        )

        dut.instr_data.value = program[pc]
        dut.data_read_data.value = memory.get(
            int(dut.data_addr.value) & 0xFFFFFFFC, 0x00000000
        )
        await Timer(1, unit="ns")

        if pc == 0x00000008:
            assert int(dut.data_write.value) == 1, (
                f"expected data_write 1, observed {int(dut.data_write.value)}"
            )
            assert int(dut.data_addr.value) == 0x00000000, (
                f"expected data_addr 0x00000000, observed 0x{int(dut.data_addr.value):08X}"
            )
            assert int(dut.data_width.value) == 0x2, (
                f"expected data_width 0x2, observed 0x{int(dut.data_width.value):X}"
            )
            assert int(dut.data_write_data.value) == 0x00000001, (
                "expected data_write_data 0x00000001, "
                f"observed 0x{int(dut.data_write_data.value):08X}"
            )

        await RisingEdge(dut.clk)
        if pc == 0x00000008:
            memory[0x00000000] = int(dut.data_write_data.value) & 0xFFFFFFFF
        await Timer(1, unit="ns")

    assert memory[0x00000000] == 0x00000001, (
        f"expected committed word 0x00000001, observed 0x{memory[0x00000000]:08X}"
    )
    assert int(dut.instr_addr.value) == 0x0000000C, (
        f"expected halt PC 0x0000000C, observed 0x{int(dut.instr_addr.value):08X}"
    )
