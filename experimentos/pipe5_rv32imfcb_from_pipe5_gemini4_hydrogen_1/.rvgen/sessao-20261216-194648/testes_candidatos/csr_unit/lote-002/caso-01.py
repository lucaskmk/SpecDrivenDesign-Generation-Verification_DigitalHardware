import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer


async def _apply_csr_cycle(
    dut,
    *,
    csr_op: int,
    csr_wdata: int,
    csr_we_req: int,
    csr_commit: int,
    expected_illegal: int,
    expected_rdata: int,
    desc: str,
) -> None:
    dut.csr_op.value = csr_op
    dut.csr_wdata.value = csr_wdata
    dut.csr_we_req.value = csr_we_req
    dut.csr_commit.value = csr_commit

    await Timer(1, unit="ns")
    observed_illegal = int(dut.csr_illegal.value)
    assert observed_illegal == expected_illegal, (
        f"{desc}: expected csr_illegal={expected_illegal}, got {observed_illegal}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    observed_rdata = int(dut.csr_rdata.value)
    assert observed_rdata == expected_rdata, (
        f"{desc}: expected csr_rdata=0x{expected_rdata:08X}, "
        f"got 0x{observed_rdata:08X}"
    )


@cocotb.test()
async def test_csr_unit_write_ops_and_commit_gating(dut):
    mscratch_addr = 0x340
    baseline = 0xA5A55A5A
    operand = 0x0FF00F0F

    expected_replace = operand
    expected_or = baseline | operand
    expected_andnot = baseline & (~operand & 0xFFFFFFFF)

    dut.clk.value = 0
    dut.rst.value = 1
    dut.csr_addr.value = mscratch_addr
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
    reset_rdata = int(dut.csr_rdata.value)
    assert reset_rdata == 0x00000000, (
        f"Async reset mscratch (0x340): expected 0x00000000, got 0x{reset_rdata:08X}"
    )
    reset_illegal = int(dut.csr_illegal.value)
    assert reset_illegal == 0, (
        f"Async reset legality on 0x340: expected csr_illegal=0, got {reset_illegal}"
    )

    dut.rst.value = 0
    await Timer(1, unit="ns")

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    await _apply_csr_cycle(
        dut,
        csr_op=0x1,
        csr_wdata=baseline,
        csr_we_req=1,
        csr_commit=1,
        expected_illegal=0,
        expected_rdata=baseline,
        desc="Establish baseline via CSRRW (0x1)",
    )

    legal_cases = [
        (0x1, expected_replace, "Committed CSRRW (0x1) replace"),
        (0x2, expected_or, "Committed CSRRS (0x2) bitwise OR"),
        (0x3, expected_andnot, "Committed CSRRC (0x3) bitwise AND-NOT"),
        (0x5, expected_replace, "Committed CSRRWI (0x5) replace"),
        (0x6, expected_or, "Committed CSRRSI (0x6) bitwise OR"),
        (0x7, expected_andnot, "Committed CSRRCI (0x7) bitwise AND-NOT"),
    ]

    for op_code, expected_val, label in legal_cases:
        await _apply_csr_cycle(
            dut,
            csr_op=0x1,
            csr_wdata=baseline,
            csr_we_req=1,
            csr_commit=1,
            expected_illegal=0,
            expected_rdata=baseline,
            desc=f"Restore baseline before {label}",
        )
        await _apply_csr_cycle(
            dut,
            csr_op=op_code,
            csr_wdata=operand,
            csr_we_req=1,
            csr_commit=1,
            expected_illegal=0,
            expected_rdata=expected_val,
            desc=label,
        )

    await _apply_csr_cycle(
        dut,
        csr_op=0x1,
        csr_wdata=baseline,
        csr_we_req=1,
        csr_commit=1,
        expected_illegal=0,
        expected_rdata=baseline,
        desc="Restore baseline before blocked write checks",
    )

    for op_code in (0x1, 0x2, 0x3, 0x5, 0x6, 0x7):
        await _apply_csr_cycle(
            dut,
            csr_op=op_code,
            csr_wdata=operand,
            csr_we_req=1,
            csr_commit=0,
            expected_illegal=0,
            expected_rdata=baseline,
            desc=f"Blocked write with csr_commit=0 (csr_op=0x{op_code:X})",
        )

    for op_code in (0x1, 0x2, 0x3, 0x5, 0x6, 0x7):
        await _apply_csr_cycle(
            dut,
            csr_op=op_code,
            csr_wdata=operand,
            csr_we_req=0,
            csr_commit=1,
            expected_illegal=0,
            expected_rdata=baseline,
            desc=f"Blocked write with csr_we_req=0 (csr_op=0x{op_code:X})",
        )

    for illegal_op in (0x0, 0x4):
        await _apply_csr_cycle(
            dut,
            csr_op=illegal_op,
            csr_wdata=operand,
            csr_we_req=1,
            csr_commit=1,
            expected_illegal=1,
            expected_rdata=baseline,
            desc=f"Blocked write with illegal csr_op=0x{illegal_op:X}",
        )
