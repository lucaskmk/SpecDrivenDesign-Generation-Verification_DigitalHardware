import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imb_zicond


def first_instruction(assembled):
    """Extract the first encoded instruction from common assembler result shapes."""
    if isinstance(assembled, int):
        return assembled

    if isinstance(assembled, str):
        return int(assembled, 0)

    if isinstance(assembled, (list, tuple)):
        if not assembled:
            raise ValueError("Assembler returned no instructions")
        return first_instruction(assembled[0])

    if isinstance(assembled, dict):
        for key in ("instructions", "code", "words", "machine_code", "program"):
            if key in assembled:
                return first_instruction(assembled[key])

        for key in ("instruction", "word", "encoding"):
            if key in assembled:
                return first_instruction(assembled[key])

        if 0 in assembled:
            return first_instruction(assembled[0])
        if "0" in assembled:
            return first_instruction(assembled["0"])
        if "0x0" in assembled:
            return first_instruction(assembled["0x0"])

        # Handle dictionaries mapping instruction addresses to encoded words.
        address_entries = []
        for key, value in assembled.items():
            try:
                address = int(key, 0) if isinstance(key, str) else int(key)
            except (TypeError, ValueError):
                continue
            if address >= 0:
                address_entries.append((address, value))
        if address_entries:
            return first_instruction(min(address_entries, key=lambda item: item[0])[1])

    raise TypeError(f"Unsupported assembler result: {type(assembled).__name__}")


@cocotb.test()
async def addi_x0_source_is_still_used(dut):
    assembled = assemble_rv32imb_zicond("addi x1, x0, 7")
    instr = first_instruction(assembled)
    instr &= (1 << len(dut.instr)) - 1

    dut.instr.value = instr
    dut.valid.value = 1

    await Timer(1, unit="ns")

    assert int(dut.rs1_addr.value) == 0, (
        "Expected rs1_addr=0x00 for ADDI with x0 as its source, "
        f"observed 0x{int(dut.rs1_addr.value):02X}"
    )
    assert int(dut.uses_x_rs1.value) == 1, (
        "Expected uses_x_rs1=0x1 for ADDI with x0 as its source, "
        f"observed 0x{int(dut.uses_x_rs1.value):X}"
    )
