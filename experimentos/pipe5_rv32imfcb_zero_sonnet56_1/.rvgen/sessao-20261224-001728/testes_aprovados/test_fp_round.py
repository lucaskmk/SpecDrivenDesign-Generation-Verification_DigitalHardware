import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def smoke_fp_round_packs_one(dut):
    """Exact 1.0 on the numeric path is packed with no flags."""
    dut.sign.value = 0
    dut.exp.value = 127
    dut.mant.value = 0x4000000
    dut.rm.value = 0x0
    dut.special.value = 0
    dut.special_result.value = 0xA5C35A3C
    dut.special_flags.value = 0x15

    await Timer(1, unit="ns")

    observed = (int(dut.result.value), int(dut.flags.value))
    assert observed == (0x3F800000, 0x00), (
        f"expected result=0x3F800000 flags=0x00, "
        f"observed result=0x{observed[0]:08X} flags=0x{observed[1]:02X}"
    )
