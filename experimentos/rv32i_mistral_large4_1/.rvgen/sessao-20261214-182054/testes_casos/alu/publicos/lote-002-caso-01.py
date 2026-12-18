import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def alu_zero_flag_from_add_result(dut):
    # ADD selector is used only as the already-covered support control class.
    dut.alu_ctrl.value = 0x0  # ADD

    # Operand pair whose 32-bit sum wraps to the all-zero word.
    dut.a.value = 0xFFFFFFFF
    dut.b.value = 0x00000001
    await Timer(1, unit="ns")
    assert int(dut.zero.value) == 1, (
        f"zero expected 1 for all-zero ADD result, got {int(dut.zero.value)}"
    )

    # Operand pair whose 32-bit sum is nonzero.
    dut.a.value = 0xFFFFFFFF
    dut.b.value = 0x00000002
    await Timer(1, unit="ns")
    assert int(dut.zero.value) == 0, (
        f"zero expected 0 for nonzero ADD result, got {int(dut.zero.value)}"
    )
