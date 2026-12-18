import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer, RisingEdge


@cocotb.test()
async def test_sequential_pc_advance(dut):
    """Sequential selector (jump='0', branch_taken='0') loads pc+4 and holds."""
    # Start a single clock for the DUT.
    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    # Drive every input port to a known value, including the preamble selector.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.imm_b.value = 0xDEADBEEF
    dut.imm_j.value = 0x00001000
    dut.imm_i.value = 0x55555555
    dut.rs1.value = 0x0F0F0F0F
    dut.branch_taken.value = 0
    dut.jump.value = 1

    # Precondition check 0: asynchronous reset forces pc=0x00000000 immediately.
    await Timer(1, unit="ns")
    assert int(dut.pc.value) == 0x00000000, (
        f"expected pc=0x00000000 during reset, got {int(dut.pc.value):#010x}"
    )

    # Deassert reset.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Preamble edge: establish the non-zero even base address 0x00001000
    # through the JAL selector.  This is support only, not new coverage.
    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Precondition check 1: pc equals the established base address.
    assert int(dut.pc.value) == 0x00001000, (
        f"expected pc=0x00001000 after preamble, got {int(dut.pc.value):#010x}"
    )

    # Focal stimulus: present the sequential selector pair while every operand
    # input is driven to a value distinguishable from the base, from the base
    # advanced by one instruction word, and from each alternative target formula.
    dut.jump.value = 0
    dut.branch_taken.value = 0
    dut.imm_b.value = 0xDEADBEEF
    dut.imm_j.value = 0x12345678
    dut.imm_i.value = 0x55555555
    dut.rs1.value = 0x0F0F0F0F

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # Focal observation: pc equals the base address advanced by one instruction word.
    assert int(dut.pc.value) == 0x00001004, (
        f"expected pc=0x00001004 after sequential selection, got {int(dut.pc.value):#010x}"
    )

    # Confirm the registered value holds and that no operand input is consumed:
    # change all operands to different values and wait without a rising edge.
    dut.imm_b.value = 0x11111111
    dut.imm_j.value = 0x22222222
    dut.imm_i.value = 0x33333333
    dut.rs1.value = 0x44444444

    await Timer(5, unit="ns")

    assert int(dut.pc.value) == 0x00001004, (
        f"expected pc=0x00001004 stable after operand change, got {int(dut.pc.value):#010x}"
    )
