import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_lb_load_reports_byte_data_width(dut):
    """An active LB load (is_load='1', is_store='0', funct3="000") must
    report data_width = "00" (byte width).

    The stimulus tuple is identical to the support witness for the LB
    control/funct3 prerequisites (addr = 0x00001003, read_data = 0x807F01FE,
    store_data_in = 0xA5C31E0F). Only the previously unobserved output
    data_width is checked here; load_data and store_data_out are not asserted.
    """
    # Drive every input to a known value (active load, LB).
    dut.addr.value = 0x00001003
    dut.store_data_in.value = 0xA5C31E0F
    dut.read_data.value = 0x807F01FE
    dut.funct3.value = 0x0  # "000" -> LB
    dut.is_load.value = 1
    dut.is_store.value = 0

    # Combinational settling.
    await Timer(1, unit="ns")

    # LB is a byte access, so data_width must encode byte width ("00").
    observed_width = int(dut.data_width.value)
    assert observed_width == 0x0, (
        f"expected data_width=0x0 (byte) for LB, "
        f"observed 0x{observed_width:X}"
    )
