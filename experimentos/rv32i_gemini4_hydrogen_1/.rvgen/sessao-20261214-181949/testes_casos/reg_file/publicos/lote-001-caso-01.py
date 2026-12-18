import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_reg_file_synchronous_write_indexing_and_isolation(dut):
    """Verify synchronous writes store 32-bit data only into the addressed non-zero register."""
    cocotb.start_soon(Clock(dut.clk, 100, unit="ns").start())

    # Establish a cleared state with asynchronous reset before driving focal writes
    dut.rst.value = 1
    dut.we.value = 0
    dut.rs1_addr.value = 0x01
    dut.rs2_addr.value = 0x1F
    dut.rd_addr.value = 0x01
    dut.rd_data.value = 0x00000000
    await Timer(1, unit="ns")

    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Representative non-zero registers: single-bit boundaries, adjacent indices, and x31
    write_sequence = [
        (0x01, 0xA5010101),
        (0x02, 0x5A020202),
        (0x03, 0xF003030F),
        (0x04, 0x0F0404F0),
        (0x08, 0x80080801),
        (0x0F, 0x7FFF0F0F),
        (0x10, 0x80001010),
        (0x1E, 0x55551E1E),
        (0x1F, 0xAAAA1F1F),
    ]

    expected_regs = {addr: 0x00000000 for addr in range(0x01, 0x20)}

    for target_addr, pattern in write_sequence:
        dut.we.value = 1
        dut.rd_addr.value = target_addr
        dut.rd_data.value = pattern
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        dut.we.value = 0

        expected_regs[target_addr] = pattern

        # Query both read ports across all non-zero registers to verify target capture and isolation
        for addr in range(0x01, 0x20):
            peer_addr = 0x20 - addr
            dut.rs1_addr.value = addr
            dut.rs2_addr.value = peer_addr
            await Timer(1, unit="ns")

            obs_rs1 = int(dut.rs1_data.value)
            exp_rs1 = expected_regs[addr]
            assert obs_rs1 == exp_rs1, (
                f"After writing 0x{pattern:08X} to reg 0x{target_addr:02X}, "
                f"rs1_addr=0x{addr:02X}: expected 0x{exp_rs1:08X}, got 0x{obs_rs1:08X}"
            )

            obs_rs2 = int(dut.rs2_data.value)
            exp_rs2 = expected_regs[peer_addr]
            assert obs_rs2 == exp_rs2, (
                f"After writing 0x{pattern:08X} to reg 0x{target_addr:02X}, "
                f"rs2_addr=0x{peer_addr:02X}: expected 0x{exp_rs2:08X}, got 0x{obs_rs2:08X}"
            )
