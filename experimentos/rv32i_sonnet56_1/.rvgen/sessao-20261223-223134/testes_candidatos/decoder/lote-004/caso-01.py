import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def store_opcode_selects_store_control_flags(dut):
    """A store-class opcode selects the STORE control flags."""
    program = assemble_rv32i("sw x5, 4(x2)")
    instr = program[0]

    dut.instr.value = instr
    await Timer(1, unit="ns")

    expected_flags = (
        ("mem_write", dut.mem_write, 1),
        ("is_mem", dut.is_mem, 1),
        ("reg_write", dut.reg_write, 0),
        ("is_branch", dut.is_branch, 0),
        ("is_jal", dut.is_jal, 0),
        ("is_jalr", dut.is_jalr, 0),
    )

    for name, port, expected in expected_flags:
        observed = int(port.value)
        assert observed == expected, (
            f"instr=0x{instr:08X} output {name}: "
            f"expected {expected}, observed {observed}"
        )
