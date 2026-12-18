import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imb_zicond


@cocotb.test()
async def test_reset_holds_fetch_address_across_rising_edge(dut):
    source = "\n".join(["addi x0, x0, 0"] * 4)
    program_words = assemble_rv32imb_zicond(source)
    assert len(program_words) == 4, (
        f"expected 4 assembled NOP instructions, observed {len(program_words)}"
    )
    program = {index * 4: word for index, word in enumerate(program_words)}

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = program[0]
    dut.data_read_data.value = 0x00000000

    await Timer(1, unit="ns")
    observed = int(dut.instr_addr.value)
    assert observed == 0x00000000, (
        f"expected reset instr_addr 0x00000000, observed 0x{observed:08X}"
    )

    dut.instr_data.value = program.get(int(dut.instr_addr.value), program[0])
    dut.clk.value = 1
    await Timer(1, unit="ns")

    observed = int(dut.instr_addr.value)
    assert observed == 0x00000000, (
        f"expected instr_addr 0x00000000 while reset remained asserted across a rising edge, "
        f"observed 0x{observed:08X}"
    )
