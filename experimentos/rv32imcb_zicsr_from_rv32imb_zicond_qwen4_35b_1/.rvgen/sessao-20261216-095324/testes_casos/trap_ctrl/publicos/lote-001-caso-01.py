import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_idle_no_cause_active(dut):
    """Idle vector: all causes deasserted, no misalignment triggered.

    Verifies that when illegal, ecall, and ebreak are all deasserted and the
    opcode/funct3/data_addr combination does not trigger a misalignment cause,
    the aggregator reports trap deasserted, cause equal to the default zero
    code (0x00000000), and mtval equal to the default zero value
    (0x00000000), irrespective of sentinel values on pc, instr_fetch, and
    data_addr.
    """
    # Drive all three cause inputs deasserted.
    dut.illegal.value = 0
    dut.ecall.value = 0
    dut.ebreak.value = 0

    # Drive opcode to a value outside load (0x03) and store (0x23) opcodes.
    # 0x33 is the OP (R-type) opcode.
    dut.opcode.value = 0x33

    # Drive funct3 and data_addr to values that do not trigger misalignment.
    # Since opcode is not load/store, misalignment predicates cannot fire.
    dut.funct3.value = 0x0
    dut.data_addr.value = 0x80000000

    # Drive pairwise-distinct sentinel values on pc and instr_fetch.
    # data_addr (0x80000000) is already distinct from both.
    dut.pc.value = 0x0000001C
    dut.instr_fetch.value = 0xDEADBEEF

    # Purely combinational component: let inputs settle.
    await Timer(1, unit="ns")

    # Observe public outputs.
    trap = int(dut.trap.value)
    cause = int(dut.cause.value)
    mtval = int(dut.mtval.value)

    # Verify trap is deasserted.
    assert trap == 0, (
        f"expected trap=0 for idle vector; observed trap={trap}"
    )

    # Verify cause equals the default zero code.
    assert cause == 0x00000000, (
        f"expected cause=0x00000000 for idle vector; "
        f"observed cause=0x{cause:08X}"
    )

    # Verify mtval equals the default zero value.
    assert mtval == 0x00000000, (
        f"expected mtval=0x00000000 for idle vector; "
        f"observed mtval=0x{mtval:08X}"
    )
