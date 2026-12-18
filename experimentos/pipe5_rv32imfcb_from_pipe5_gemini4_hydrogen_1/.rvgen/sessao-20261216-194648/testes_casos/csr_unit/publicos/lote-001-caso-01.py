import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_csr_unit_combinational_legality(dut):
    """Verify combinational csr_illegal classification across csr_op, RO CSRs, and unimplemented addresses."""
    # Drive all inputs to known post-reset idle values (clk held at 0, all synchronous strobes inactive)
    dut.clk.value = 0
    dut.rst.value = 1
    dut.csr_addr.value = 0x340
    dut.csr_op.value = 0x2
    dut.csr_wdata.value = 0x00000000
    dut.csr_we_req.value = 0
    dut.csr_commit.value = 0
    dut.fp_commit.value = 0
    dut.fp_flags_in.value = 0x00
    dut.fp_dirty.value = 0
    dut.trap_enter.value = 0
    dut.trap_pc.value = 0x00000000
    dut.trap_cause.value = 0x00000000
    dut.trap_val.value = 0x00000000
    dut.mret_exec.value = 0
    dut.instret_inc.value = 0

    await Timer(1, unit="ns")

    # Deassert asynchronous reset and allow post-reset combinational state to stabilize
    dut.rst.value = 0
    await Timer(1, unit="ns")

    fs_off = int(dut.fs_off_out.value)
    assert fs_off == 0, f"Expected fs_off_out=0 after async reset, got {fs_off}"

    # 1. Probe all 8 csr_op encodings (0x0..0x7) on an implemented writable CSR (mscratch = 0x340)
    valid_ops = {0x1, 0x2, 0x3, 0x5, 0x6, 0x7}
    dut.csr_addr.value = 0x340
    dut.csr_we_req.value = 1
    dut.csr_wdata.value = 0x12345678

    for op in range(8):
        dut.csr_op.value = op
        await Timer(1, unit="ns")
        expected_illegal = 0 if op in valid_ops else 1
        observed_illegal = int(dut.csr_illegal.value)
        observed_rdata = int(dut.csr_rdata.value)
        assert observed_illegal == expected_illegal, (
            f"Expected csr_illegal={expected_illegal} for csr_addr=0x340, csr_op=0x{op:X}, "
            f"csr_we_req=1, got {observed_illegal}"
        )
        assert observed_rdata == 0x00000000, (
            f"Expected mscratch (0x340) csr_rdata=0x00000000 without commit, "
            f"got 0x{observed_rdata:08X}"
        )

    # 2. Probe all implemented read-only CSRs with csr_we_req=0 vs csr_we_req=1 and zero csr_wdata
    ro_addrs = (0xC00, 0xC80, 0xC02, 0xC82, 0xF14)
    dut.csr_op.value = 0x2
    dut.csr_wdata.value = 0x00000000

    for addr in ro_addrs:
        dut.csr_addr.value = addr
        for we_req, expected_illegal in ((0, 0), (1, 1)):
            dut.csr_we_req.value = we_req
            await Timer(1, unit="ns")
            observed_illegal = int(dut.csr_illegal.value)
            observed_rdata = int(dut.csr_rdata.value)
            assert observed_illegal == expected_illegal, (
                f"Expected csr_illegal={expected_illegal} for RO csr_addr=0x{addr:03X} "
                f"with csr_op=0x2, csr_we_req={we_req}, csr_wdata=0x00000000, "
                f"got {observed_illegal}"
            )
            assert observed_rdata == 0x00000000, (
                f"Expected post-reset RO csr_addr=0x{addr:03X} csr_rdata=0x00000000, "
                f"got 0x{observed_rdata:08X}"
            )

    # 3. Probe representative unimplemented CSR addresses with valid csr_op=0x2 and csr_we_req=0
    unimplemented_addrs = (
        0x000,
        0x004,
        0x302,
        0x304,
        0x310,
        0x344,
        0xB01,
        0xC01,
        0xF11,
        0xFFF,
    )
    dut.csr_op.value = 0x2
    dut.csr_we_req.value = 0
    dut.csr_wdata.value = 0x00000000

    for addr in unimplemented_addrs:
        dut.csr_addr.value = addr
        await Timer(1, unit="ns")
        observed_illegal = int(dut.csr_illegal.value)
        observed_rdata = int(dut.csr_rdata.value)
        assert observed_illegal == 1, (
            f"Expected csr_illegal=1 for unimplemented csr_addr=0x{addr:03X}, "
            f"got {observed_illegal}"
        )
        assert observed_rdata == 0x00000000, (
            f"Expected csr_rdata=0x00000000 for unimplemented csr_addr=0x{addr:03X}, "
            f"got 0x{observed_rdata:08X}"
        )

    # Confirm architectural mstatus state remained untouched throughout combinational probing
    dut.csr_addr.value = 0x300
    dut.csr_op.value = 0x2
    dut.csr_we_req.value = 0
    await Timer(1, unit="ns")

    mstatus_rdata = int(dut.csr_rdata.value)
    mstatus_illegal = int(dut.csr_illegal.value)
    fs_off_final = int(dut.fs_off_out.value)
    assert mstatus_illegal == 0, f"Expected csr_illegal=0 reading mstatus (0x300), got {mstatus_illegal}"
    assert mstatus_rdata == 0x00003800, (
        f"Expected mstatus (0x300) unchanged at 0x00003800, got 0x{mstatus_rdata:08X}"
    )
    assert fs_off_final == 0, f"Expected fs_off_out unchanged at 0, got {fs_off_final}"
