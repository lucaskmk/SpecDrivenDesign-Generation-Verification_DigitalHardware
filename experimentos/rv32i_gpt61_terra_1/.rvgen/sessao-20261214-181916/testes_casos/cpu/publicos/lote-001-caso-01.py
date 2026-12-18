import shutil
import struct
import subprocess
import tempfile
from pathlib import Path

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


def assemble_rv32i(source):
    """Assemble one RV32I instruction and return its 32-bit word."""
    with tempfile.TemporaryDirectory() as directory:
        source_path = Path(directory) / "program.s"
        object_path = Path(directory) / "program.o"
        source_path.write_text(".text\n.option norvc\n" + source + "\n")

        commands = []
        for name in (
            "riscv64-unknown-elf-as",
            "riscv32-unknown-elf-as",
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
                "-x", "assembler", "-c", str(source_path),
                "-o", str(object_path),
            ])

        for command in commands:
            result = subprocess.run(command, capture_output=True, text=True)
            if result.returncode == 0:
                break
        else:
            raise RuntimeError("No available assembler could assemble RV32I source")

        elf = object_path.read_bytes()
        section_offset = struct.unpack_from("<I", elf, 32)[0]
        entry_size, section_count, names_index = struct.unpack_from("<HHH", elf, 46)

        def section(index):
            return struct.unpack_from("<10I", elf, section_offset + index * entry_size)

        names_section = section(names_index)
        names = elf[names_section[4]:names_section[4] + names_section[5]]
        for index in range(section_count):
            header = section(index)
            name_end = names.find(b"\0", header[0])
            if names[header[0]:name_end] == b".text":
                text = elf[header[4]:header[4] + header[5]]
                if len(text) != 4:
                    raise ValueError("Expected exactly one RV32I instruction")
                return int.from_bytes(text, "little")
        raise ValueError("Assembler output has no .text section")


@cocotb.test()
async def test_addi_advances_pc(dut):
    instruction = assemble_rv32i("addi x0, x0, 0")

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = instruction
    dut.data_read_data.value = 0x00000000

    cocotb.start_soon(Clock(dut.clk, 100, unit="ns").start(start_high=False))
    await Timer(2, unit="ns")
    dut.rst.value = 0

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    observed = int(dut.instr_addr.value)
    assert observed == 0x00000004, (
        f"Expected instr_addr 0x00000004, observed 0x{observed:08X}"
    )
