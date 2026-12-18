import shutil
import struct
import subprocess
import tempfile
from pathlib import Path

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer


def assemble_rv32i(source):
    """Assemble one RV32I instruction and return its 32-bit word."""
    with tempfile.TemporaryDirectory() as directory:
        source_path = Path(directory) / "instruction.s"
        object_path = Path(directory) / "instruction.o"
        source_path.write_text(".text\n.option norvc\n" + source + "\n")

        commands = []
        for name in (
            "riscv32-unknown-elf-as",
            "riscv64-unknown-elf-as",
            "riscv64-linux-gnu-as",
        ):
            executable = shutil.which(name)
            if executable:
                commands.append([
                    executable, "-march=rv32i", "-mabi=ilp32",
                    "-o", str(object_path), str(source_path),
                ])

        clang = shutil.which("clang")
        if clang:
            commands.append([
                clang, "--target=riscv32", "-march=rv32i", "-mabi=ilp32",
                "-c", "-x", "assembler", "-o", str(object_path),
                str(source_path),
            ])

        errors = []
        for command in commands:
            result = subprocess.run(command, capture_output=True, text=True)
            if result.returncode == 0:
                break
            errors.append(result.stderr)
        else:
            raise RuntimeError("No usable RV32I assembler: " + "\n".join(errors))

        elf = object_path.read_bytes()
        header = struct.unpack_from("<16sHHIIIIIHHHHHH", elf)
        if header[0][:6] != b"\x7fELF\x01\x01":
            raise RuntimeError("Assembler did not produce a little-endian ELF32 object")

        section_offset = header[6]
        section_size = header[11]
        section_count = header[12]
        string_index = header[13]

        def section(index):
            return struct.unpack_from(
                "<IIIIIIIIII", elf, section_offset + index * section_size
            )

        strings_section = section(string_index)
        strings = elf[
            strings_section[4]:strings_section[4] + strings_section[5]
        ]

        for index in range(section_count):
            entry = section(index)
            name_start = entry[0]
            name_end = strings.find(b"\x00", name_start)
            if strings[name_start:name_end] == b".text":
                text = elf[entry[4]:entry[4] + entry[5]]
                if len(text) != 4:
                    raise RuntimeError("Expected exactly one 32-bit instruction")
                return int.from_bytes(text, "little")

        raise RuntimeError("Assembler object has no .text section")


@cocotb.test()
async def test_word_store_write_enable(dut):
    store = assemble_rv32i("sw x0, 0(x0)")

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = store
    dut.data_read_data.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 100, unit="ns").start(start_high=False))
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    observed = int(dut.data_write.value)
    assert observed == 1, f"Expected data_write 1, observed {observed}"
