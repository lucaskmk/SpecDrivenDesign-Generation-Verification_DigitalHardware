import re

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


def assemble_rv32i(source, start_address=0):
    """Assemble the ADDI and JAL instructions used by this test."""
    instructions = []
    labels = {}
    address = start_address

    for raw_line in source.splitlines():
        line = raw_line.split("#", 1)[0].strip()
        if not line:
            continue

        if ":" in line:
            label, line = line.split(":", 1)
            label = label.strip()
            if label in labels:
                raise ValueError(f"duplicate label: {label}")
            labels[label] = address
            line = line.strip()
            if not line:
                continue

        instructions.append((address, line))
        address += 4

    program = {}
    for pc, line in instructions:
        match = re.fullmatch(r"([a-zA-Z]+)\s+(.+)", line)
        if not match:
            raise ValueError(f"unsupported assembly source: {line}")

        mnemonic = match.group(1).lower()
        operands = [part.strip() for part in match.group(2).split(",")]

        if mnemonic == "addi" and len(operands) == 3:
            rd, rs1 = (int(reg[1:]) for reg in operands[:2])
            immediate = int(operands[2], 0)
            if not (0 <= rd <= 31 and 0 <= rs1 <= 31):
                raise ValueError(f"invalid register in: {line}")
            if not (-2048 <= immediate <= 2047):
                raise ValueError(f"ADDI immediate out of range: {line}")
            encoded_imm = immediate & 0xFFF
            word = (
                (encoded_imm << 20)
                | (rs1 << 15)
                | (rd << 7)
                | 0x13
            )

        elif mnemonic == "jal" and len(operands) == 2:
            rd = int(operands[0][1:])
            target_name = operands[1]
            if target_name not in labels:
                raise ValueError(f"undefined label: {target_name}")
            displacement = labels[target_name] - pc
            if displacement % 2 or not (-1048576 <= displacement <= 1048574):
                raise ValueError(f"JAL displacement out of range: {line}")
            encoded_imm = displacement & 0x1FFFFF
            word = (
                (((encoded_imm >> 20) & 0x1) << 31)
                | (((encoded_imm >> 1) & 0x3FF) << 21)
                | (((encoded_imm >> 11) & 0x1) << 20)
                | (((encoded_imm >> 12) & 0xFF) << 12)
                | (rd << 7)
                | 0x6F
            )

        else:
            raise ValueError(f"unsupported instruction: {line}")

        program[pc] = word

    return program, labels


@cocotb.test()
async def jal_selects_forward_target(dut):
    program, labels = assemble_rv32i(
        """
        start:
            addi x0, x0, 0
            jal x0, target
            addi x0, x0, 0
            addi x0, x0, 0
        target:
            addi x0, x0, 0
        """
    )

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = program[0x0]
    dut.data_read_data.value = 0x00000000

    clock = Clock(dut.clk, 10, unit="ns")
    clock.start()

    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0x00000000, (
        f"expected instr_addr 0x00000000 during reset, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )

    dut.rst.value = 0
    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0x00000000, (
        f"expected instr_addr 0x00000000 after reset release, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    pc_before_jal = int(dut.instr_addr.value)
    assert pc_before_jal == 0x00000004, (
        f"expected sequential instr_addr 0x00000004 before JAL, "
        f"observed 0x{pc_before_jal:08X}"
    )

    dut.instr_data.value = program[pc_before_jal]
    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0x00000004, (
        f"expected instr_addr 0x00000004 before JAL completes, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    expected_target = labels["target"]
    observed_target = int(dut.instr_addr.value)
    assert observed_target == expected_target, (
        f"expected JAL target instr_addr 0x{expected_target:08X}, "
        f"observed 0x{observed_target:08X}"
    )
