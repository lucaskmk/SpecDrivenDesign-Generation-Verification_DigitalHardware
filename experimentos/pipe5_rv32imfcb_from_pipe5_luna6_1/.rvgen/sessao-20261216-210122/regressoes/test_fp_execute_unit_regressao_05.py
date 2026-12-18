import cocotb
from cocotb.triggers import Timer


def encode_fmadd(rd=0, rs1=1, rs2=2, rs3=3, rm=0, opcode=0x43):
    return (
        ((rs3 & 0x1F) << 27)
        | ((rs2 & 0x1F) << 20)
        | ((rs1 & 0x1F) << 15)
        | ((rm & 0x7) << 12)
        | ((rd & 0x1F) << 7)
        | (opcode & 0x7F)
    )


async def check_case(dut, *, instr, a, b, c, expected_result, expected_flags):
    dut.instr.value = instr
    dut.valid.value = 1
    dut.fs_enabled.value = 1
    dut.frm.value = 0
    dut.fs1_data.value = a
    dut.fs2_data.value = b
    dut.fs3_data.value = c
    dut.x_rs1_data.value = 0
    await Timer(1, unit="ns")

    expected = {
        "result": expected_result,
        "writes_fp": 1,
        "writes_x": 0,
        "rd_addr": 0,
        "flags": expected_flags,
        "flags_valid": 1,
        "illegal": 0,
    }
    for name, value in expected.items():
        observed = int(getattr(dut, name).value)
        assert observed == value, (
            f"{name}: expected 0x{value:X}, observed 0x{observed:X}"
        )


@cocotb.test()
async def test_fma_invalid_and_nan_flag_regression(dut):
    # FMA: 0 * +infinity + qNaN must report NV and return canonical qNaN.
    instr = encode_fmadd()
    await check_case(
        dut,
        instr=instr,
        a=0x00000000,
        b=0x7F800000,
        c=0x7FC00001,
        expected_result=0x7FC00000,
        expected_flags=0x10,
    )

    # A quiet NaN alone does not raise NV.
    await check_case(
        dut,
        instr=instr,
        a=0x3F800000,
        b=0x40000000,
        c=0x7FC00001,
        expected_result=0x7FC00000,
        expected_flags=0x00,
    )

    # A signaling NaN operand raises NV and produces canonical qNaN.
    await check_case(
        dut,
        instr=instr,
        a=0x3F800000,
        b=0x40000000,
        c=0x7F800001,
        expected_result=0x7FC00000,
        expected_flags=0x10,
    )

    # The invalid 0 * infinity operation raises NV even with a numeric addend.
    await check_case(
        dut,
        instr=instr,
        a=0x00000000,
        b=0x7F800000,
        c=0x3F800000,
        expected_result=0x7FC00000,
        expected_flags=0x10,
    )
