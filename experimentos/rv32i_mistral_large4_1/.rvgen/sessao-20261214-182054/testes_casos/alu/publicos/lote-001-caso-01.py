import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def alu_pass_b_routes_b_unchanged(dut):
    # PASS_B selector is alu_ctrl = "1010" (0xA). Drive all inputs to known
    # values before any read; the ALU is purely combinational with no state.
    a_value = 0xDEADBEEF
    b_value = 0x12345678

    dut.a.value = a_value
    dut.b.value = b_value
    dut.alu_ctrl.value = 0xA  # PASS_B

    await Timer(1, unit="ns")

    observed = int(dut.result.value)
    assert observed == b_value, (
        f"PASS_B: expected result 0x{b_value:08X}, got 0x{observed:08X}"
    )
