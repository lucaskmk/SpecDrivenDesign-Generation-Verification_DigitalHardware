import cocotb
from cocotb.triggers import Timer


def assemble_rv32i(source):
    """Assemble the ADDI source used by this test."""
    parts = source.replace(",", " ").split()
    if len(parts) != 4 or parts[0].lower() != "addi":
        raise ValueError(f"unsupported RV32I source: {source}")

    def register(token):
        token = token.lower()
        if not token.startswith("x"):
            raise ValueError(f"expected register, got {token}")
        index = int(token[1:])
        if not 0 <= index <= 31:
            raise ValueError(f"register out of range: {token}")
        return index

    rd = register(parts[1])
    rs1 = register(parts[2])
    immediate = int(parts[3], 0)
    if not -2048 <= immediate <= 2047:
        raise ValueError(f"ADDI immediate out of range: {immediate}")

    return (
        ((immediate & 0xFFF) << 20)
        | (rs1 << 15)
        | (rd << 7)
        | 0x13
    )


@cocotb.test()
async def sequential_instruction_advances_pc_by_four(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = assemble_rv32i("addi x0, x0, 0")
    dut.data_read_data.value = 0x00000000

    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0x00000000, (
        f"expected instr_addr 0x00000000 during reset, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )

    dut.rst.value = 0
    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0x00000000, (
        f"expected instr_addr 0x00000000 before the rising edge, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )

    dut.clk.value = 1
    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0x00000004, (
        f"expected instr_addr 0x00000004 after the instruction completes, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )
