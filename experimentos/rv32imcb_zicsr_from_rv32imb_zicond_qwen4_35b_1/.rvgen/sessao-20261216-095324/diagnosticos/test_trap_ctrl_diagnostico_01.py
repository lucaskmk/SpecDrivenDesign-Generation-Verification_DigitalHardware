import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_trap_ctrl_diagnostico_01(dut):
    """Diagnostic: V6 — load halfword misaligned (LH at odd address).

    Drives opcode=0x03, funct3=001, data_addr=0x80000001 and expects
    trap='1', cause=0x04, mtval=0x80000001.  A multi-driver resolution
    bug on load_mis would produce trap='0' / cause=0x00000000 instead.
    """
    # Drive every input to a known value (V6 vector from the normative table).
    dut.illegal.value     = 0
    dut.ecall.value       = 0
    dut.ebreak.value      = 0
    dut.opcode.value      = 0x03          # LOAD
    dut.funct3.value      = 0x1           # LH (halfword)
    dut.pc.value          = 0x0000001C    # sentinel, unused for this cause
    dut.instr_fetch.value = 0xDEADBEEF    # sentinel, unused for this cause
    dut.data_addr.value   = 0x80000001    # odd address → misaligned

    # Allow combinational logic to settle (no clock edge needed).
    await Timer(1, unit="ns")

    assert (
        int(dut.trap.value)  == 1
        and int(dut.cause.value) == 0x04
        and int(dut.mtval.value) == 0x80000001
    ), (
        f"V6 fail: expected trap=1 cause=0x00000004 mtval=0x80000001, "
        f"got trap={int(dut.trap.value)} "
        f"cause=0x{int(dut.cause.value):08X} "
        f"mtval=0x{int(dut.mtval.value):08X}"
    )
