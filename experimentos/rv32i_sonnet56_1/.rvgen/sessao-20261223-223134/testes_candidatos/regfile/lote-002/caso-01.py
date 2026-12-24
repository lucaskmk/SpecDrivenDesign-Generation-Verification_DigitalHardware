import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_rs2_addr_selects_stored_nonzero_register(dut):
    """rs2_data follows rs2_addr to a stored nonzero value with no clock edge."""
    zero_reg = 0x00
    target_reg = 0x0B
    stored_word = 0xC3A51E87

    async def settle():
        await Timer(1, unit="ns")

    def check(signal, expected, label):
        observed = int(signal.value)
        assert observed == expected, (
            f"{label}: expected 0x{expected:08X}, observed 0x{observed:08X}"
        )

    # Drive every input to a known value and assert the asynchronous reset.
    dut.clk.value = 0
    dut.we.value = 0
    dut.rs1_addr.value = zero_reg
    dut.rs2_addr.value = zero_reg
    dut.rd_addr.value = zero_reg
    dut.rd_data.value = 0x00000000
    dut.rst.value = 1
    await settle()

    dut.rst.value = 0
    await settle()

    # Support only: one enabled write to the target register.
    dut.we.value = 1
    dut.rd_addr.value = target_reg
    dut.rd_data.value = stored_word
    await settle()

    dut.clk.value = 1
    await settle()

    dut.clk.value = 0
    await settle()

    # Disable writing and remove the word from the write port, so that only
    # the stored register content can supply it to a read port.
    dut.we.value = 0
    dut.rd_addr.value = zero_reg
    dut.rd_data.value = 0x00000000
    await settle()

    check(dut.rs2_data, 0x00000000, "rs2_data with rs2_addr selecting x0")
    check(dut.rs1_data, 0x00000000, "rs1_data before the rs2_addr change")

    # Focal stimulus: change only rs2_addr, with no further clock activity.
    dut.rs2_addr.value = target_reg
    await settle()

    check(
        dut.rs2_data,
        stored_word,
        f"rs2_data with rs2_addr selecting x{target_reg}",
    )
    check(dut.rs1_data, 0x00000000, "rs1_data after the rs2_addr change")
