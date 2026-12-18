import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_csr_unit_combinational_csr_illegal(dut):
    """Verify combinational csr_illegal legality across is_csr, csr_op, csr_addr, and rs1_addr."""
    dut.clk.value = 0
    dut.rst.value = 1
    dut.csr_addr.value = 0x340
    dut.csr_op.value = 0x0
    dut.is_csr.value = 0
    dut.rs1_addr.value = 0x00
    dut.rs1_data.value = 0x00000000
    dut.trap_enter.value = 0
    dut.trap_cause.value = 0x00000000
    dut.trap_pc.value = 0x00000000
    dut.trap_val.value = 0x00000000
    dut.is_mret.value = 0
    dut.instret_inc.value = 0

    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    async def check_illegal(is_csr, csr_op, csr_addr, rs1_addr, expected, label):
        dut.is_csr.value = is_csr
        dut.csr_op.value = csr_op
        dut.csr_addr.value = csr_addr
        dut.rs1_addr.value = rs1_addr
        await Timer(1, unit="ns")
        observed = int(dut.csr_illegal.value)
        assert observed == expected, (
            f"{label} (is_csr={is_csr}, csr_op=0x{csr_op:01X}, "
            f"csr_addr=0x{csr_addr:03X}, rs1_addr=0x{rs1_addr:02X}): "
            f"expected csr_illegal={expected}, got {observed}"
        )

    unencoded_ops = (0x0, 0x4)
    uncond_write_ops = (0x1, 0x5)
    set_clear_ops = (0x2, 0x3, 0x6, 0x7)
    legal_ops = uncond_write_ops + set_clear_ops
    ro_csrs = (0xC00, 0xC82, 0xF14)
    unimpl_csrs = (0x000, 0x304, 0xFFF)

    # 1. Inactive is_csr=0 must keep csr_illegal=0 across all invalid/illegal conditions.
    for op in unencoded_ops:
        await check_illegal(0, op, 0x340, 0x05, 0, "inactive is_csr with unencoded op")

    for addr in unimpl_csrs:
        await check_illegal(0, 0x1, addr, 0x05, 0, "inactive is_csr with unimplemented addr")

    for addr in ro_csrs:
        for op in uncond_write_ops:
            await check_illegal(0, op, addr, 0x00, 0, "inactive is_csr with RO unconditional write")
        for op in set_clear_ops:
            await check_illegal(0, op, addr, 0x05, 0, "inactive is_csr with RO set/clear write")

    # 2. Active is_csr=1 on writable scratchpad CSR (mscratch=0x340): legal ops must give 0.
    for op in legal_ops:
        for rs1 in (0x00, 0x05):
            await check_illegal(1, op, 0x340, rs1, 0, "active is_csr legal write/read on MRW CSR")

    # 3. Active is_csr=1 on representative read-only CSRs:
    #    - unconditional writes (0x1, 0x5) are always illegal (even for rs1_addr=0x00)
    #    - set/clear ops (0x2, 0x3, 0x6, 0x7) are legal when rs1_addr=0x00 and illegal when rs1_addr!=0x00
    for addr in ro_csrs:
        for op in uncond_write_ops:
            for rs1 in (0x00, 0x05):
                await check_illegal(1, op, addr, rs1, 1, "active is_csr unconditional write to RO CSR")
        for op in set_clear_ops:
            await check_illegal(1, op, addr, 0x00, 0, "active is_csr suppressed set/clear on RO CSR")
            await check_illegal(1, op, addr, 0x05, 1, "active is_csr effective set/clear on RO CSR")

    # 4. Active is_csr=1 with unencoded csr_op values (0x0, 0x4) must assert csr_illegal=1.
    for op in unencoded_ops:
        for rs1 in (0x00, 0x05):
            await check_illegal(1, op, 0x340, rs1, 1, "active is_csr unencoded csr_op")

    # 5. Active is_csr=1 on representative unimplemented CSR addresses must assert csr_illegal=1.
    for addr in unimpl_csrs:
        await check_illegal(1, 0x1, addr, 0x05, 1, "active is_csr write to unimplemented CSR")
        await check_illegal(1, 0x2, addr, 0x00, 1, "active is_csr rs1=0x00 read of unimplemented CSR")
