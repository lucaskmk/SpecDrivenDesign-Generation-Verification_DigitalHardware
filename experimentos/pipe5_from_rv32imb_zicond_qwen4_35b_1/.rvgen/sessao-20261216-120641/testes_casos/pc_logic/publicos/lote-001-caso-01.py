import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_next_pc_sequential_route(dut):
    """Class B1: with pc_src held at the sequential (not-taken) code,
    next_pc routes to the sequential successor pc + 4."""
    # Distinguishing input set S: the four candidate targets are pairwise
    # distinct (pc+4 = 0x00001004, JAL = 0x00001010, branch = 0x00001020,
    # JALR = 0x00002030), so the sequential route is unambiguous.
    dut.pc.value = 0x00001000
    dut.imm_i.value = 0x00000030
    dut.imm_b.value = 0x00000020
    dut.imm_j.value = 0x00000010
    dut.rs1_data.value = 0x00002000
    # Hold the selector at the sequential / not-taken code only.
    dut.pc_src.value = 0b00

    # pc_logic is combinational and stateless: let the outputs settle at a
    # single evaluation instant.
    await Timer(1, unit="ns")

    # Focal behavior: next_pc equals the sequential successor pc + 4.
    assert int(dut.next_pc.value) == 0x00001004, (
        f"expected next_pc = 0x00001004, observed 0x{int(dut.next_pc.value):08X}"
    )

    # Always-on second observable: pc_plus4 equals pc + 4.
    assert int(dut.pc_plus4.value) == 0x00001004, (
        f"expected pc_plus4 = 0x00001004, observed 0x{int(dut.pc_plus4.value):08X}"
    )

    # On the sequential route next_pc coincides with pc_plus4.
    assert int(dut.next_pc.value) == int(dut.pc_plus4.value), (
        f"expected next_pc = pc_plus4 = 0x{int(dut.pc_plus4.value):08X}, "
        f"observed next_pc = 0x{int(dut.next_pc.value):08X}"
    )
