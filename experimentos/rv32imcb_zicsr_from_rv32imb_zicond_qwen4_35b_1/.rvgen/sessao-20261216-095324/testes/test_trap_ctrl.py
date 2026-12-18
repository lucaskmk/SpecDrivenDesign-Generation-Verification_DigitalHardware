import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_ecall_selects_cause_11(dut):
    # ECALL-only vector: the sole active cause is ecall. All other inputs are
    # driven to known values, with pairwise-distinct sentinels on pc,
    # instr_fetch and data_addr so a wrong mtval source cannot pass.
    dut.illegal.value = 0
    dut.ecall.value = 1
    dut.ebreak.value = 0
    dut.opcode.value = 0x33
    dut.funct3.value = 0x0
    dut.pc.value = 0x0000001C
    dut.instr_fetch.value = 0xDEADBEEF
    dut.data_addr.value = 0x80000000

    # Purely combinational component: let the inputs settle.
    await Timer(1, unit="ns")

    trap = int(dut.trap.value)
    cause = int(dut.cause.value)
    mtval = int(dut.mtval.value)

    assert (trap, cause, mtval) == (1, 0x0000000B, 0x00000000), (
        "expected trap=1, cause=0x0000000B, mtval=0x00000000 for ecall=1; "
        f"observed trap={trap}, cause=0x{cause:08X}, mtval=0x{mtval:08X}"
    )
