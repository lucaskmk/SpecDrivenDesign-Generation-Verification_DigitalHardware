import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imb_zicond


EXPECTED_INSTR = 0x00700293  # addi x5, x0, 7


def _numeric_values(value):
    """Yield numeric values found in common assembler result structures."""
    if isinstance(value, dict):
        preferred = (
            "instruction",
            "instructions",
            "machine_code",
            "machinecode",
            "encoding",
            "words",
            "code",
            "program",
            "hex",
        )
        seen = set()
        for key in preferred:
            if key in value:
                seen.add(key)
                yield from _numeric_values(value[key])
        for key, item in value.items():
            if key not in seen:
                yield from _numeric_values(item)
    elif isinstance(value, (list, tuple)):
        for item in value:
            yield from _numeric_values(item)
    elif isinstance(value, int):
        yield value
    elif isinstance(value, str):
        text = value.strip()
        try:
            yield int(text, 0)
        except ValueError:
            if len(text) == 8:
                try:
                    yield int(text, 16)
                except ValueError:
                    pass


@cocotb.test()
async def test_instr_capture(dut):
    # Assemble a legal instruction so the instruction input is distinctive.
    assembled = assemble_rv32imb_zicond("addi x5, x0, 7")
    matching_values = [
        value & 0xFFFFFFFF
        for value in _numeric_values(assembled)
        if (value & 0xFFFFFFFF) == EXPECTED_INSTR
    ]
    assert matching_values, (
        f"assembler did not return addi x5, x0, 7 "
        f"(expected 0x{EXPECTED_INSTR:08X})"
    )
    instr_value = matching_values[0] & 0xFFFFFFFF

    dut.clk.value = 0
    dut.rst.value = 0
    dut.hold.value = 0
    dut.bubble.value = 0
    dut.pc_in.value = 0x00000000
    dut.instr_in.value = instr_value
    dut.rs1_data_in.value = 0x00000000
    dut.rs2_data_in.value = 0x00000000
    dut.valid_in.value = 1

    await Timer(1, unit="ns")
    dut.clk.value = 1
    await Timer(1, unit="ns")

    observed = int(dut.instr_out.value)
    assert observed == instr_value, (
        f"expected instr_out=0x{instr_value:08X}, observed 0x{observed:08X}"
    )
