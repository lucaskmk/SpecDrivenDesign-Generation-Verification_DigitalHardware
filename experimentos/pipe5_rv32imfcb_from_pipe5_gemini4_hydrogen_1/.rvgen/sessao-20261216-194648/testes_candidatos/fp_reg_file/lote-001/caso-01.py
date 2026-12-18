import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_fp_reg_file_write_indexing_and_enable_gating(dut):
    """Verify full-range synchronous write indexing (0x00..0x1F) and fp_reg_write gating."""
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Drive all input ports to known values with asynchronous reset active
    dut.rst.value = 1
    dut.fs1_addr.value = 0x00
    dut.fs2_addr.value = 0x00
    dut.fs3_addr.value = 0x00
    dut.fd_addr.value = 0x00
    dut.fd_data.value = 0x00000000
    dut.fp_reg_write.value = 0
    await Timer(1, unit="ns")

    # Prerequisite: verify asynchronous reset clears read port output when rst = 1
    rst_obs = int(dut.fs1_data.value)
    assert rst_obs == 0x00000000, (
        f"Expected fs1_data = 0x00000000 while rst = 1, got 0x{rst_obs:08X}"
    )

    # Release reset before synchronous write sequence
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Pairwise-distinct non-zero 32-bit values for registers 0x00..0x1F
    expected = [0xA5000001 + (idx * 0x01010101) for idx in range(0x20)]

    # Sequentially write each register 0x00..0x1F with fp_reg_write = 1
    for write_idx in range(0x20):
        dut.fd_addr.value = write_idx
        dut.fd_data.value = expected[write_idx]
        dut.fp_reg_write.value = 1
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        # Deassert fp_reg_write so read port reflects stored state rather than bypass
        dut.fp_reg_write.value = 0
        for read_idx in range(0x20):
            dut.fs1_addr.value = read_idx
            await Timer(1, unit="ns")
            obs = int(dut.fs1_data.value)
            exp = expected[read_idx] if read_idx <= write_idx else 0x00000000
            assert obs == exp, (
                f"After writing fd_addr=0x{write_idx:02X}, expected fs1_data at "
                f"fs1_addr=0x{read_idx:02X} to be 0x{exp:08X}, got 0x{obs:08X}"
            )

    # Verify fp_reg_write = 0 blocks writes to populated registers including f0 (0x00)
    for target_idx in (0x00, 0x01, 0x1F):
        new_data = 0xDEAD0000 | target_idx
        dut.fd_addr.value = target_idx
        dut.fd_data.value = new_data
        dut.fp_reg_write.value = 0
        dut.fs1_addr.value = target_idx
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        obs = int(dut.fs1_data.value)
        exp = expected[target_idx]
        assert obs == exp, (
            f"With fp_reg_write = 0 and fd_data = 0x{new_data:08X}, expected stored "
            f"register 0x{target_idx:02X} to remain 0x{exp:08X}, got 0x{obs:08X}"
        )
