import shutil
import struct
import subprocess
import tempfile
from pathlib import Path

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


def assemble_rv32imb_zicond(source):
    """Assemble the RV32I source used by this test and return its text word."""
    assemblers = (
        ("riscv32-unknown-elf-as", False),
        ("riscv64-unknown-elf-as", False),
        ("riscv64-linux-gnu-as", False),
        ("clang", True),
    )

    with tempfile.TemporaryDirectory() as directory:
        source_path = Path(directory) / "program.s"
        object_path = Path(directory) / "program.o"
        source_path.write_text(".text\n.option norvc\n" + source + "\n")

        errors = []
        for name, is_clang in assemblers:
            executable = shutil.which(name)
            if executable is None:
                continue
            if is_clang:
                command = [
                    executable, "--target=riscv32", "-march=rv32i",
                    "-mabi=ilp32", "-c", str(source_path), "-o", str(object_path),
                ]
            else:
                command = [
                    executable, "-march=rv32i", "-mabi=ilp32",
                    str(source_path), "-o", str(object_path),
                ]
            result = subprocess.run(command, capture_output=True, text=True)
            if result.returncode == 0:
                break
            errors.append(f"{name}: {result.stderr}")
        else:
            raise RuntimeError("No usable RISC-V assembler: " + "; ".join(errors))

        elf = object_path.read_bytes()
        if elf[:6] != b"\x7fELF\x01\x01":
            raise ValueError("Expected a little-endian ELF32 object")

        header = struct.unpack_from("<16sHHIIIIIHHHHHH", elf)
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
            end = strings.find(b"\x00", entry[0])
            if strings[entry[0]:end] == b".text":
                text = elf[entry[4]:entry[4] + entry[5]]
                if len(text) != 4:
                    raise ValueError(f"Expected one instruction, got {len(text)} bytes")
                return int.from_bytes(text, "little")
        raise ValueError("Assembler output has no .text section")


@cocotb.test()
async def test_sequential_pc_advancement(dut):
    instruction = assemble_rv32imb_zicond("addi x1, x0, 1")

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = instruction
    dut.data_read_data.value = 0x00000000
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start(start_high=False))

    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    observed = dut.instr_addr.value
    assert observed.is_resolvable and int(observed) == 0x00000000, (
        f"Expected instr_addr 0x00000000 before execution, observed {observed}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    observed = dut.instr_addr.value
    assert observed.is_resolvable and int(observed) == 0x00000004, (
        f"Expected instr_addr 0x00000004 after one rising edge, observed {observed}"
    )
