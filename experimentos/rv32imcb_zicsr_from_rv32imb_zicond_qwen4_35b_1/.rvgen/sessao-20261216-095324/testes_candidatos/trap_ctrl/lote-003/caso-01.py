import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_illegal_selects_cause_2_and_routes_instr_fetch(dut):
    """Illegal-only vector: the sole active cause is illegal.

    All other causes (ecall, ebreak, load/store misalignment) are
    deasserted.  Pairwise-distinct sentinels on pc, instr_fetch and
    data_addr ensure a wrong mtval source cannot pass.
    """
    # Drive the illegal cause asserted alone; ecall and ebreak deasserted.
    dut.illegal.value = 1
    dut.ecall.value = 0
    dut.ebreak.value = 0

    # Non-load/store, non-misalignment baseline (same as the idle witness).
    dut.opcode.value = 0x33
    dut.funct3.value = 0x0

    # Pairwise-distinct sentinels: pc, instr_fetch, data_addr.
    dut.pc.value = 0x0000001C
    dut.instr_fetch.value = 0xDEADBEEF  # sentinel value, not an instruction encoding
    dut.data_addr.value = 0x80000000

    # Purely combinational component: let the inputs settle.
    await Timer(1, unit="ns")

    trap = int(dut.trap.value)
    cause = int(dut.cause.value)
    mtval = int(dut.mtval.value)

    # trap must be asserted.
    assert trap == 1, (
        f"expected trap=1 for illegal=1; observed trap={trap}"
    )

    # cause must be the illegal-instruction code 0x00000002.
    assert cause == 0x00000002, (
        f"expected cause=0x00000002 for illegal=1; "
        f"observed cause=0x{cause:08X}"
    )

    # cause bit 31 must be '0'.
    assert (cause >> 31) & 1 == 0, (
        f"expected cause bit 31 = '0'; observed cause=0x{cause:08X}"
    )

    # mtval must be the raw fetch-word sentinel (instr_fetch),
    # distinct from the pc sentinel and from the constant-zero ECALL mtval.
    assert mtval == 0xDEADBEEF, (
        f"expected mtval=0xDEADBEEF (instr_fetch sentinel) for illegal=1; "
        f"observed mtval=0x{mtval:08X}"
    )
    assert mtval != 0x0000001C, (
        f"mtval must not equal the pc sentinel 0x0000001C; "
        f"observed mtval=0x{mtval:08X}"
    )
    assert mtval != 0x00000000, (
        f"mtval must not equal the constant-zero ECALL mtval; "
        f"observed mtval=0x{mtval:08X}"
    )
