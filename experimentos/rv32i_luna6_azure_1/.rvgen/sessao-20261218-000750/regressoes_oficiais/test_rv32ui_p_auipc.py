import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def auipc_pc_relative_result_is_stored(dut):
    program = assemble_rv32i(
        """
        addi x0, x0, 0
        auipc x3, 1
        sw x3, 0(x0)
        halt: jal x0, halt
        """
    )

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = program[0]
    dut.data_read_data.value = 0

    Clock(dut.clk, 10, unit="ns").start()
    await Timer(1, unit="ns")

    assert int(dut.instr_addr.value) == 0, (
        f"expected reset PC 0x00000000, observed 0x{int(dut.instr_addr.value):08X}"
    )
    assert int(dut.data_write.value) == 0, (
        f"expected data_write 0 during reset, observed {int(dut.data_write.value)}"
    )

    dut.rst.value = 0
    memory = {}
    expected_pcs = [0, 4, 8, 12]
    next_pcs = [4, 8, 12, 12]

    for expected_pc, expected_next_pc in zip(expected_pcs, next_pcs):
        await Timer(1, unit="ns")
        pc = int(dut.instr_addr.value)
        assert pc == expected_pc, (
            f"expected instruction PC 0x{expected_pc:08X}, observed 0x{pc:08X}"
        )
        assert pc in program, f"no assembled instruction at PC 0x{pc:08X}"
        dut.instr_data.value = program[pc]
        await Timer(1, unit="ns")

        write_req = int(dut.data_write.value)
        if expected_pc == 8:
            assert write_req == 1, (
                f"expected AUIPC-result store at PC 0x00000008, observed data_write={write_req}"
            )
            address = int(dut.data_addr.value)
            width = int(dut.data_width.value)
            write_data = int(dut.data_write_data.value)
            assert address == 0, (
                f"expected store address 0x00000000, observed 0x{address:08X}"
            )
            assert width == 0x2, (
                f"expected word width 0x2, observed 0x{width:X}"
            )
            assert write_data == 0x00001004, (
                f"expected AUIPC result 0x00001004, observed 0x{write_data:08X}"
            )
        else:
            assert write_req == 0, (
                f"expected no store at PC 0x{expected_pc:08X}, observed data_write={write_req}"
            )

        await RisingEdge(dut.clk)
        if write_req:
            memory[address] = write_data
        await Timer(1, unit="ns")

        observed_next_pc = int(dut.instr_addr.value)
        assert observed_next_pc == expected_next_pc, (
            f"expected next PC 0x{expected_next_pc:08X}, "
            f"observed 0x{observed_next_pc:08X}"
        )

    assert memory.get(0) == 0x00001004, (
        f"expected committed word 0x00001004 at address 0x00000000, "
        f"observed 0x{memory.get(0, 0):08X}"
    )
