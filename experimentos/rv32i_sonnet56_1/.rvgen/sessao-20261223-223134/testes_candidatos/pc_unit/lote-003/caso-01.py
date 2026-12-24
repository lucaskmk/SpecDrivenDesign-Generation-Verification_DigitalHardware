import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def jalr_target_adds_immediate_to_base(dut):
    """A register-relative jump loads pc with base register value plus immediate."""
    base = 0x00002000
    offset = 0x00000024
    expected_pc = 0x00002024
    expected_link = 0x00002028

    # Known values on every input, with the clock low.
    dut.clk.value = 0
    dut.rst.value = 0
    dut.is_branch.value = 0
    dut.is_jal.value = 0
    dut.is_jalr.value = 0
    dut.funct3.value = 0x0
    dut.rs1_data.value = 0x00000000
    dut.rs2_data.value = 0x00000000
    dut.imm.value = 0x00000000
    await Timer(1, unit="ns")

    # Asynchronous reset pulse gives a known starting PC.
    dut.rst.value = 1
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Request only the register-relative jump while the clock is low.
    dut.is_jalr.value = 1
    dut.rs1_data.value = base
    dut.imm.value = offset
    await Timer(1, unit="ns")

    # Apply exactly one rising edge.
    dut.clk.value = 1
    await Timer(1, unit="ns")

    observed_pc = int(dut.pc.value)
    assert observed_pc == expected_pc, (
        f"pc after jalr with base 0x{base:08X} and imm 0x{offset:08X}: "
        f"expected 0x{expected_pc:08X}, observed 0x{observed_pc:08X}"
    )

    observed_link = int(dut.pc_plus4.value)
    assert observed_link == expected_link, (
        f"pc_plus4 after jalr: expected 0x{expected_link:08X}, "
        f"observed 0x{observed_link:08X}"
    )
