import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_reset_release_chaining(dut):
    """TC-04: Reset release chains from address zero.

    Verifies that after rst is asynchronously deasserted, the first committed
    rising edge loads the successor of the reset vector (0x00000004), and each
    subsequent committed edge advances instr_addr by exactly one instruction
    stride (4 bytes), proving the successor is computed from pc=0x00000000
    rather than from any pre-reset value.
    """
    # Legal non-transfer program: each addi advances pc by 4.
    # The halt loop is never reached within the observed cycle count.
    program = assemble_rv32i("""
        addi x1, x0, 1
        addi x2, x1, 2
        addi x3, x2, 3
        addi x4, x3, 4
        addi x5, x4, 5
        addi x6, x5, 6
        halt: jal x0, halt
    """)

    # ---- Phase 1: Asserted reset with quiescent clock (support witness) ----
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000

    await Timer(2, unit="ns")

    # Reset holds instr_addr at the reset vector with no committed edge.
    addr = int(dut.instr_addr.value)
    assert addr == 0x00000000, (
        f"reset: expected instr_addr=0x00000000, observed 0x{addr:08X}"
    )
    dw = int(dut.data_write.value)
    assert dw == 0x0, (
        f"reset: expected data_write=0x0, observed 0x{dw:X}"
    )
    dwid = int(dut.data_width.value)
    assert dwid == 0x0, (
        f"reset: expected data_width=0x0, observed 0x{dwid:X}"
    )

    # ---- Phase 2: Release reset (asynchronous, level-sensitive) ----
    # Drive the legal non-transfer instruction resident at the reset vector.
    dut.instr_data.value = program[0x00000000]
    await Timer(1, unit="ns")

    # Deassert rst without requiring any clock boundary.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # After release but before the first committed edge, pc still holds 0x0.
    addr = int(dut.instr_addr.value)
    assert addr == 0x00000000, (
        f"post-release pre-edge: expected instr_addr=0x00000000, "
        f"observed 0x{addr:08X}"
    )

    # ---- Phase 3: Committed cycles — verify PC chaining from reset vector ----
    # Apply 6 rising edges. After each, instr_addr must equal cycle * 4,
    # proving the successor was computed from pc=0x00000000 and advances
    # by exactly one instruction stride per committed cycle.
    for cycle in range(1, 7):
        expected_addr = cycle * 4

        # Create a rising edge on clk.
        dut.clk.value = 1
        await Timer(1, unit="ns")

        # Sample combinational outputs after sequential logic has settled.
        addr = int(dut.instr_addr.value)
        assert addr == expected_addr, (
            f"cycle {cycle}: expected instr_addr=0x{expected_addr:08X}, "
            f"observed 0x{addr:08X}"
        )

        # Data bus must remain idle throughout (no store in flight).
        dw = int(dut.data_write.value)
        assert dw == 0x0, (
            f"cycle {cycle}: expected data_write=0x0, observed 0x{dw:X}"
        )
        dwid = int(dut.data_width.value)
        assert dwid == 0x0, (
            f"cycle {cycle}: expected data_width=0x0, observed 0x{dwid:X}"
        )

        # Update instruction memory for the next cycle's fetch address.
        # The DUT presents instr_addr = expected_addr combinationally;
        # instr_data must be stable before the next rising edge.
        dut.instr_data.value = program[expected_addr]
        await Timer(1, unit="ns")

        # Return clk to low in preparation for the next rising edge.
        dut.clk.value = 0
        await Timer(1, unit="ns")
