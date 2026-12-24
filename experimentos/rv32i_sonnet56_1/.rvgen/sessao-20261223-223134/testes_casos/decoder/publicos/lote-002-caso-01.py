import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def raw_field_outputs_follow_their_own_instruction_fields(dut):
    """rs1_addr, rs2_addr, rd_addr and funct3 each copy their own field of instr."""
    # Distinct non-zero registers and a non-zero funct3 (SLTU is 0x3) make a
    # swapped or misaligned field observable.
    program = assemble_rv32i("sltu x13, x22, x27")
    instr = program[0]

    dut.instr.value = instr
    await Timer(1, unit="ns")

    expected_outputs = (
        ("rs1_addr", dut.rs1_addr, 22),
        ("rs2_addr", dut.rs2_addr, 27),
        ("rd_addr", dut.rd_addr, 13),
        ("funct3", dut.funct3, 0x3),
    )
    for name, port, expected in expected_outputs:
        observed = int(port.value)
        assert observed == expected, (
            f"instr=0x{instr:08X} output {name}: "
            f"expected 0x{expected:02X}, observed 0x{observed:02X}"
        )
