import shutil
import struct
import subprocess
import tempfile
from pathlib import Path

import cocotb
from cocotb.triggers import Timer


def assemble_rv32imb_zicond(source):
    """Assemble source and return the words in its ELF .text section."""
    march = "rv32im_zba_zbb_zbs_zicond"
    candidates = []

    for name in ("riscv32-unknown-elf-as", "riscv64-unknown-elf-as"):
        executable = shutil.which(name)
        if executable:
            candidates.append(("as", executable))

    clang = shutil.which("clang")
    if clang:
        candidates.append(("clang", clang))

    errors = []
    with tempfile.TemporaryDirectory() as directory:
        obj = Path(directory) / "program.o"
        assembly = ".text\n.option norvc\n" + source + "\n"

        for kind, executable in candidates:
            if kind == "as":
                command = [
                    executable, f"-march={march}", "-mabi=ilp32",
                    "-o", str(obj), "-",
                ]
            else:
                command = [
                    executable, "--target=riscv32", f"-march={march}",
                    "-mabi=ilp32", "-c", "-x", "assembler",
                    "-o", str(obj), "-",
                ]

            result = subprocess.run(
                command, input=assembly, text=True, capture_output=True
            )
            if result.returncode == 0:
                break
            errors.append(f"{executable}: {result.stderr.strip()}")
        else:
            raise RuntimeError(
                "No suitable RISC-V assembler succeeded: " + "; ".join(errors)
            )

        elf = obj.read_bytes()

    if elf[:6] != b"\x7fELF\x01\x01":
        raise ValueError("Expected a little-endian ELF32 object")

    section_offset = struct.unpack_from("<I", elf, 32)[0]
    section_size, section_count, names_index = struct.unpack_from("<HHH", elf, 46)

    def section(index):
        return struct.unpack_from(
            "<IIIIIIIIII", elf, section_offset + index * section_size
        )

    names_header = section(names_index)
    names = elf[names_header[4]:names_header[4] + names_header[5]]

    for index in range(section_count):
        header = section(index)
        name_start = header[0]
        name_end = names.find(b"\0", name_start)
        if names[name_start:name_end] == b".text":
            text = elf[header[4]:header[4] + header[5]]
            if len(text) % 4:
                raise ValueError("Expected only 32-bit instructions")
            return [
                int.from_bytes(text[i:i + 4], "little")
                for i in range(0, len(text), 4)
            ]

    raise ValueError("Assembler object has no .text section")


def addi_reference(instr):
    """Reference outputs for a supported, valid ADDI."""
    assert (instr & 0x7F) == 0x13 and ((instr >> 12) & 0x7) == 0x0
    imm12 = (instr >> 20) & 0xFFF
    return {
        "rs1_index": (instr >> 15) & 0x1F,
        "rs2_index": (instr >> 20) & 0x1F,
        "rd_index": (instr >> 7) & 0x1F,
        "uses_rs1": 1,
        "uses_rs2": 0,
        "immediate": ((imm12 ^ 0x800) - 0x800) & 0xFFFFFFFF,
        "reg_write": 1,
        "mem_read": 0,
        "mem_write": 0,
        "mem_width": 0x0,
        "load_unsigned": 0,
        "is_div": 0,
    }


@cocotb.test()
async def test_addi_zero_destination_write_control(dut):
    words = assemble_rv32imb_zicond("addi x0, x6, -1")
    assert len(words) == 1, f"Expected one instruction, observed {len(words)}"

    instr = words[0]
    expected = addi_reference(instr)
    assert expected["rd_index"] == 0x0
    assert expected["reg_write"] == 1

    dut.valid.value = 1
    dut.instr.value = instr
    await Timer(1, unit="ns")

    vector_widths = {
        "rs1_index": 2,
        "rs2_index": 2,
        "rd_index": 2,
        "immediate": 8,
        "mem_width": 1,
    }
    for name, value in expected.items():
        observed = int(getattr(dut, name).value)
        if name in vector_widths:
            width = vector_widths[name]
            assert observed == value, (
                f"{name}: expected 0x{value:0{width}X}, "
                f"observed 0x{observed:0{width}X}"
            )
        else:
            assert observed == value, (
                f"{name}: expected {value}, observed {observed}"
            )
