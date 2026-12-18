import cocotb
from cocotb.triggers import Timer


def assemble_rv32i(source):
    """Assemble the ADDI instruction used by this test from legal source."""
    words = []
    for line in source.splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue

        mnemonic, operands = line.split(None, 1)
        fields = [field.strip() for field in operands.split(",")]
        if mnemonic.lower() != "addi" or len(fields) != 3:
            raise ValueError(f"unsupported assembly source: {line}")

        rd = int(fields[0].lower().removeprefix("x"))
        rs1 = int(fields[1].lower().removeprefix("x"))
        immediate = int(fields[2], 0)
        if not (0 <= rd < 32 and 0 <= rs1 < 32):
            raise ValueError(f"register out of range: {line}")
        if not (-2048 <= immediate <= 2047):
            raise ValueError(f"ADDI immediate out of range: {line}")

        word = (
            ((immediate & 0xFFF) << 20)
            | (rs1 << 15)
            | (rd << 7)
            | 0x13
        )
        words.append(word)

    return words


@cocotb.test()
async def async_reset_clears_nonzero_pc_while_clock_is_high(dut):
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0
    dut.data_read_data.value = 0

    instruction = assemble_rv32i("addi x1, x0, 1")[0]
    dut.instr_data.value = instruction
    await Timer(1, unit="ns")

    dut.rst.value = 0
    dut.clk.value = 1
    await Timer(1, unit="ns")

    observed_pc = int(dut.instr_addr.value)
    assert observed_pc == 0x00000004, (
        f"expected instr_addr 0x00000004 before reset, "
        f"observed 0x{observed_pc:08X}"
    )

    dut.rst.value = 1
    await Timer(1, unit="ns")

    observed_pc = int(dut.instr_addr.value)
    assert observed_pc == 0x00000000, (
        f"expected instr_addr 0x00000000 immediately after reset assertion, "
        f"observed 0x{observed_pc:08X}"
    )
