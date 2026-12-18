import cocotb
from cocotb.triggers import Timer


def assemble_rv32i(source):
    """Assemble the legal LUI source used by this test."""
    fields = source.replace(",", " ").split()
    if len(fields) != 3 or fields[0].lower() != "lui":
        raise ValueError(f"unsupported RV32I source: {source}")

    register = fields[1].lower()
    if not register.startswith("x"):
        raise ValueError(f"expected an integer register, got {register}")
    rd = int(register[1:], 10)
    upper = int(fields[2], 0)

    if not 0 <= rd <= 31:
        raise ValueError(f"register index out of range: {rd}")
    if not 0 <= upper <= 0xFFFFF:
        raise ValueError(f"LUI upper immediate out of range: {upper:#x}")

    return (upper << 12) | (rd << 7) | 0x37


@cocotb.test()
async def test_lui_u_immediate_low_bits_are_zero(dut):
    dut.instr.value = assemble_rv32i("lui x5, 0x12345")
    await Timer(1, unit="ns")

    observed = int(dut.imm_u.value) & 0xFFF
    assert observed == 0x000, (
        f"expected imm_u[11:0]=0x000, observed 0x{observed:03X}"
    )
