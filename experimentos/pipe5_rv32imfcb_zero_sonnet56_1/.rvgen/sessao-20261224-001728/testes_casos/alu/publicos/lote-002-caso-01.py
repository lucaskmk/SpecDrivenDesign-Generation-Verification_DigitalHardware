import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def reserved_selectors_drive_zero(dut):
    """Every unassigned selector (37..63) drives an all-zero result."""
    operand_a = 0x90F0C3A5
    operand_b = 0x3CA50F07

    async def settle_and_read(selector):
        """Drive only op, wait for settling and return the raw result value."""
        dut.op.value = selector
        await Timer(1, unit="ns")
        return dut.result.value

    # Initialize every input; the operands stay unchanged from here on.
    dut.a.value = operand_a
    dut.b.value = operand_b

    # Support only: ADD (code 0) shows a nonzero output before the sweep.
    support = await settle_and_read(0x00)
    assert support.is_resolvable, (
        f"support selector 0: expected 0xCD95D2AC, observed unresolved {support}"
    )
    assert int(support) == 0xCD95D2AC, (
        f"support selector 0: expected 0xCD95D2AC, observed 0x{int(support):08X}"
    )

    for selector in range(37, 64):
        observed = await settle_and_read(selector)
        assert observed.is_resolvable, (
            f"selector {selector}: expected 0x00000000, "
            f"observed unresolved {observed}"
        )
        assert int(observed) == 0x00000000, (
            f"selector {selector}: expected 0x00000000, "
            f"observed 0x{int(observed):08X}"
        )
