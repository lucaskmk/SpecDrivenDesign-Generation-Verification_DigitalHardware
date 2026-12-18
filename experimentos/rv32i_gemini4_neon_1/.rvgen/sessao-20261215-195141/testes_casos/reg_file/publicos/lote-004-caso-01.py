import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


@cocotb.test()
async def test_reg_file_we_deasserted_hold(dut):
    """Verify a writable non-zero register retains its value when rst=0 and we=0."""
    target_reg = 0x05
    initial_value = 0x12345678
    blocked_value = 0xA5A55A5A

    dut.clk.value = 0
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Establish a known cleared state via asynchronous active-high reset.
    dut.rst.value = 1
    dut.we.value = 0
    dut.rs1_addr.value = target_reg
    dut.rs2_addr.value = 0x00
    dut.rd_addr.value = 0x00
    dut.rd_data.value = 0x00000000
    await Timer(1, unit="ns")
    dut.rst.value = 0

    # Support sequence: populate the target writable register with an initial non-zero value.
    dut.we.value = 1
    dut.rd_addr.value = target_reg
    dut.rd_data.value = initial_value
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    pre_hold = int(dut.rs1_data.value)
    assert pre_hold == initial_value, (
        f"Precondition failed for reg 0x{target_reg:02X}: "
        f"expected 0x{initial_value:08X}, got 0x{pre_hold:08X}"
    )

    # Focal stimulus: target the same register with distinct rd_data while we=0 and rst=0.
    dut.we.value = 0
    dut.rd_addr.value = target_reg
    dut.rd_data.value = blocked_value
    dut.rs1_addr.value = target_reg
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    observed = int(dut.rs1_data.value)
    assert observed == initial_value, (
        f"Expected reg 0x{target_reg:02X} on rs1_data to retain 0x{initial_value:08X} "
        f"when we=0 (blocked rd_data=0x{blocked_value:08X}), got 0x{observed:08X}"
    )
