import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_noncompressed_addi_passthrough(dut):
    # addi x10, x10, 1
    program_bytes = bytes.fromhex("13 05 15 00")
    assert len(program_bytes) == 4, (
        f"Expected 4 instruction bytes, observed {len(program_bytes)}"
    )

    program = [
        int.from_bytes(program_bytes[i:i + 4], "little")
        for i in range(0, len(program_bytes), 4)
    ]
    assert len(program) == 1, f"Expected 1 instruction, observed {len(program)}"
    instruction = program[0]

    dut.instr_in.value = instruction
    await Timer(1, unit="ns")

    observed = int(dut.instr_out.value)
    assert observed == instruction, (
        f"Expected instr_out=0x{instruction:08X}, observed 0x{observed:08X}"
    )

    compressed = int(dut.is_compressed.value)
    assert compressed == 0, f"Expected is_compressed=0, observed {compressed}"

    illegal = int(dut.illegal.value)
    assert illegal == 0, f"Expected illegal=0, observed {illegal}"
