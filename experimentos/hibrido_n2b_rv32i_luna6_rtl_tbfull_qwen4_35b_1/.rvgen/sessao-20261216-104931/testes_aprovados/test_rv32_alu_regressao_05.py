import cocotb
from cocotb.triggers import Timer

MASK32 = 0xFFFFFFFF


async def drive(dut, a, b, op):
    # Drive every input port with a known directed value, then wait for
    # combinational propagation. rv32_alu is purely combinational: no clock,
    # no reset, no retained state.
    dut.operand_a.value = a & MASK32
    dut.operand_b.value = b & MASK32
    dut.operation.value = op & 0xF
    await Timer(1, unit="ns")


def check_result(dut, msg, exp_result):
    obs = int(dut.result.value)
    exp = exp_result & MASK32
    assert obs == exp, (
        f"{msg}: expected result 0x{exp:08X}, observed 0x{obs:08X}"
    )


def check_all(dut, msg, exp_result, exp_equal, exp_less_signed, exp_less_unsigned):
    check_result(dut, msg, exp_result)
    obs_eq = int(dut.equal.value)
    obs_ls = int(dut.less_signed.value)
    obs_lu = int(dut.less_unsigned.value)
    assert obs_eq == exp_equal, (
        f"{msg}: expected equal {exp_equal}, observed {obs_eq}"
    )
    assert obs_ls == exp_less_signed, (
        f"{msg}: expected less_signed {exp_less_signed}, observed {obs_ls}"
    )
    assert obs_lu == exp_less_unsigned, (
        f"{msg}: expected less_unsigned {exp_less_unsigned}, observed {obs_lu}"
    )


@cocotb.test()
async def test_regression05_evidence_add_sub_srl(dut):
    # Regression for the reported failure: the broken declarations targeted
    # the right-shift-logical selector (operation 0x3) and the add/subtract
    # datapath. Exercise exactly those operations with distinct operands.
    a = 0x81234567
    b = 0x00000003
    # operand_a is signed-negative (bit 31 set) and operand_b is positive and
    # different: not equal, signed less-than true, unsigned less-than false.
    exp_eq, exp_ls, exp_lu = 0, 1, 0

    await drive(dut, a, b, 0x0)  # add
    check_all(dut, "add 0x81234567 + 0x00000003", 0x8123456A, exp_eq, exp_ls, exp_lu)

    await drive(dut, a, b, 0x1)  # subtract
    check_all(dut, "sub 0x81234567 - 0x00000003", 0x81234564, exp_eq, exp_ls, exp_lu)

    await drive(dut, a, b, 0x3)  # shift right logical (the failing selector)
    check_all(dut, "srl 0x81234567 >> 3", 0x102468AC, exp_eq, exp_ls, exp_lu)


@cocotb.test()
async def test_regression05_shift_amount_only_bits_4_0(dut):
    # Only operand_b(4 downto 0) selects the shift amount; the upper bits of
    # operand_b must not change the result. Hold operand_a and the low five
    # bits fixed while varying the ignored upper bits of operand_b.
    # The shift amount here is 1, so the expected results are the amount-1
    # results: 0x81234567 << 1 = 0x02468ACE, 0x81234567 >> 1 = 0x4091A2B3
    # (logical, zero fill) and 0x81234567 >>> 1 = 0xC091A2B3 (sign fill).
    a = 0x81234567
    expected = {0x2: 0x02468ACE, 0x3: 0x4091A2B3, 0x4: 0xC091A2B3}
    for op, exp in expected.items():
        for b in (0x00000001, 0x00000021, 0xFFFFFFE1):
            await drive(dut, a, b, op)
            check_result(dut, f"shift op 0x{op:X} amount 1 with b=0x{b:08X}", exp)


@cocotb.test()
async def test_regression05_arithmetic_vs_logical_right_shift(dut):
    # Distinguish sra (replicates the sign bit) from srl (fills with zero)
    # when the source sign bit is set.
    a = 0x80000001
    b = 0x00000001
    await drive(dut, a, b, 0x3)  # srl
    check_result(dut, "srl 0x80000001 >> 1", 0x40000000)
    await drive(dut, a, b, 0x4)  # sra
    check_result(dut, "sra 0x80000001 >>> 1", 0xC0000000)


@cocotb.test()
async def test_regression05_left_vs_right_shift_direction(dut):
    # Distinguish sll from srl on a small positive operand.
    a = 0x00000003
    b = 0x00000001
    await drive(dut, a, b, 0x2)  # sll
    check_result(dut, "sll 0x00000003 << 1", 0x00000006)
    await drive(dut, a, b, 0x3)  # srl
    check_result(dut, "srl 0x00000003 >> 1", 0x00000001)


@cocotb.test()
async def test_regression05_shift_amount_zero_and_thirty_one(dut):
    # Boundary shift amounts: 0 leaves the operand unchanged for all three
    # shift operations; 31 is the maximum effective amount and exercises full
    # sign replication for sra.
    a = 0x81234567
    for op in (0x2, 0x3, 0x4):
        await drive(dut, a, 0x00000000, op)  # amount 0
        check_result(dut, f"shift op 0x{op:X} amount 0", a)

    await drive(dut, a, 0x0000001F, 0x2)  # sll by 31
    check_result(dut, "sll 0x81234567 << 31", 0x80000000)
    await drive(dut, a, 0x0000001F, 0x3)  # srl by 31
    check_result(dut, "srl 0x81234567 >> 31", 0x00000001)
    await drive(dut, a, 0x0000001F, 0x4)  # sra by 31
    check_result(dut, "sra 0x81234567 >>> 31", 0xFFFFFFFF)
