import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_ebreak_selects_cause_3_mtval_from_pc(dut):
    """V2: EBREAK-only isolation vector.

    Drives ebreak=1 with every other cause input deasserted and uses a
    non-load/store opcode (0x33) so no misalignment predicate can fire.
    Pairwise-distinct sentinels on pc, instr_fetch and data_addr ensure a
    wrong mtval source (the constant-zero ECALL mtval, or the instr_fetch
    illegal mtval) cannot pass. Expected: trap=1, cause=0x00000003,
    mtval=pc=0x0000001C, with cause(31)='0'.
    """
    # Idle baseline except the single focal factor: ebreak asserted alone.
    dut.illegal.value = 0
    dut.ecall.value = 0
    dut.ebreak.value = 1
    dut.opcode.value = 0x33            # non-load/store: no misalign predicate
    dut.funct3.value = 0x0
    dut.pc.value = 0x0000001C          # sentinel: must become mtval for EBREAK
    dut.instr_fetch.value = 0xDEADBEEF  # sentinel: must NOT become mtval here
    dut.data_addr.value = 0x80000000   # sentinel: must NOT become mtval here

    # Purely combinational component: let the inputs settle.
    await Timer(1, unit="ns")

    trap = int(dut.trap.value)
    cause = int(dut.cause.value)
    mtval = int(dut.mtval.value)

    # Focal observation: EBREAK selects cause 0x03 and routes pc as mtval.
    assert trap == 1, (
        f"expected trap=1 for ebreak=1; observed trap={trap}"
    )
    assert cause == 0x00000003, (
        "expected cause=0x00000003 for EBREAK; "
        f"observed cause=0x{cause:08X}"
    )
    assert mtval == 0x0000001C, (
        "expected mtval=0x0000001C (pc) for EBREAK, distinct from the "
        "constant-zero ECALL mtval and the instr_fetch illegal mtval; "
        f"observed mtval=0x{mtval:08X}"
    )

    # Every emitted cause has bit 31 = '0'.
    assert ((cause >> 31) & 1) == 0, (
        f"expected cause(31)='0'; observed cause=0x{cause:08X}"
    )
