import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32imcb_zicond_zicsr


@cocotb.test()
async def test_cpu_zicsr_csrrw_writeback(dut):
    """Verify CSRRW updates mscratch and routes prior CSR value via wb_sel to rd."""
    first_operand = 0x00000155
    base_address = 0x00000100
    word_width = 0x2

    program = assemble_rv32imcb_zicond_zicsr(
        """
        addi x1, x0, 341
        addi x2, x0, 682
        addi x3, x0, 256
        csrrw x0, mscratch, x1
        csrrw x4, mscratch, x2
        sw x4, 0(x3)
        halt: jal x0, halt
        """
    )

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = program[0x00000000]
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
    await Timer(1, unit="ns")

    sequential_pcs = [
        0x00000000,
        0x00000004,
        0x00000008,
        0x0000000C,
        0x00000010,
        0x00000014,
    ]
    store_pc = 0x00000014
    halt_pc = 0x00000018

    for expected_pc in sequential_pcs:
        observed_pc = int(dut.instr_addr.value)
        assert observed_pc == expected_pc, (
            f"Expected instr_addr=0x{expected_pc:08X}, got 0x{observed_pc:08X}"
        )

        dut.instr_data.value = program[observed_pc]
        await Timer(1, unit="ns")

        observed_write = int(dut.data_write.value)
        if observed_pc == store_pc:
            assert observed_write == 1, (
                f"Expected data_write=1 during witness store at 0x{store_pc:08X}, "
                f"got {observed_write}"
            )
            observed_width = int(dut.data_width.value)
            assert observed_width == word_width, (
                f"Expected data_width=0x{word_width:X} during witness store, "
                f"got 0x{observed_width:X}"
            )
            observed_addr = int(dut.data_addr.value)
            assert observed_addr == base_address, (
                f"Expected data_addr=0x{base_address:08X} during witness store, "
                f"got 0x{observed_addr:08X}"
            )
            observed_data = int(dut.data_write_data.value)
            assert observed_data == first_operand, (
                f"Expected data_write_data=0x{first_operand:08X} from mscratch "
                f"via rd, got 0x{observed_data:08X}"
            )
        else:
            assert observed_write == 0, (
                f"Expected data_write=0 at PC 0x{observed_pc:08X}, "
                f"got {observed_write}"
            )

        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

    for cycle in range(3):
        observed_pc = int(dut.instr_addr.value)
        assert observed_pc == halt_pc, (
            f"Expected halt instr_addr=0x{halt_pc:08X} on cycle {cycle}, "
            f"got 0x{observed_pc:08X}"
        )

        dut.instr_data.value = program[halt_pc]
        await Timer(1, unit="ns")

        observed_write = int(dut.data_write.value)
        assert observed_write == 0, (
            f"Expected data_write=0 in halt loop on cycle {cycle}, "
            f"got {observed_write}"
        )

        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        held_pc = int(dut.instr_addr.value)
        assert held_pc == halt_pc, (
            f"Expected instr_addr to remain 0x{halt_pc:08X} in halt loop, "
            f"got 0x{held_pc:08X}"
        )
