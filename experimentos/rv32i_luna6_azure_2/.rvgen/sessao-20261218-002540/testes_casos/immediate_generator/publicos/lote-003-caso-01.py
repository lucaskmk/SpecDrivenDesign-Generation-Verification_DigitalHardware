import cocotb
from cocotb.triggers import Timer


def assemble_rv32i(source: str) -> int:
    """Assemble the legal LUI source used by this test."""
    mnemonic, operands = source.strip().split(None, 1)
    rd_text, immediate_text = (part.strip() for part in operands.split(",", 1))

    if mnemonic.lower() != "lui" or not rd_text.lower().startswith("x"):
        raise ValueError(f"unsupported RV32I source: {source}")

    rd = int(rd_text[1:], 10)
    immediate = int(immediate_text, 0)
    if not 0 <= rd < 32 or not 0 <= immediate <= 0xFFFFF:
        raise ValueError(f"invalid LUI operands: {source}")

    return (immediate << 12) | (rd << 7) | 0x37


@cocotb.test()
async def test_lui_u_immediate_upper_field_routing(dut):
    instruction = assemble_rv32i("lui x5, 0xABCDE")
    dut.instr.value = instruction
    await Timer(1, unit="ns")

    observed = int(dut.imm_u.value)
    expected = 0xABCDE000
    assert observed == expected, (
        f"expected imm_u=0x{expected:08X} with upper field 0xABCDE, "
        f"observed 0x{observed:08X}"
    )
