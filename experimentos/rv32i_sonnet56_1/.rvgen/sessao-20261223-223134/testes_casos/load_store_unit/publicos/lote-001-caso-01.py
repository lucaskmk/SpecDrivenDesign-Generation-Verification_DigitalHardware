import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def data_width_follows_funct3_for_byte_access(dut):
    """data_width reports the byte code from funct3 during a memory access."""
    # Signed byte load (LB), flagged as a memory access, at the lowest byte lane.
    dut.funct3.value = 0x0
    dut.is_mem.value = 1
    dut.addr_low.value = 0x0
    dut.data_read_data.value = 0x7FC35A91

    # Combinational component: only let the outputs settle.
    await Timer(1, unit="ns")

    # int() covers both bits and fails if either one is unresolved.
    observed = int(dut.data_width.value)
    assert observed == 0x0, (
        f"LB data_width with is_mem=1: expected 0x0, observed 0x{observed:X}"
    )
