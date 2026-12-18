import cocotb
from cocotb.triggers import Timer


async def _write_reg(dut, addr: int, value: int) -> None:
    dut.we.value = 1
    dut.rd_addr.value = addr
    dut.rd_data.value = value
    await Timer(1, unit="ns")
    dut.clk.value = 1
    await Timer(5, unit="ns")
    dut.clk.value = 0
    await Timer(5, unit="ns")


@cocotb.test()
async def test_reg_file_async_reset_clears_nonzero_state(dut):
    """Verify asynchronous reset zeroes read outputs and clears stored register state."""
    dut.clk.value = 0
    dut.rst.value = 1
    dut.we.value = 0
    dut.rs1_addr.value = 0x00
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    await Timer(1, unit="ns")

    dut.rst.value = 0
    await Timer(1, unit="ns")

    rep_regs = [
        (0x01, 0x11223344),
        (0x0A, 0x55667788),
        (0x15, 0x99AABBCC),
        (0x1F, 0xDEADBEEF),
    ]

    for addr, value in rep_regs:
        await _write_reg(dut, addr, value)

    dut.we.value = 0
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    await Timer(1, unit="ns")

    # Confirm representative registers hold distinguishable non-zero values before reset.
    for idx, (addr1, exp1) in enumerate(rep_regs):
        addr2, exp2 = rep_regs[(idx + 1) % len(rep_regs)]
        dut.rs1_addr.value = addr1
        dut.rs2_addr.value = addr2
        await Timer(1, unit="ns")

        obs1 = int(dut.rs1_data.value)
        obs2 = int(dut.rs2_data.value)
        assert obs1 == exp1, (
            f"Pre-reset rs1_data mismatch at addr=0x{addr1:02X}: "
            f"expected 0x{exp1:08X}, got 0x{obs1:08X}"
        )
        assert obs2 == exp2, (
            f"Pre-reset rs2_data mismatch at addr=0x{addr2:02X}: "
            f"expected 0x{exp2:08X}, got 0x{obs2:08X}"
        )

    # Assert asynchronous reset with write-enable inactive and clock stationary at 0.
    dut.we.value = 0
    dut.rst.value = 1
    await Timer(1, unit="ns")

    for idx, (addr1, _) in enumerate(rep_regs):
        addr2, _ = rep_regs[(idx + 1) % len(rep_regs)]
        dut.rs1_addr.value = addr1
        dut.rs2_addr.value = addr2
        await Timer(1, unit="ns")

        obs1 = int(dut.rs1_data.value)
        obs2 = int(dut.rs2_data.value)
        assert obs1 == 0x00000000, (
            f"During async reset at rs1_addr=0x{addr1:02X}: "
            f"expected 0x00000000, got 0x{obs1:08X}"
        )
        assert obs2 == 0x00000000, (
            f"During async reset at rs2_addr=0x{addr2:02X}: "
            f"expected 0x00000000, got 0x{obs2:08X}"
        )

    # Deassert reset with write-enable inactive and clock still stationary at 0.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    for idx, (addr1, _) in enumerate(rep_regs):
        addr2, _ = rep_regs[(idx + 1) % len(rep_regs)]
        dut.rs1_addr.value = addr1
        dut.rs2_addr.value = addr2
        await Timer(1, unit="ns")

        obs1 = int(dut.rs1_data.value)
        obs2 = int(dut.rs2_data.value)
        assert obs1 == 0x00000000, (
            f"Post-reset rs1_data not cleared at addr=0x{addr1:02X}: "
            f"expected 0x00000000, got 0x{obs1:08X}"
        )
        assert obs2 == 0x00000000, (
            f"Post-reset rs2_data not cleared at addr=0x{addr2:02X}: "
            f"expected 0x00000000, got 0x{obs2:08X}"
        )
