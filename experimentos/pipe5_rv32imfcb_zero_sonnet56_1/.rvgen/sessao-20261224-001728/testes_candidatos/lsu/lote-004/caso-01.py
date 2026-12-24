import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_lsu_byte_access_at_odd_offset_is_not_misaligned(dut):
    """A byte-size EX access at an odd address offset is never misaligned."""
    # EX side under test: byte size (LB/SB) at odd offset 1.
    dut.ex_funct3.value = 0x0
    dut.ex_addr_lo.value = 0x1

    # MEM side held constant; it must not influence the EX-side decision.
    dut.mem_funct3.value = 0x2
    dut.mem_addr_lo.value = 0x1
    dut.mem_store_value.value = 0x00000000
    dut.data_read_data.value = 0x00000000

    await Timer(1, unit="ns")

    observed = dut.ex_misaligned.value
    assert str(observed) in ("0", "1"), (
        f"ex_misaligned: expected a binary value, observed {observed}"
    )
    assert int(observed) == 0, (
        f"ex_misaligned: expected 0 for a byte access at offset 0x1, "
        f"observed {observed}"
    )
