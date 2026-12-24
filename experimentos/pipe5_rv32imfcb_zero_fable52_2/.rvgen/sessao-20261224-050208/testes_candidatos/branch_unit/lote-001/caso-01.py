import cocotb
from cocotb.triggers import Timer

MASK32 = 0xFFFFFFFF

# Base vector (already witnessed by the uncompressed link test)
BASE_PC = 0x00001000
BASE_IMM = 0x00000124
BASE_RS1 = 0x00020007
BASE_RS2 = 0x00300000
FUNCT3_BEQ = 0x0


def model_link(pc, is_compressed):
    """Reference model: link = pc + 2 (compressed) or pc + 4, 32-bit modular."""
    return (pc + (2 if is_compressed else 4)) & MASK32


def drive_base_vector(dut, is_compressed):
    """Drive every input port: base vector, no control-class flag asserted."""
    dut.pc.value = BASE_PC
    dut.imm.value = BASE_IMM
    dut.rs1_data.value = BASE_RS1
    dut.rs2_data.value = BASE_RS2
    dut.funct3.value = FUNCT3_BEQ
    dut.is_branch.value = 0
    dut.is_jal.value = 0
    dut.is_jalr.value = 0
    dut.is_compressed.value = is_compressed


def sample_resolved_link(dut, label):
    """Sample link, requiring every bit to be a resolved '0' or '1'."""
    raw = str(dut.link.value)
    assert len(raw) == 32, (
        f"{label}: link width mismatch: expected 32 bits, observed {len(raw)} bits"
    )
    assert all(ch in "01" for ch in raw), (
        f"{label}: link has unresolved bits: expected only 0/1 on all 32 bits, "
        f"observed '{raw}'"
    )
    return int(dut.link.value)


@cocotb.test()
async def test_link_compressed_is_pc_plus_2(dut):
    """link = pc + 2 when is_compressed = '1' on the base vector, no class flag."""
    # Reference point: same vector with is_compressed deasserted (pc + 4)
    drive_base_vector(dut, 0)
    await Timer(1, unit="ns")

    expected_uncompressed = model_link(BASE_PC, 0)
    link_uncompressed = sample_resolved_link(dut, "is_compressed=0")
    assert link_uncompressed == expected_uncompressed, (
        f"uncompressed link mismatch: expected 0x{expected_uncompressed:08X}, "
        f"observed 0x{link_uncompressed:08X}"
    )

    # New factor: only is_compressed changes, from deasserted to asserted
    drive_base_vector(dut, 1)
    await Timer(1, unit="ns")

    expected_compressed = model_link(BASE_PC, 1)
    link_compressed = sample_resolved_link(dut, "is_compressed=1")
    assert link_compressed == expected_compressed, (
        f"compressed link mismatch: expected 0x{expected_compressed:08X} (pc + 2), "
        f"observed 0x{link_compressed:08X}"
    )

    # The two observations on the same pc must differ by exactly 2 (mod 2^32)
    difference = (link_uncompressed - link_compressed) & MASK32
    assert difference == 0x00000002, (
        f"link increment difference mismatch: expected 0x00000002, "
        f"observed 0x{difference:08X} "
        f"(uncompressed 0x{link_uncompressed:08X}, compressed 0x{link_compressed:08X})"
    )
