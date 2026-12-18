import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32imb_zicond


def assemble_one(source):
    assembled = assemble_rv32imb_zicond(source)
    return assembled if isinstance(assembled, int) else assembled[0]


@cocotb.test()
async def test_valid_add_defaults_to_zero(dut):
    lui = assemble_one("lui x3, 0x12345")
    add = assemble_one("add x3, x1, x2")

    dut.pc.value = 0x00000100
    dut.immediate.value = 0x12345000
    dut.operand1.value = 0x11111111
    dut.operand2.value = 0x22222222

    vectors = (
        ("valid LUI", 1, lui, 0x12345000, 0, 0x00000000),
        ("invalid LUI", 0, lui, 0x00000000, 0, 0x00000000),
        ("valid ADD", 1, add, 0x00000000, 0, 0x00000000),
    )

    for name, valid, instr, result, redirect, target in vectors:
        dut.valid.value = valid
        dut.instr.value = instr
        await Timer(1, unit="ns")

        observed_result = int(dut.result.value)
        observed_redirect = int(dut.redirect.value)
        observed_target = int(dut.redirect_target.value)

        assert observed_result == (result & 0xFFFFFFFF), (
            f"{name}: expected result 0x{result:08X}, "
            f"observed 0x{observed_result:08X}"
        )
        assert observed_redirect == redirect, (
            f"{name}: expected redirect {redirect}, observed {observed_redirect}"
        )
        assert observed_target == (target & 0xFFFFFFFF), (
            f"{name}: expected redirect_target 0x{target:08X}, "
            f"observed 0x{observed_target:08X}"
        )
