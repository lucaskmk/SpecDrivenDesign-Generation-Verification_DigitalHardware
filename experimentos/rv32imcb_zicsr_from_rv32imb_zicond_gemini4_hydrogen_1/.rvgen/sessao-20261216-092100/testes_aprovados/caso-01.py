import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer

from rvgen.riscv_asm import assemble_rv32imcb_zicond_zicsr


@cocotb.test()
async def test_cpu_ecall_trap_redirect_mtvec(dut):
    """Verify ECALL at a non-zero PC redirects execution to mtvec with data_write low."""
    program = assemble_rv32imcb_zicond_zicsr(
        "addi x1, x0, 16\n"
        "csrrw x0, mtvec, x1\n"
        "ecall\n"
        "addi x2, x0, 1\n"
        "trap_handler: jal x0, trap_handler"
    )

    setup_pcs = (0x00000000, 0x00000004)
    ecall_pc = 0x00000008
    fallthrough_pc = 0x0000000C
    handler_pc = 0x00000010

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = program[0x00000000] & 0xFFFFFFFF
    dut.data_read_data.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0x00000000, (
        f"Expected instr_addr=0x00000000 during reset, "
        f"got 0x{int(dut.instr_addr.value):08X}"
    )
    assert int(dut.data_write.value) == 0, (
        f"Expected data_write=0 during reset, got {int(dut.data_write.value)}"
    )

    await FallingEdge(dut.clk)
    dut.rst.value = 0
    await Timer(1, unit="ns")

    for expected_pc in setup_pcs:
        observed_pc = int(dut.instr_addr.value)
        assert observed_pc == expected_pc, (
            f"Expected setup instr_addr=0x{expected_pc:08X}, got 0x{observed_pc:08X}"
        )
        dut.instr_data.value = program[observed_pc] & 0xFFFFFFFF
        await Timer(1, unit="ns")
        assert int(dut.data_write.value) == 0, (
            f"Expected data_write=0 at setup PC=0x{observed_pc:08X}, "
            f"got {int(dut.data_write.value)}"
        )
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

    observed_pc = int(dut.instr_addr.value)
    assert observed_pc == ecall_pc, (
        f"Expected ECALL instr_addr=0x{ecall_pc:08X}, got 0x{observed_pc:08X}"
    )
    dut.instr_data.value = program[ecall_pc] & 0xFFFFFFFF
    await Timer(1, unit="ns")
    assert int(dut.data_write.value) == 0, (
        f"Expected data_write=0 during ECALL cycle at PC=0x{ecall_pc:08X}, "
        f"got {int(dut.data_write.value)}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    post_ecall_pc = int(dut.instr_addr.value)
    assert post_ecall_pc == handler_pc, (
        f"Expected ECALL to redirect instr_addr to mtvec=0x{handler_pc:08X} "
        f"instead of sequential fall-through 0x{fallthrough_pc:08X}, "
        f"got 0x{post_ecall_pc:08X}"
    )

    for cycle in range(3):
        observed_pc = int(dut.instr_addr.value)
        assert observed_pc == handler_pc, (
            f"Expected trap-handler self-loop instr_addr=0x{handler_pc:08X} "
            f"on cycle {cycle}, got 0x{observed_pc:08X}"
        )
        dut.instr_data.value = program[handler_pc] & 0xFFFFFFFF
        await Timer(1, unit="ns")
        assert int(dut.data_write.value) == 0, (
            f"Expected data_write=0 in trap-handler self-loop on cycle {cycle}, "
            f"got {int(dut.data_write.value)}"
        )
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
