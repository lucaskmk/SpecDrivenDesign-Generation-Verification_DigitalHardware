import cocotb
from cocotb.triggers import Timer

# One aligned word-load scenario class: store disabled, load enabled, word width.
ALIGNED_WORD_ADDR = 0x00000020
RS2_VALUE = 0xA1B2C3D4
WORD_WIDTH = 0x2  # mem_width "10"
WORD_A = 0xDEADBEEF
WORD_B = 0x01020304


async def _drive_word_load(dut, read_word, load_signed):
    """Drive all seven public mem_if inputs for an enabled aligned word load."""
    dut.alu_result.value = ALIGNED_WORD_ADDR & 0xFFFFFFFF
    dut.rs2_data.value = RS2_VALUE & 0xFFFFFFFF
    dut.mem_write.value = 0
    dut.mem_width.value = WORD_WIDTH & 0x3
    dut.load_en.value = 1
    dut.load_signed.value = load_signed
    dut.data_read_data.value = read_word & 0xFFFFFFFF

    # mem_if is combinational and has no clock port: settle after driving inputs.
    await Timer(1, unit="ns")


def _sample_outputs(dut):
    """Sample all five public outputs after settling."""
    return {
        "data_addr": int(dut.data_addr.value),
        "data_write": dut.data_write.value,
        "data_width": int(dut.data_width.value),
        "data_write_data": int(dut.data_write_data.value),
        "load_data": int(dut.load_data.value),
    }


@cocotb.test()
async def test_mem_if_enabled_word_load_returns_full_read_word(dut):
    # Scenario 1: enabled word load, aligned address, load_signed = 0.
    await _drive_word_load(dut, WORD_A, 0)
    obs = _sample_outputs(dut)
    assert obs["data_addr"] == ALIGNED_WORD_ADDR, (
        f"expected data_addr=0x{ALIGNED_WORD_ADDR:08x}, "
        f"observed data_addr=0x{obs['data_addr']:08x}"
    )
    assert obs["data_write"] == 0, (
        f"expected data_write=0, observed data_write={obs['data_write']}"
    )
    assert obs["load_data"] == WORD_A, (
        f"expected load_data=0x{WORD_A:08x} with load_signed=0, "
        f"observed load_data=0x{obs['load_data']:08x}"
    )

    # Scenario 2: only load_signed changes; a word load must ignore it.
    await _drive_word_load(dut, WORD_A, 1)
    obs = _sample_outputs(dut)
    assert obs["data_addr"] == ALIGNED_WORD_ADDR, (
        f"expected data_addr=0x{ALIGNED_WORD_ADDR:08x}, "
        f"observed data_addr=0x{obs['data_addr']:08x}"
    )
    assert obs["data_write"] == 0, (
        f"expected data_write=0, observed data_write={obs['data_write']}"
    )
    assert obs["load_data"] == WORD_A, (
        f"expected load_data=0x{WORD_A:08x} with load_signed=1, "
        f"observed load_data=0x{obs['load_data']:08x}"
    )

    # Scenario 3: only data_read_data changes; load_data must become the new full word.
    await _drive_word_load(dut, WORD_B, 1)
    obs = _sample_outputs(dut)
    assert obs["data_addr"] == ALIGNED_WORD_ADDR, (
        f"expected data_addr=0x{ALIGNED_WORD_ADDR:08x}, "
        f"observed data_addr=0x{obs['data_addr']:08x}"
    )
    assert obs["data_write"] == 0, (
        f"expected data_write=0, observed data_write={obs['data_write']}"
    )
    assert obs["load_data"] == WORD_B, (
        f"expected load_data=0x{WORD_B:08x} after changing only data_read_data, "
        f"observed load_data=0x{obs['load_data']:08x}"
    )
