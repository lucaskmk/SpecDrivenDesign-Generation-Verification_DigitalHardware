import shutil
import struct
import subprocess
import tempfile
from pathlib import Path

import cocotb
from cocotb.triggers import Timer


def assemble_rv32imfcb_zicond_zicsr(source):
    """Assemble source and return the bytes of its ELF .text section."""
    arch = "rv32imfcb_zicond_zicsr"
    candidates = []

    for name in ("riscv32-unknown-elf-as", "riscv64-unknown-elf-as",
                 "riscv64-linux-gnu-as"):
        if shutil.which(name):
            candidates.append([name, f"-march={arch}", "-mabi=ilp32"])

    if shutil.which("clang"):
        candidates.append([
            "clang", "--target=riscv32", f"-march={arch}",
            "-mabi=ilp32", "-c", "-x", "assembler"
        ])

    errors = []
    with tempfile.TemporaryDirectory() as directory:
        source_path = Path(directory) / "test.s"
        object_path = Path(directory) / "test.o"
        source_path.write_text(".option norvc\n.text\n" + source + "\n")

        for command in candidates:
            result = subprocess.run(
                command + [str(source_path), "-o", str(object_path)],
                capture_output=True,
                text=True,
                check=False,
            )
            if result.returncode == 0:
                elf = object_path.read_bytes()
                break
            errors.append(result.stderr.strip())
        else:
            raise RuntimeError(
                "No usable RV32 assembler found: " + "; ".join(errors)
            )

    if elf[:6] != b"\x7fELF\x01\x01":
        raise ValueError("Assembler did not produce a little-endian ELF32 object")

    section_offset = struct.unpack_from("<I", elf, 32)[0]
    section_size, section_count, names_index = struct.unpack_from(
        "<HHH", elf, 46
    )

    def section(index):
        return struct.unpack_from(
            "<IIIIIIIIII", elf, section_offset + index * section_size
        )

    names_section = section(names_index)
    names = elf[names_section[4]:names_section[4] + names_section[5]]
    for index in range(section_count):
        header = section(index)
        name_start = header[0]
        name_end = names.find(b"\x00", name_start)
        if names[name_start:name_end] == b".text":
            return elf[header[4]:header[4] + header[5]]

    raise ValueError("Assembler output has no .text section")


@cocotb.test()
async def test_addi_first_source_is_integer(dut):
    code = assemble_rv32imfcb_zicond_zicsr("addi x5, x7, 1")
    if len(code) != 4:
        raise ValueError(f"Expected one 32-bit instruction, got {len(code)} bytes")

    dut.valid.value = 1
    dut.instr.value = int.from_bytes(code, byteorder="little")
    await Timer(1, unit="ns")

    observed = int(dut.src1_kind.value)
    assert observed == 0x1, (
        f"Expected integer source kind 0x1, observed 0x{observed:X}"
    )
