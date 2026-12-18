import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_idle_control_outputs_inactive_tuple(dut):
    """C_idle: neither is_load nor is_store asserted -> inactive output tuple.

    Focal behavior: with both control inputs deasserted, the component must
    output load_data = 0x00000000, store_data_out = 0x00000000 and
    data_width = 0x0 (byte width), independent of addr, read_data,
    store_data_in and funct3.
    """
    # Present one input tuple with both control inputs deasserted.
    # funct3 = 0x0 is a valid load encoding (LB); addr, read_data and
    # store_data_in are arbitrary values.
    dut.addr.value = 0x00001003
    dut.store_data_in.value = 0xA5C31E0F
    dut.read_data.value = 0x807F01FE
    dut.funct3.value = 0x0  # LB, a valid load encoding
    dut.is_load.value = 0
    dut.is_store.value = 0

    # Purely combinational component: allow the outputs to settle.
    await Timer(1, unit="ns")

    load_data = int(dut.load_data.value)
    store_data_out = int(dut.store_data_out.value)
    data_width = int(dut.data_width.value)

    assert load_data == 0x00000000, (
        f"expected load_data=0x00000000 for C_idle, observed 0x{load_data:08X}"
    )
    assert store_data_out == 0x00000000, (
        f"expected store_data_out=0x00000000 for C_idle, "
        f"observed 0x{store_data_out:08X}"
    )
    assert data_width == 0x0, (
        f"expected data_width=0x0 (byte width) for C_idle, "
        f"observed 0x{data_width:X}"
    )
