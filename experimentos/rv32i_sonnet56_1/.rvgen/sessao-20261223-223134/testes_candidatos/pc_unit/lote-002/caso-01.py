import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def jalr_loads_pc_from_base_register(dut):
    """With only is_jalr active, one rising edge loads pc with rs1_data + imm (imm = 0)."""
    target = 0x00002000
    expected_plus4 = 0x00002004

    # Drive every input to a known value with the clock low.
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

    # Asynchronous reset pulse, released while the clock is low.
    dut.rst.value = 1
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Request only the register-relative jump.
    dut.is_jalr.value = 1
    dut.rs1_data.value = target
    dut.imm.value = 0x00000000
    await Timer(1, unit="ns")

    # Apply a single rising edge and let the outputs settle.
    dut.clk.value = 1
    await Timer(1, unit="ns")

    observed_pc = int(dut.pc.value)
    observed_plus4 = int(dut.pc_plus4.value)
    assert observed_pc == target, (
        f"pc after jalr edge: expected 0x{target:08X}, observed 0x{observed_pc:08X}"
    )
    assert observed_plus4 == expected_plus4, (
        f"pc_plus4 after jalr edge: expected 0x{expected_plus4:08X}, "
        f"observed 0x{observed_plus4:08X}"
    )
