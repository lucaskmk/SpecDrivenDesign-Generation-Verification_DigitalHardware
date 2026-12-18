import cocotb
from cocotb.triggers import RisingEdge, Timer
from cocotb.clock import Clock
from rvgen.riscv_asm import assemble_rv32i


def _hex(sig, digits=2):
    """Return a hexadecimal string for a DUT signal, or '0xXX' if unresolved."""
    try:
        return f"0x{int(sig.value):0{digits}X}"
    except (ValueError, AttributeError):
        return "0xXX"


@cocotb.test()
async def test_srai_sign_preservation_causal(dut):
    # Causal experiment for the f7_zero bit-range hypothesis.
    # Program:
    #   lui  x1, 0x80000    -> x1 = 0x80000000 (sets bit 31)
    #   srai x1, x1, 1      -> arithmetic right shift: 0xC0000000
    #   sw   x1, 0(x0)      -> store word to address 0x00000000
    #   halt: jal x0, halt  -> stop loop
    program = assemble_rv32i("""
lui x1, 0x80000
srai x1, x1, 1
sw x1, 0(x0)
halt: jal x0, halt
""")

    # Start the single clock for the DUT first (cocotb 2: start_soon).
    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start)

    # Drive every input port to a known value before releasing the reset.
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    captured = None
    diag_opcode = "0xXX"
    diag_funct3 = "0xXX"
    diag_shamt = "0xXX"
    diag_ctrl_alu_sel = "0xXX"

    for _ in range(16):
        # Fetch the instruction at the DUT's current PC.
        try:
            pc = int(dut.instr_addr.value)
        except ValueError:
            pc = 0x00000000
        dut.instr_data.value = program.get(pc, 0x00000000) & 0xFFFFFFFF
        await Timer(1, unit="ns")

        # Diagnostic reads of confirmed internal paths on the SRAI cycle.
        if pc == 0x00000004:
            diag_opcode = _hex(dut.opcode)
            diag_funct3 = _hex(dut.funct3)
            diag_shamt = _hex(dut.shamt)
            diag_ctrl_alu_sel = _hex(dut.ctrl_alu_sel)

        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        # Capture the word store produced by the SW instruction.
        if int(dut.data_write.value) == 1:
            width = int(dut.data_width.value)
            if width == 0x2:  # '10' = word
                captured = int(dut.data_write_data.value)
                break

    assert captured is not None, (
        "expected a word store during program execution, observed no data_write"
    )
    assert captured == 0xC0000000, (
        f"expected SRAI to preserve the sign bit (0xC0000000), "
        f"observed 0x{captured:08X}. "
        f"Internal at SRAI: opcode={diag_opcode}, funct3={diag_funct3}, "
        f"shamt={diag_shamt}, ctrl_alu_sel={diag_ctrl_alu_sel}"
    )
