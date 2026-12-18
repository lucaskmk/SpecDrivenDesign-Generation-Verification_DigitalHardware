import shutil
import struct
import subprocess
import tempfile
from pathlib import Path

import cocotb
from cocotb.triggers import Timer


def assemble_rv32imb_zicond(source):
    """Assemble source and return its single instruction as a 32-bit integer."""
    with tempfile.TemporaryDirectory() as directory:
        source_path = Path(directory) / "instruction.s"
        object_path = Path(directory) / "instruction.o"
        source_path.write_text(".text\n.option norvc\n" + source + "\n")

        commands = []
        for name in ("riscv64-unknown-elf-as", "riscv32-unknown-elf-as",
                     "riscv64-linux-gnu-as"):
            assembler = shutil.which(name)
            if assembler:
                commands.append([
                    assembler, "-march=rv32im_zba_zbb_zbs_zicond",
                    "-mabi=ilp32", "-o", str(object_path), str(source_path),
                ])
        clang = shutil.which("clang")
        if clang:
            commands.append([
                clang, "--target=riscv32", "-march=rv32im_zba_zbb_zbs_zicond",
                "-mabi=ilp32", "-c", "-x", "assembler",
                "-o", str(object_path), str(source_path),
            ])

        errors = []
        for command in commands:
            completed = subprocess.run(command, capture_output=True, text=True)
            if completed.returncode == 0:
                break
            errors.append(completed.stderr)
        else:
            raise RuntimeError("No suitable RISC-V assembler: " + "\n".join(errors))

        elf = object_path.read_bytes()
        if elf[:6] != b"\x7fELF\x01\x01":
            raise ValueError("Expected a little-endian ELF32 object")

        section_offset = struct.unpack_from("<I", elf, 32)[0]
        section_size, section_count, names_index = struct.unpack_from("<HHH", elf, 46)

        def section(index):
            return struct.unpack_from(
                "<IIIIIIIIII", elf, section_offset + index * section_size
            )

        names_section = section(names_index)
        names = elf[names_section[4]:names_section[4] + names_section[5]]
        for index in range(section_count):
            header = section(index)
            name_end = names.find(b"\0", header[0])
            if names[header[0]:name_end] == b".text":
                text = elf[header[4]:header[4] + header[5]]
                if len(text) != 4:
                    raise ValueError("Expected exactly one 32-bit instruction")
                return int.from_bytes(text, "little")

        raise ValueError("Assembler output has no .text section")


@cocotb.test()
async def test_sub_register_operands(dut):
    first = 0x00000007
    second = 0x00000005
    dut.instr.value = assemble_rv32imb_zicond("sub x3, x1, x2")
    dut.rs1_data.value = first
    dut.rs2_data.value = second

    await Timer(1, unit="ns")

    expected = (first - second) & 0xFFFFFFFF
    observed = int(dut.result.value)
    assert observed == expected, (
        f"Expected 0x{expected:08X}, observed 0x{observed:08X}"
    )
