import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def smoke_add(dut):
    dut.operand_a.value = 0x00000002
    dut.operand_b.value = 0x00000003
    dut.alu_op.value = 0x0

    await Timer(1, unit="ns")

    observed = int(dut.result.value)
    assert observed == 0x00000005, (
        f"ADD result: expected 0x00000005, observed 0x{observed:08X}"
    )
