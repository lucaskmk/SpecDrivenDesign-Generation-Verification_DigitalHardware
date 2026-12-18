import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_halt_loop_holds_pc_after_reset_release(dut):
    """A3: after reset release, the halt encoding holds pc at 0x00000000."""
    # Drive every input port to a known value. The halt encoding is applied
    # for the whole window: jump='1', branch_taken='0', imm_j=0x00000000.
    # The don't-care operands are held at mutually distinguishable non-zero
    # patterns that differ from the reset address and from the result of
    # every other selection rule:
    #   branch target would be 0x00000000 + 0x2468ACE0 = 0x2468ACE0
    #   JALR target would be (0xDEADBEEF + 0x12345678) & 0xFFFFFFFE
    #                  = 0xF1234566
    #   sequential target would be 0x00000000 + 4 = 0x00000004
    dut.clk.value = 0
    dut.rst.value = 1
    dut.imm_b.value = 0x2468ACE0
    dut.imm_j.value = 0x00000000
    dut.imm_i.value = 0x12345678
    dut.rs1.value = 0xDEADBEEF
    dut.branch_taken.value = 0
    dut.jump.value = 1

    # Precondition (support only): asynchronous reset forces pc to the reset
    # address with no rising edge pending. This reuses the relation already
    # witnessed by the reset cases and merely establishes the starting state.
    await Timer(2, unit="ns")
    assert int(dut.pc.value) == 0x00000000, (
        f"expected pc=0x00000000 during reset, got {int(dut.pc.value):#010x}"
    )

    # Deassert reset. Before any rising edge, no selection has taken effect,
    # so pc must still read the reset address.
    dut.rst.value = 0
    await Timer(2, unit="ns")
    assert int(dut.pc.value) == 0x00000000, (
        f"expected pc=0x00000000 immediately after reset release, "
        f"got {int(dut.pc.value):#010x}"
    )

    # Post-release window: apply four rising edges with the halt encoding
    # held stable. Each edge loads pc + imm_j = 0x00000000 + 0x00000000,
    # so pc must remain 0x00000000 throughout. Because every don't-care
    # operand is non-zero and distinguishable from the reset address, the
    # equality check below also witnesses that imm_b, imm_i and rs1 are
    # inert under the JAL encoding: any wrong selection would appear as a
    # non-zero pc.
    for edge in range(4):
        dut.clk.value = 1
        await Timer(1, unit="ns")
        dut.clk.value = 0
        await Timer(1, unit="ns")
        observed = int(dut.pc.value)
        assert observed == 0x00000000, (
            f"expected pc=0x00000000 on halt edge {edge + 1}, "
            f"got {observed:#010x}"
        )
