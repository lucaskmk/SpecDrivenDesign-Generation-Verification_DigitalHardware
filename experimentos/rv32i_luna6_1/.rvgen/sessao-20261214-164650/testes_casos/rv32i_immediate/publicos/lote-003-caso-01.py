import shutil
import subprocess
import tempfile
from pathlib import Path

import cocotb
from cocotb.triggers import Timer


def assemble_rv32i(source):
    """Assemble RV32I source with an installed GNU RISC-V toolchain."""
    toolchain_pairs = (
        ("riscv64-unknown-elf-as", "riscv64-unknown-elf-objcopy"),
        ("riscv32-unknown-elf-as", "riscv32-unknown-elf-objcopy"),
        ("riscv64-linux-gnu-as", "riscv64-linux-gnu-objcopy"),
        ("riscv32-linux-gnu-as", "riscv32-linux-gnu-objcopy"),
    )

    tools = None
    for assembler_name, objcopy_name in toolchain_pairs:
        assembler = shutil.which(assembler_name)
        objcopy = shutil.which(objcopy_name)
        if assembler and objcopy:
            tools = (assembler, objcopy)
            break

    if tools is None:
        raise RuntimeError("An RV32 GNU assembler and matching objcopy are required")

    assembler, objcopy = tools
    with tempfile.TemporaryDirectory() as temporary_directory:
        directory = Path(temporary_directory)
        source_path = directory / "program.s"
        object_path = directory / "program.o"
        binary_path = directory / "program.bin"
        source_path.write_text(source)

        subprocess.run(
            [
                assembler,
                "-march=rv32i",
                "-mabi=ilp32",
                "-o",
                str(object_path),
                str(source_path),
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        subprocess.run(
            [
                objcopy,
                "-O",
                "binary",
                "--only-section=.text",
                str(object_path),
                str(binary_path),
            ],
            check=True,
            capture_output=True,
            text=True,
        )

        binary = binary_path.read_bytes()

    if len(binary) != 8:
        raise AssertionError(
            f"expected 8 assembled bytes for two ADDI instructions, observed {len(binary)}"
        )

    return [
        int.from_bytes(binary[offset : offset + 4], byteorder="little")
        for offset in (0, 4)
    ]


def sign_extend(value, width):
    sign_bit = 1 << (width - 1)
    return (value ^ sign_bit) - sign_bit


def immediate_oracle(instr):
    imm_i = sign_extend((instr >> 20) & 0xFFF, 12)

    imm_s_bits = (((instr >> 25) & 0x7F) << 5) | ((instr >> 7) & 0x1F)
    imm_s = sign_extend(imm_s_bits, 12)

    imm_b_bits = (
        (((instr >> 31) & 0x1) << 12)
        | (((instr >> 7) & 0x1) << 11)
        | (((instr >> 25) & 0x3F) << 5)
        | (((instr >> 8) & 0xF) << 1)
    )
    imm_b = sign_extend(imm_b_bits, 13)

    imm_u = instr & 0xFFFFF000

    imm_j_bits = (
        (((instr >> 31) & 0x1) << 20)
        | (((instr >> 12) & 0xFF) << 12)
        | (((instr >> 20) & 0x1) << 11)
        | (((instr >> 21) & 0x3FF) << 1)
    )
    imm_j = sign_extend(imm_j_bits, 21)

    return tuple(value & 0xFFFFFFFF for value in (imm_i, imm_s, imm_b, imm_u, imm_j))


@cocotb.test()
async def test_instr_bit_7_routes_to_s_and_b_immediates(dut):
    # The ADDI pair has the same source register and immediate. Only rd's
    # least significant bit differs, providing the witness for instr[7].
    instructions = assemble_rv32i(
        """
        .text
        .option norvc
        addi x2, x5, 17
        addi x3, x5, 17
        """
    )
    instr_a, instr_b = instructions

    assert instr_a ^ instr_b == 0x00000080, (
        f"expected assembled instructions to differ only by 0x00000080, "
        f"observed XOR 0x{instr_a ^ instr_b:08X}"
    )

    outputs = (dut.imm_i, dut.imm_s, dut.imm_b, dut.imm_u, dut.imm_j)
    names = ("imm_i", "imm_s", "imm_b", "imm_u", "imm_j")
    observed_by_instruction = []

    for instr in instructions:
        dut.instr.value = instr
        await Timer(1, unit="ns")

        observed = tuple(int(output.value) for output in outputs)
        expected = immediate_oracle(instr)
        assert observed == expected, (
            f"instr 0x{instr:08X}: expected "
            f"{dict(zip(names, (f'0x{x:08X}' for x in expected)))}, observed "
            f"{dict(zip(names, (f'0x{x:08X}' for x in observed)))}"
        )
        observed_by_instruction.append(observed)

    observed_a, observed_b = observed_by_instruction
    expected_differences = (0, 0x00000001, 0x00000800, 0, 0)
    actual_differences = tuple(a ^ b for a, b in zip(observed_a, observed_b))

    assert actual_differences == expected_differences, (
        f"expected output XORs "
        f"{dict(zip(names, (f'0x{x:08X}' for x in expected_differences)))}, "
        f"observed "
        f"{dict(zip(names, (f'0x{x:08X}' for x in actual_differences)))}"
    )
