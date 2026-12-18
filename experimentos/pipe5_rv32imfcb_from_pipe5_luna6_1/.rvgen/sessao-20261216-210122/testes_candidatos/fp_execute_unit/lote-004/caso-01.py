import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


def first_instruction(value):
    if isinstance(value, int):
        return value
    if isinstance(value, bytes):
        if not value:
            raise ValueError("Assembler returned empty instruction bytes")
        return int.from_bytes(value[:4], byteorder="little")
    if isinstance(value, (list, tuple)):
        if not value:
            raise ValueError("Assembler returned an empty instruction sequence")
        return first_instruction(value[0])
    if isinstance(value, dict):
        preferred_keys = (
            "instructions",
            "machine_code",
            "code",
            "text",
            "words",
            "binary",
        )
        for key in preferred_keys:
            if key in value:
                return first_instruction(value[key])
        for item in value.values():
            try:
                return first_instruction(item)
            except (TypeError, ValueError):
                continue
        raise ValueError("Assembler result dictionary contains no instruction")
    raise TypeError(f"Unsupported assembler result type: {type(value).__name__}")


def drive_vector(port, value):
    width = len(port)
    port.value = int(value) & ((1 << width) - 1)


@cocotb.test()
async def non_fp_instruction_has_neutral_response(dut):
    assembled = assemble_rv32imfcb_zicond_zicsr("addi x5, x0, 1")
    instruction = first_instruction(assembled)

    drive_vector(dut.instr, instruction)
    dut.valid.value = 1
    dut.fs_enabled.value = 1
    drive_vector(dut.frm, 0)
    drive_vector(dut.fs1_data, 0x3F800000)
    drive_vector(dut.fs2_data, 0x40000000)
    drive_vector(dut.fs3_data, 0x40400000)
    drive_vector(dut.x_rs1_data, 0x12345678)

    await Timer(1, unit="ns")

    observed = (
        int(dut.result.value),
        int(dut.writes_fp.value),
        int(dut.writes_x.value),
        int(dut.rd_addr.value),
        int(dut.flags.value),
        int(dut.flags_valid.value),
        int(dut.illegal.value),
    )
    expected = (0x00000000, 0, 0, 0, 0, 0, 0)
    assert observed == expected, (
        f"Legal non-FP ADDI should produce neutral outputs: "
        f"expected {expected}, observed {observed}"
    )
