import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


async def _apply_csr_cycle(
    dut,
    csr_op,
    is_csr,
    rs1_addr,
    rs1_data,
    expected_pre_rdata,
    expected_illegal,
    expected_post_rdata,
    label,
):
    """Drive one Zicsr cycle on mscratch (0x340) and verify pre/post csr_rdata."""
    dut.csr_addr.value = 0x340
    dut.csr_op.value = csr_op
    dut.is_csr.value = is_csr
    dut.rs1_addr.value = rs1_addr
    dut.rs1_data.value = rs1_data

    await Timer(1, unit="ns")
    pre_rdata = int(dut.csr_rdata.value)
    illegal = int(dut.csr_illegal.value)
    assert pre_rdata == expected_pre_rdata, (
        f"{label}: pre-update csr_rdata mismatch: "
        f"expected 0x{expected_pre_rdata:08X}, got 0x{pre_rdata:08X}"
    )
    assert illegal == expected_illegal, (
        f"{label}: csr_illegal mismatch: expected {expected_illegal}, got {illegal}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    post_rdata = int(dut.csr_rdata.value)
    assert post_rdata == expected_post_rdata, (
        f"{label}: post-update csr_rdata mismatch: "
        f"expected 0x{expected_post_rdata:08X}, got 0x{post_rdata:08X}"
    )


@cocotb.test()
async def test_csr_unit_sync_zicsr_rmw_mscratch(dut):
    """Verify synchronous Zicsr register/immediate RMW, suppression, and gating on mscratch (0x340)."""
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

    reset_rdata = int(dut.csr_rdata.value)
    assert reset_rdata == 0x00000000, (
        f"mscratch reset mismatch: expected 0x00000000, got 0x{reset_rdata:08X}"
    )

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    # Register-based write (CSRRW: 0x1), set (CSRRS: 0x2), and clear (CSRRC: 0x3)
    await _apply_csr_cycle(
        dut,
        csr_op=0x1,
        is_csr=1,
        rs1_addr=0x01,
        rs1_data=0x55AA00FF,
        expected_pre_rdata=0x00000000,
        expected_illegal=0,
        expected_post_rdata=0x55AA00FF,
        label="CSRRW_reg",
    )
    await _apply_csr_cycle(
        dut,
        csr_op=0x2,
        is_csr=1,
        rs1_addr=0x02,
        rs1_data=0x0F0FF000,
        expected_pre_rdata=0x55AA00FF,
        expected_illegal=0,
        expected_post_rdata=0x5FAFF0FF,
        label="CSRRS_reg",
    )
    await _apply_csr_cycle(
        dut,
        csr_op=0x3,
        is_csr=1,
        rs1_addr=0x03,
        rs1_data=0x0F00F0F0,
        expected_pre_rdata=0x5FAFF0FF,
        expected_illegal=0,
        expected_post_rdata=0x50AF000F,
        label="CSRRC_reg",
    )

    # Immediate write (CSRRWI: 0x5), set (CSRRSI: 0x6), clear (CSRRCI: 0x7)
    # with nonzero rs1_addr isolated from distinct rs1_data
    await _apply_csr_cycle(
        dut,
        csr_op=0x5,
        is_csr=1,
        rs1_addr=0x15,
        rs1_data=0xFFFFFFFF,
        expected_pre_rdata=0x50AF000F,
        expected_illegal=0,
        expected_post_rdata=0x00000015,
        label="CSRRWI_imm",
    )
    await _apply_csr_cycle(
        dut,
        csr_op=0x6,
        is_csr=1,
        rs1_addr=0x0A,
        rs1_data=0xF0000000,
        expected_pre_rdata=0x00000015,
        expected_illegal=0,
        expected_post_rdata=0x0000001F,
        label="CSRRSI_imm",
    )
    await _apply_csr_cycle(
        dut,
        csr_op=0x7,
        is_csr=1,
        rs1_addr=0x09,
        rs1_data=0x00000006,
        expected_pre_rdata=0x0000001F,
        expected_illegal=0,
        expected_post_rdata=0x00000016,
        label="CSRRCI_imm",
    )

    # Unconditional register write (CSRRW) still commits with rs1_addr = 0x00
    await _apply_csr_cycle(
        dut,
        csr_op=0x1,
        is_csr=1,
        rs1_addr=0x00,
        rs1_data=0xA5A5A5A5,
        expected_pre_rdata=0x00000016,
        expected_illegal=0,
        expected_post_rdata=0xA5A5A5A5,
        label="CSRRW_zero_idx",
    )

    # Zero-index write suppression on set/clear operations
    await _apply_csr_cycle(
        dut,
        csr_op=0x2,
        is_csr=1,
        rs1_addr=0x00,
        rs1_data=0xFFFFFFFF,
        expected_pre_rdata=0xA5A5A5A5,
        expected_illegal=0,
        expected_post_rdata=0xA5A5A5A5,
        label="CSRRS_zero_idx_suppress",
    )
    await _apply_csr_cycle(
        dut,
        csr_op=0x3,
        is_csr=1,
        rs1_addr=0x00,
        rs1_data=0xFFFFFFFF,
        expected_pre_rdata=0xA5A5A5A5,
        expected_illegal=0,
        expected_post_rdata=0xA5A5A5A5,
        label="CSRRC_zero_idx_suppress",
    )
    await _apply_csr_cycle(
        dut,
        csr_op=0x6,
        is_csr=1,
        rs1_addr=0x00,
        rs1_data=0xFFFFFFFF,
        expected_pre_rdata=0xA5A5A5A5,
        expected_illegal=0,
        expected_post_rdata=0xA5A5A5A5,
        label="CSRRSI_zero_idx_suppress",
    )
    await _apply_csr_cycle(
        dut,
        csr_op=0x7,
        is_csr=1,
        rs1_addr=0x00,
        rs1_data=0xFFFFFFFF,
        expected_pre_rdata=0xA5A5A5A5,
        expected_illegal=0,
        expected_post_rdata=0xA5A5A5A5,
        label="CSRRCI_zero_idx_suppress",
    )

    # Gated is_csr = 0 and illegal csr_op cycles leave stored state unchanged
    await _apply_csr_cycle(
        dut,
        csr_op=0x1,
        is_csr=0,
        rs1_addr=0x01,
        rs1_data=0x12345678,
        expected_pre_rdata=0xA5A5A5A5,
        expected_illegal=0,
        expected_post_rdata=0xA5A5A5A5,
        label="gated_is_csr_0",
    )
    await _apply_csr_cycle(
        dut,
        csr_op=0x0,
        is_csr=1,
        rs1_addr=0x01,
        rs1_data=0x12345678,
        expected_pre_rdata=0xA5A5A5A5,
        expected_illegal=1,
        expected_post_rdata=0xA5A5A5A5,
        label="illegal_op_0",
    )
    await _apply_csr_cycle(
        dut,
        csr_op=0x4,
        is_csr=1,
        rs1_addr=0x01,
        rs1_data=0x12345678,
        expected_pre_rdata=0xA5A5A5A5,
        expected_illegal=1,
        expected_post_rdata=0xA5A5A5A5,
        label="illegal_op_4",
    )

    # Unconditional immediate write (CSRRWI) still commits with rs1_addr = 0x00
    await _apply_csr_cycle(
        dut,
        csr_op=0x5,
        is_csr=1,
        rs1_addr=0x00,
        rs1_data=0xFFFFFFFF,
        expected_pre_rdata=0xA5A5A5A5,
        expected_illegal=0,
        expected_post_rdata=0x00000000,
        label="CSRRWI_zero_idx",
    )
