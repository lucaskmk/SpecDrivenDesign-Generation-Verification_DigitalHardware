import cocotb
from cocotb.triggers import Timer

from rvgen.riscv_asm import assemble_rv32imb_zicond


@cocotb.test()
async def test_add_responds_to_rs2(dut):
    instruction = assemble_rv32imb_zicond("add x3, x1, x2")[0]
    a = 0x12345678
    initial_b = 0x01020304
    changed_b = 0x05060708

    dut.instr.value = instruction
    dut.rs1_data.value = a
    dut.rs2_data.value = initial_b
    await Timer(1, unit="ns")

    baseline = int(dut.result.value)
    expected = (a + initial_b) & 0xFFFFFFFF
    assert baseline == expected, (
        f"Expected 0x{expected:08X}, observed 0x{baseline:08X}"
    )

    dut.rs2_data.value = changed_b
    await Timer(1, unit="ns")

    observed = int(dut.result.value)
    expected = (a + changed_b) & 0xFFFFFFFF
    assert observed == expected, (
        f"Expected 0x{expected:08X}, observed 0x{observed:08X}"
    )
    assert observed != baseline, (
        f"Expected result to change from 0x{baseline:08X}; "
        f"observed 0x{observed:08X}"
    )
