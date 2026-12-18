import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_branch_unit_blt_signed_sign_boundary(dut):
    """Smoke test: BLT (funct3 = 0x4) with rs1 = 0x80000000 (-2^31) and rs2 = 0x00000001.

    Signed interpretation: -2^31 < 1, so taken must be '1'.
    """
    # Drive every input to a known value before the first read.
    dut.rs1_data.value = 0x80000000
    dut.rs2_data.value = 0x00000001
    dut.funct3.value = 0x4  # BLT

    # Combinational settling: no clock edge is used.
    await Timer(1, unit="ns")

    observed = int(dut.taken.value)
    expected = 1
    assert observed == expected, (
        f"BLT with rs1=0x80000000, rs2=0x00000001: "
        f"expected taken={expected:#x}, observed taken={observed:#x}"
    )
