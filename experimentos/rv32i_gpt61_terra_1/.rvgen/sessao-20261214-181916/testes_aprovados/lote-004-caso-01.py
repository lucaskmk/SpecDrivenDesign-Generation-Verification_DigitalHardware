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
    assemblers = (
        ("riscv64-unknown-elf-as", "as"),
        ("riscv32-unknown-elf-as", "as"),
        ("riscv64-linux-gnu-as", "as"),
        ("riscv64-unknown-elf-gcc", "gcc"),
        ("riscv64-linux-gnu-gcc", "gcc"),
        ("clang", "clang"),
    )

    with tempfile.TemporaryDirectory() as directory:
        source_path = Path(directory) / "instruction.s"
        object_path = Path(directory) / "instruction.o"
        source_path.write_text(".text\n.option norvc\n" + source + "\n")

        errors = []
        for executable, kind in assemblers:
            tool = shutil.which(executable)
            if tool is None:
                continue

            if kind == "as":
                command = [
                    tool, "-march=rv32i", "-mabi=ilp32",
                    "-o", str(object_path), str(source_path),
                ]
            else:
                command = [tool]
                if kind == "clang":
                    command.append("--target=riscv32")
                command += [
                    "-march=rv32i", "-mabi=ilp32", "-c",
                    "-o", str(object_path), str(source_path),
                ]

            result = subprocess.run(command, capture_output=True, text=True)
            if result.returncode == 0:
                break
            errors.append(f"{executable}: {result.stderr.strip()}")
        else:
            raise RuntimeError("No usable RV32I assembler: " + "; ".join(errors))

        obj = object_path.read_bytes()

    # Locate the .text section in the little-endian ELF32 object.
    if obj[:6] != b"\x7fELF\x01\x01":
        raise RuntimeError("Assembler did not produce a little-endian ELF32 object")
    section_offset = struct.unpack_from("<I", obj, 32)[0]
    section_size, section_count, names_index = struct.unpack_from("<HHH", obj, 46)

    def section(index):
        offset = section_offset + index * section_size
        return struct.unpack_from("<IIIIIIIIII", obj, offset)

    names_header = section(names_index)
    names = obj[names_header[4]:names_header[4] + names_header[5]]

    for index in range(section_count):
        header = section(index)
        name_start = header[0]
        name_end = names.find(b"\x00", name_start)
        if names[name_start:name_end] == b".text":
            text = obj[header[4]:header[4] + header[5]]
            if len(text) != 4:
                raise RuntimeError(f"Expected one instruction, got {len(text)} bytes")
            return int.from_bytes(text, "little")

    raise RuntimeError("Assembler object has no .text section")


@cocotb.test()
async def test_store_enable_suppressed_during_reset(dut):
    store = assemble_rv32i("sw x0, 0(x0)")

    dut.clk.value = 0
    dut.rst.value = 0
    dut.instr_data.value = store
    dut.data_read_data.value = 0x00000000
    cocotb.start_soon(Clock(dut.clk, 100, unit="ns").start(start_high=False))

    await Timer(1, unit="ns")
    dut.rst.value = 1
    await Timer(1, unit="ns")

    observed = int(dut.data_write.value)
    assert observed == 0, f"Expected data_write 0 during reset, observed {observed}"
