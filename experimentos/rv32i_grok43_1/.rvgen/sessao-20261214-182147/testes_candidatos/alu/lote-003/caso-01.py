import cocotb
from cocotb.triggers import Timer

@cocotb.test()
async def test_alu_and(dut):
    test_cases = [
        (0x00000001, 0x00000001, 0x00000001, 0),
        (0x00008000, 0x00008000, 0x00008000, 0),
        (0x80000000, 0x80000000, 0x80000000, 0),
        (0x00000000, 0x00000000, 0x00000000, 1),
    ]
    for a_val, b_val, exp_res, exp_zero in test_cases:
        dut.a.value = a_val
        dut.b.value = b_val
        dut.alu_op.value = 0x2
        await Timer(1, unit="ns")
        assert int(dut.result.value) == exp_res, (
            f"result mismatch: a=0x{a_val:08X} b=0x{b_val:08X} "
            f"got 0x{int(dut.result.value):08X} expected 0x{exp_res:08X}"
        )
        assert int(dut.zero.value) == exp_zero
        assert int(dut.less.value) == 0
        assert int(dut.lessu.value) == 0
