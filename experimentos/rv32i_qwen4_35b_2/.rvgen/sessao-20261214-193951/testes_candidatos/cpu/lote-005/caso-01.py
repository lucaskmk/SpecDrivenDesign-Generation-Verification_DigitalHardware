import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_halt_loop_pc_invariance_at_nonzero_address(dut):
    """TC-20 focal behavior: a zero-offset unconditional jump whose target is
    its own address selects pc_next = pc, so instr_addr stays bit-identical at
    a NON-ZERO fetch address across successive committed instruction cycles.
    This is the mandated program-stop condition, distinct from the default
    pc+4 path and from the reset hold at the reset vector."""

    # Legal RV32I program held in the external ROM model: a small run of
    # register-immediate arithmetic instructions (support only, used solely to
    # position pc at a non-zero address) followed by a halt label containing
    # an unconditional jump with zero offset to itself.
    program = assemble_rv32i(
        "addi x1, x0, 1\n"
        "addi x2, x1, 2\n"
        "addi x3, x2, 3\n"
        "halt: jal x0, halt\n"
    )
    halt_addr = 0x0000000C  # address of the halt instruction; non-zero

    def fetch(addr):
        # External ROM model: responds only through the declared ports.
        assert addr in program, (
            f"fetch at 0x{addr:08X} is outside the program image"
        )
        return program[addr]

    # Initialization: drive every input port to a known value and assert the
    # asynchronous, level-sensitive reset.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000
    await Timer(1, unit="ns")

    # Release reset asynchronously; pc holds 0x00000000 until the first edge.
    dut.rst.value = 0
    await Timer(1, unit="ns")
    observed = int(dut.instr_addr.value)
    assert observed == 0x00000000, (
        "expected instr_addr = 0x00000000 after reset release, "
        f"observed 0x{observed:08X}"
    )

    # Present the instruction at the reset vector before the first edge.
    dut.instr_data.value = fetch(0x00000000)
    await Timer(1, unit="ns")

    # A single clock for the DUT.
    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    # Support path only (not separate coverage): commit three cycles so pc
    # chains 0x00000000 -> 0x00000004 -> 0x00000008 -> 0x0000000C and lands
    # on the halt instruction at a non-zero fetch address.
    for _ in range(3):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        dut.instr_data.value = fetch(int(dut.instr_addr.value))
        await Timer(1, unit="ns")

    # Setup witness: the halt is entered at a non-zero address, which
    # distinguishes a genuine jump-to-self hold from a residual reset hold.
    observed = int(dut.instr_addr.value)
    assert observed == halt_addr, (
        f"expected instr_addr = 0x{halt_addr:08X} at the halt instruction, "
        f"observed 0x{observed:08X}"
    )
    assert observed != 0x00000000, (
        "halt address must not be the reset vector 0x00000000"
    )

    # Focal assertion: on the zero-offset JAL path pc_next = pc, so
    # instr_addr is invariant across five successive committed cycles.
    for edge in range(5):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        observed = int(dut.instr_addr.value)
        assert observed == halt_addr, (
            f"committed cycle {edge + 1} at halt: expected instr_addr = "
            f"0x{halt_addr:08X}, observed 0x{observed:08X}"
        )
        # Keep the ROM model responding to the held fetch address.
        dut.instr_data.value = fetch(observed)
        await Timer(1, unit="ns")
