import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_alu_xor(dut):
    # Focal behavior: XOR under the OP-base selector triple
    # (opcode 0x33, funct3 100, funct7 0000000): result = a XOR b.
    #
    # Operands a = 0x12345678 and b = 0x9ABCDEF0 are chosen so that all
    # eight operations defined under opcode 0x33 / funct7 0000000 produce
    # pairwise-distinct 32-bit results:
    #   ADD   = 0xACF13568
    #   SLL   = 0x56780000   (b[4:0] = 16)
    #   SLT   = 0x00000000   (signed: positive < negative is false)
    #   SLTU  = 0x00000001   (unsigned: small < large is true)
    #   XOR   = 0x88888888
    #   SRL   = 0x00001234   (a >> 16)
    #   OR    = 0x9ABCDEF8
    #   AND   = 0x12345670
    # A wrong funct3 selection within this group therefore cannot pass.
    a = 0x12345678
    b = 0x9ABCDEF0
    expected = a ^ b  # 0x88888888

    # Drive every declared public input port to a known value.
    dut.a.value = a
    dut.b.value = b
    dut.pc.value = 0x00000000
    dut.opcode.value = 0x33
    dut.funct3.value = 0x4
    dut.funct7.value = 0x00

    # alu is fully combinational (no clock, no reset, no state); let the
    # result output settle before observing it.
    await Timer(1, unit="ns")

    got = int(dut.result.value)
    assert got == expected, (
        f"XOR (opcode 0x33, funct3 100, funct7 0000000): "
        f"expected 0x{expected:08X}, got 0x{got:08X}"
    )
