import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_halfword_selection_by_addr1(dut):
    """Class C: halfword field selection steered by addr(1), not addr(0)."""
    # Reference word with four distinct byte lanes and MSB set.
    # Lower halfword = 0x4321 (bit 15 = 0), upper halfword = 0x8765 (bit 15 = 1).
    dut.mem_data.value = 0x87654321

    # Signed halfword load (LH): funct3 = "001", load active.
    dut.funct3.value = 0x1   # "001" = LH
    dut.load.value = 1       # load active

    # Hold addr(0) = 1 (nonzero) in both samples; vary only addr(1).

    # Sample 1: upper halfword selected (addr(1) = 1, addr(0) = 1).
    dut.addr.value = 0x00000003
    await Timer(1, unit="ns")
    result_upper = int(dut.result.value)
    assert result_upper == 0xFFFF8765, (
        f"LH with addr(1)=1: expected 0xFFFF8765, got {hex(result_upper)}"
    )

    # Sample 2: lower halfword selected (addr(1) = 0, addr(0) = 1).
    dut.addr.value = 0x00000001
    await Timer(1, unit="ns")
    result_lower = int(dut.result.value)
    assert result_lower == 0x00004321, (
        f"LH with addr(1)=0: expected 0x00004321, got {hex(result_lower)}"
    )

    # Pairwise distinct: proves addr(1), not addr(0), steers the selection.
    assert result_upper != result_lower, (
        f"results must differ: upper={hex(result_upper)}, lower={hex(result_lower)}"
    )
