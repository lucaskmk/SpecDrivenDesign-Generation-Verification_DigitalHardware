import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imb_zicond


def _machine_word(value):
    """Extract the first 32-bit instruction from an assembler result."""
    if isinstance(value, int):
        return value & 0xFFFFFFFF

    if isinstance(value, (bytes, bytearray)):
        if len(value) < 4:
            raise ValueError("assembler byte output is shorter than one instruction")
        return int.from_bytes(value[:4], byteorder="little") & 0xFFFFFFFF

    if isinstance(value, str):
        text = value.strip().lower()
        if text.startswith("0x"):
            text = text[2:]
        try:
            return int(text, 16) & 0xFFFFFFFF
        except ValueError as exc:
            raise TypeError(f"unexpected assembler string: {value!r}") from exc

    if isinstance(value, dict):
        preferred_keys = (
            "instructions",
            "instruction",
            "instruction_memory",
            "machine_code",
            "code",
            "text",
            "program",
            "words",
        )
        lowered_keys = {str(key).lower(): key for key in value}
        for name in preferred_keys:
            if name in lowered_keys:
                return _machine_word(value[lowered_keys[name]])

        if len(value) == 1:
            return _machine_word(next(iter(value.values())))

        # Also accept an address-to-word mapping and select its lowest address.
        address_entries = []
        for key, item in value.items():
            try:
                address = int(key, 0) if isinstance(key, str) else int(key)
            except (TypeError, ValueError):
                continue
            address_entries.append((address, item))
        if address_entries:
            address_entries.sort(key=lambda entry: entry[0])
            return _machine_word(address_entries[0][1])

    if isinstance(value, (list, tuple)):
        if not value:
            raise ValueError("assembler returned an empty sequence")
        if len(value) == 1:
            return _machine_word(value[0])
        if len(value) == 4 and all(
            isinstance(item, int) and 0 <= item <= 0xFF for item in value
        ):
            return int.from_bytes(bytes(value), byteorder="little") & 0xFFFFFFFF
        return _machine_word(value[0])

    for attribute in (
        "instructions",
        "instruction",
        "instruction_memory",
        "machine_code",
        "code",
        "text",
        "program",
        "words",
    ):
        if hasattr(value, attribute):
            return _machine_word(getattr(value, attribute))

    raise TypeError(f"unexpected assembler result: {type(value).__name__}")


def _assembled_word(source):
    return _machine_word(assemble_rv32imb_zicond(source))


@cocotb.test()
async def test_deasserting_reset_does_not_advance_pc(dut):
    dut.clk.value = 0
    dut.rst.value = 0
    dut.instr_data.value = _assembled_word("addi x0, x0, 0") & 0xFFFFFFFF
    dut.data_read_data.value = 0x00000000
    await Timer(1, unit="ns")

    dut.rst.value = 1
    await Timer(1, unit="ns")

    dut.rst.value = 0
    await Timer(1, unit="ns")

    observed = int(dut.instr_addr.value)
    assert observed == 0x00000000, (
        f"expected instr_addr 0x00000000 after reset deassertion without a "
        f"clock edge, observed 0x{observed:08X}"
    )
