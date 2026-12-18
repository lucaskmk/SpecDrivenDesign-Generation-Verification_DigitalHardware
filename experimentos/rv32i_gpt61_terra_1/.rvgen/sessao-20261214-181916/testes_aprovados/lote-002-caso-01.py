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
        source_path = Path(directory) / "program.s"
        object_path = Path(directory) / "program.o"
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
                "-c", "-o", str(object_path), str(source_path),
            ])

        for command in commands:
            result = subprocess.run(command, capture_output=True, text=True)
            if result.returncode == 0:
                break
        else:
            raise RuntimeError("No available assembler could assemble RV32I source")

        elf = object_path.read_bytes()
        header = struct.unpack_from("<16sHHIIIIIHHHHHH", elf)
        if header[0][:6] != b"\x7fELF\x01\x01":
            raise RuntimeError("Expected a little-endian ELF32 object")

        section_offset, section_size, section_count, names_index = (
            header[6], header[11], header[12], header[13]
        )

        def section(index):
            return struct.unpack_from(
                "<IIIIIIIIII", elf, section_offset + index * section_size
            )

        names_section = section(names_index)
        names = elf[names_section[4]:names_section[4] + names_section[5]]
        for index in range(section_count):
            entry = section(index)
            name_end = names.find(b"\0", entry[0])
            if names[entry[0]:name_end] == b".text":
                text = elf[entry[4]:entry[4] + entry[5]]
                if len(text) != 4:
                    raise RuntimeError("Expected exactly one 32-bit instruction")
                return int.from_bytes(text, "little")

        raise RuntimeError("Assembler output has no .text section")


@cocotb.test()
async def test_addi_does_not_enable_store(dut):
    instruction = assemble_rv32i("addi x0, x0, 1")

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = instruction
    dut.data_read_data.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 100, unit="ns").start(start_high=False))
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    observed = int(dut.data_write.value)
    assert observed == 0, f"Expected data_write 0, observed {observed}"
