import cocotb
from cocotb.triggers import Timer

try:
    from riscv_asm import assemble_rv32imfcb_zicond_zicsr
except ImportError:
    from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


@cocotb.test()
async def c_sub_maps_three_bit_register_fields(dut):
    """C.SUB maps rd'/rs1' and rs2' to x8..x15 in their correct roles."""
    # x10 and x13 are different registers, so swapped routing changes the result.
    compressed_source = "c.sub x10, x13"
    canonical_source = "sub x10, x10, x13"

    # Keep only the first halfword so that raw[31:16] is zero.
    raw = assemble_rv32imfcb_zicond_zicsr(compressed_source)[0] & 0xFFFF
    expected_instr = assemble_rv32imfcb_zicond_zicsr(canonical_source)[0]

    assert raw & 0x3 != 0x3, (
        f"stimulus '{compressed_source}': expected a 16-bit encoding, "
        f"observed 0x{raw:08X}"
    )

    dut.raw.value = raw
    await Timer(1, unit="ns")

    observed = (
        int(dut.instr_out.value),
        int(dut.is_compressed.value),
        int(dut.illegal.value),
    )
    expected = (expected_instr, 1, 0)

    assert observed == expected, (
        f"raw=0x{raw:08X} ({compressed_source}): expected "
        "(instr_out, is_compressed, illegal) = "
        f"(0x{expected[0]:08X}, {expected[1]}, {expected[2]}), observed "
        f"(0x{observed[0]:08X}, {observed[1]}, {observed[2]})"
    )
