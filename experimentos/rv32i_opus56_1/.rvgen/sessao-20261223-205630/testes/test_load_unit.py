import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_load_unit_smoke(dut):
    """Smoke test: LB at byte offset 1 selects and sign-extends byte 0xF1."""
    dut.mem_data.value = 0x8372F164
    dut.addr_low.value = 0x1
    dut.funct3.value = 0x0

    await Timer(1, unit="ns")

    expected = 0xFFFFFFF1
    observed = dut.load_data.value
    assert observed == expected, (
        f"LB mem_data=0x8372F164 addr_low=0x1: "
        f"expected load_data=0x{expected:08X}, observed {observed}"
    )
