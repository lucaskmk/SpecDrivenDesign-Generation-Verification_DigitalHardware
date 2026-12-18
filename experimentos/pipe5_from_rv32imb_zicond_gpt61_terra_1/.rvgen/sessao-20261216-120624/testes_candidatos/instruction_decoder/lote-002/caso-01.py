import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32imb_zicond


@cocotb.test()
async def test_addi_uses_x0_as_source(dut):
    program = assemble_rv32imb_zicond("addi x5, x0, -1")
    instruction = program[0]

    dut.valid.value = 1
    dut.instr.value = instruction
    await Timer(1, unit="ns")

    expected = {
        "rs1_index": 0x00,
        "rs2_index": 0x1F,
        "rd_index": 0x05,
        "uses_rs1": 1,
        "uses_rs2": 0,
        "immediate": 0xFFFFFFFF,
        "reg_write": 1,
        "mem_read": 0,
        "mem_write": 0,
        "mem_width": 0x0,
        "load_unsigned": 0,
        "is_div": 0,
    }

    for name, value in expected.items():
        observed = int(getattr(dut, name).value)
        assert observed == value, (
            f"{name}: expected 0x{value:X}, observed 0x{observed:X}"
        )
