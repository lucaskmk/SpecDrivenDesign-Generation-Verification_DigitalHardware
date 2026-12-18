import shutil
import struct
import subprocess
import tempfile
from pathlib import Path

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer


def assemble_rv32imb_zicond(source):
    """Assemble the RV32I source needed by this test into one instruction."""
    with tempfile.TemporaryDirectory() as directory:
        source_path = Path(directory) / "program.s"
        object_path = Path(directory) / "program.o"
        source_path.write_text(".option norvc\n.text\n" + source + "\n")

        commands = []
        clang = shutil.which("clang")
        if clang:
            commands.append([
                clang, "--target=riscv32", "-march=rv32i", "-c",
                str(source_path), "-o", str(object_path),
            ])
        for name in (
            "riscv32-unknown-elf-as",
            "riscv64-unknown-elf-as",
            "riscv64-linux-gnu-as",
        ):
            assembler = shutil.which(name)
            if assembler:
                commands.append([
                    assembler, "-march=rv32i", "-mabi=ilp32",
                    str(source_path), "-o", str(object_path),
                ])

        errors = []
        for command in commands:
            result = subprocess.run(command, capture_output=True, text=True)
            if result.returncode == 0:
                break
            errors.append(result.stderr)
        else:
            raise RuntimeError(
                "No usable RISC-V assembler found: " + "\n".join(errors)
            )

        elf = object_path.read_bytes()
        if elf[:6] != b"\x7fELF\x01\x01":
            raise RuntimeError("Expected a little-endian ELF32 object")

        section_offset = struct.unpack_from("<I", elf, 32)[0]
        section_size, section_count, names_index = struct.unpack_from(
            "<HHH", elf, 46
        )

        def section(index):
            return struct.unpack_from(
                "<IIIIIIIIII", elf, section_offset + index * section_size
            )

        names_section = section(names_index)
        names = elf[
            names_section[4]:names_section[4] + names_section[5]
        ]

        for index in range(section_count):
            header = section(index)
            name_start = header[0]
            name_end = names.find(b"\x00", name_start)
            if names[name_start:name_end] == b".text":
                text = elf[header[4]:header[4] + header[5]]
                if len(text) != 4:
                    raise RuntimeError("Expected exactly one 32-bit instruction")
                return int.from_bytes(text, "little")

        raise RuntimeError("Assembler output has no .text section")


@cocotb.test()
async def test_store_request_suppressed_during_reset(dut):
    store = assemble_rv32imb_zicond("sw x0, 0(x0)")

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = store
    dut.data_read_data.value = 0x00000000
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start(start_high=False))

    await Timer(1, unit="ns")
    observed = dut.data_write.value
    assert observed.is_resolvable and int(observed) == 0, (
        f"Expected data_write 0 during reset, observed {observed}"
    )
