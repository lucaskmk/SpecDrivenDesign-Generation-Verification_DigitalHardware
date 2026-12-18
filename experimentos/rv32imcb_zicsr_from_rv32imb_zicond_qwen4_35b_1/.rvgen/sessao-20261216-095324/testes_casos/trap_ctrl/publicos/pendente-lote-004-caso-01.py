import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_load_halfword_misalign_selects_cause_4_and_routes_addr(dut):
    # trap_ctrl is purely combinational: initialize every public input and let
    # the outputs settle. There is no clock or reset port on this entity.
    dut.illegal.value = 0
    dut.ecall.value = 0
    dut.ebreak.value = 0

    # Canonical LOAD opcode with the signed halfword funct3 (LH).
    # Start from an aligned effective address so this is a no-cause baseline.
    dut.opcode.value = 0x03
    dut.funct3.value = 0x1
    dut.pc.value = 0x0000001C
    dut.instr_fetch.value = 0x00000000
    dut.data_addr.value = 0x80000000

    await Timer(1, unit="ns")

    # Prerequisite: idle/no-cause baseline witness.
    trap_idle = int(dut.trap.value)
    cause_idle = int(dut.cause.value)
    mtval_idle = int(dut.mtval.value)
    assert (trap_idle, cause_idle, mtval_idle) == (0, 0x00000000, 0x00000000), (
        "expected idle baseline trap=0, cause=0x00000000, mtval=0x00000000; "
        f"observed trap={trap_idle}, cause=0x{cause_idle:08X}, mtval=0x{mtval_idle:08X}"
    )

    # New factor: same load halfword-class access, but the effective address
    # has its least significant bit set.
    dut.data_addr.value = 0x80000001

    await Timer(1, unit="ns")

    trap = int(dut.trap.value)
    cause = int(dut.cause.value)
    mtval = int(dut.mtval.value)

    assert trap == 1, (
        "expected trap=1 for load halfword at odd effective address; "
        f"observed trap={trap}"
    )
    assert cause == 0x00000004, (
        "expected cause=0x00000004 (load address misaligned); "
        f"observed cause=0x{cause:08X}"
    )
    assert mtval == 0x80000001, (
        "expected mtval=0x80000001 (driven effective address); "
        f"observed mtval=0x{mtval:08X}"
    )
    assert (cause & 0x80000000) == 0, (
        "expected cause bit 31 to be 0; "
        f"observed cause=0x{cause:08X} with bit31={(cause >> 31) & 1}"
    )
