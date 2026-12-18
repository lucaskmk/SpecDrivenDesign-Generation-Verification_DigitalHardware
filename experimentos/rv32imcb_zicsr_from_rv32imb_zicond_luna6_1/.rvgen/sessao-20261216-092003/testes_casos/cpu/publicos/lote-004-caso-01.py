import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imcb_zicond_zicsr


@cocotb.test()
async def test_jal_to_own_address_keeps_pc_unchanged(dut):
    program = assemble_rv32imcb_zicond_zicsr(
        "loop:\n"
        "jal x0, loop"
    )

    dut.clk.value = 0
    dut.rst.value = 0
    dut.instr_data.value = program[0x00000000]
    dut.data_read_data.value = 0x00000000

    # Assert asynchronous reset between clock edges.
    dut.rst.value = 1
    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0x00000000, (
        f"expected instr_addr=0x00000000 during reset, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )
    assert int(dut.data_write.value) == 0, (
        f"expected data_write=0 during reset, observed "
        f"{int(dut.data_write.value)}"
    )

    dut.rst.value = 0
    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0x00000000, (
        f"expected instr_addr=0x00000000 before the instruction edge, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )

    # Fetch the assembled 32-bit JAL at the current public PC.
    pc_before = int(dut.instr_addr.value)
    assert pc_before in program, (
        f"expected assembled instruction at PC 0x{pc_before:08X}"
    )
    dut.instr_data.value = program[pc_before]
    await Timer(1, unit="ns")

    dut.clk.value = 1
    await Timer(1, unit="ns")

    pc_after = int(dut.instr_addr.value)
    assert pc_after == pc_before, (
        f"expected JAL target to keep instr_addr at 0x{pc_before:08X}, "
        f"observed 0x{pc_after:08X}"
    )
