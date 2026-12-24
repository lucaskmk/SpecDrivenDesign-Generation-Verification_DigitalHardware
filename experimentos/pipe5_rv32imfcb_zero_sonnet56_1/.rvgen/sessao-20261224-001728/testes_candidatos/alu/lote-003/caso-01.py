import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def zicond_zero_second_operand(dut):
    """With b entirely zero, CZEQZ drives zero and CZNEZ passes a through."""
    op_czeqz = 0x23  # code 35
    op_cznez = 0x24  # code 36
    first_operand = 0xDEADBEEF
    zero_operand = 0x00000000

    dut.op.value = op_czeqz
    dut.a.value = first_operand
    dut.b.value = zero_operand
    await Timer(1, unit="ns")

    observed = int(dut.result.value)
    assert observed == 0x00000000, (
        f"CZEQZ with a=0x{first_operand:08X}, b=0x{zero_operand:08X}: "
        f"expected 0x00000000, observed 0x{observed:08X}"
    )

    dut.op.value = op_cznez
    await Timer(1, unit="ns")

    observed = int(dut.result.value)
    assert observed == first_operand, (
        f"CZNEZ with a=0x{first_operand:08X}, b=0x{zero_operand:08X}: "
        f"expected 0x{first_operand:08X}, observed 0x{observed:08X}"
    )
