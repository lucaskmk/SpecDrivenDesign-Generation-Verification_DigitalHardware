import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_lsu_ex_halfword_odd_offset_is_misaligned(dut):
    """A halfword-size EX access at an odd address offset asserts ex_misaligned."""
    # EX side: halfword load/store class (LH/SH) with address offset bit 0 set.
    dut.ex_funct3.value = 0x1
    dut.ex_addr_lo.value = 0x1

    # MEM side: word size at an aligned offset, so only the EX inputs can raise the flag.
    dut.mem_funct3.value = 0x2
    dut.mem_addr_lo.value = 0x0
    dut.mem_store_value.value = 0x00000000
    dut.data_read_data.value = 0x00000000

    await Timer(1, unit="ns")

    observed = dut.ex_misaligned.value
    assert observed.is_resolvable, (
        f"ex_misaligned: expected a binary value of 1, observed {observed}"
    )
    assert int(observed) == 1, (
        "ex_misaligned for ex_funct3=0x1, ex_addr_lo=0x1: "
        f"expected 1, observed {observed}"
    )
