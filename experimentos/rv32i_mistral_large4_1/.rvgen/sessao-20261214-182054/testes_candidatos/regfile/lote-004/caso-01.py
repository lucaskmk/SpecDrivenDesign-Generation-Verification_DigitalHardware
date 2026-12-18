import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def reset_priority_over_write_commit(dut):
    # Initialize every declared input port to a known value.
    target = 0x05
    data = 0xDEADBEEF

    dut.clk.value = 0
    dut.rst.value = 1
    dut.rs1_addr.value = target
    dut.rs2_addr.value = target
    dut.rd_addr.value = target
    dut.write_data.value = data
    dut.write_en.value = 1

    # Asynchronous reset establishes the all-zero state without a clock edge.
    await Timer(1, unit="ns")

    # Allow clock activity while reset is asserted and write_en is asserted.
    for _ in range(2):
        dut.clk.value = 1
        await Timer(1, unit="ns")
        dut.clk.value = 0
        await Timer(1, unit="ns")

    # While rst is still asserted, the selected target must read zero on both ports
    # even though write_en was asserted and rising clock edges occurred.
    await Timer(1, unit="ns")
    assert int(dut.rs1_data.value) == 0x00000000 and int(dut.rs2_data.value) == 0x00000000, (
        f"expected rs1_data=rs2_data=0x00000000 during rst=1 with write_en=1, got "
        f"rs1_data=0x{int(dut.rs1_data.value):08X}, rs2_data=0x{int(dut.rs2_data.value):08X}"
    )

    # Release reset asynchronously while clk is held low, so no new write is committed.
    dut.rst.value = 0
    dut.rs1_addr.value = target
    dut.rs2_addr.value = target
    await Timer(1, unit="ns")

    # After reset release, the nonzero write_data presented during reset must still
    # not be visible through either public read port.
    assert int(dut.rs1_data.value) == 0x00000000 and int(dut.rs2_data.value) == 0x00000000, (
        f"expected rs1_data=rs2_data=0x00000000 after async reset release, got "
        f"rs1_data=0x{int(dut.rs1_data.value):08X}, rs2_data=0x{int(dut.rs2_data.value):08X}"
    )

    # Leave the write port disabled so no later clock edge can commit the presented word.
    dut.write_en.value = 0
    await Timer(1, unit="ns")
