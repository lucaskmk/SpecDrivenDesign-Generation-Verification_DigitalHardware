import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_stale_comparator_sltiu(dut):
    """Causal experiment: stale-comparator hypothesis for SLTIU.

    Hypothesis: SLTIU's result may depend on the previous instruction's
    unsigned-less comparison; the ALU may use a stale comparator output
    when the current operands are equal.

    Program:
      addi x1, x0, 1
      sltiu x4, x0, 0      # false unsigned comparison (0 < 0)
      sltiu x5, x1, 1      # equal operands (1 < 1); result must be 0
      sw x5, 0(x0)         # control store at byte address 0
      sltiu x4, x0, 1      # true unsigned comparison (0 < 1)
      sltiu x6, x1, 1      # equal operands (1 < 1); result must be 0
      sw x6, 4(x0)         # test store at byte address 4
      halt: jal x0, halt

    The two target SLTIU instructions have identical equal operands;
    only the immediately preceding unsigned comparison differs.
    """
    program = assemble_rv32i("""
        addi x1, x0, 1
        sltiu x4, x0, 0
        sltiu x5, x1, 1
        sw x5, 0(x0)
        sltiu x4, x0, 1
        sltiu x6, x1, 1
        sw x6, 4(x0)
        halt: jal x0, halt
    """)

    # Drive every input port to a known value.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000

    # Start a single clock for the DUT.
    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    # Apply asynchronous reset (active high).
    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # Run the program cycle by cycle through the public ports.
    stores = []
    diag = {}

    # Eight instructions plus margin for the halt loop.
    for _ in range(16):
        pc = int(dut.instr_addr.value) & 0xFFFFFFFF
        instr = program.get(pc, 0x00000013) & 0xFFFFFFFF
        dut.instr_data.value = instr

        # Allow combinational logic to settle before sampling outputs.
        await Timer(1, unit="ns")

        # Observe store transactions via public ports only.
        if int(dut.data_write.value) == 1:
            addr = int(dut.data_addr.value) & 0xFFFFFFFF
            width = int(dut.data_width.value) & 0x3
            wdata = int(dut.data_write_data.value) & 0xFFFFFFFF
            stores.append((addr, width, wdata))

        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        # Read confirmed internal paths at the two target SLTIU instructions.
        # PC 0x08: sltiu x5, x1, 1 (preceded by a false comparison)
        # PC 0x14: sltiu x6, x1, 1 (preceded by a true comparison)
        if pc == 0x08:
            diag['first_alu_a'] = int(dut.alu_a.value) & 0xFFFFFFFF
            diag['first_alu_b'] = int(dut.alu_b.value) & 0xFFFFFFFF
            diag['first_alu_result'] = int(dut.alu_result.value) & 0xFFFFFFFF
            diag['first_alu_less_u'] = int(dut.alu_less_u.value) & 0x1
        elif pc == 0x14:
            diag['second_alu_a'] = int(dut.alu_a.value) & 0xFFFFFFFF
            diag['second_alu_b'] = int(dut.alu_b.value) & 0xFFFFFFFF
            diag['second_alu_result'] = int(dut.alu_result.value) & 0xFFFFFFFF
            diag['second_alu_less_u'] = int(dut.alu_less_u.value) & 0x1

    # Focal assertions on public memory effects, in order.
    assert len(stores) >= 1, (
        f"expected at least one store, observed {len(stores)}"
    )

    first_addr, first_width, first_wdata = stores[0]
    assert first_addr == 0x00000000, (
        f"expected first store at byte address 0x00000000, "
        f"observed 0x{first_addr:08x}"
    )
    assert first_wdata == 0x00000000, (
        f"control store (after false comparison) must write 0x00000000, "
        f"observed 0x{first_wdata:08x}"
    )

    assert len(stores) >= 2, (
        f"expected at least two stores, observed {len(stores)}"
    )

    second_addr, second_width, second_wdata = stores[1]
    assert second_addr == 0x00000004, (
        f"expected second store at byte address 0x00000004, "
        f"observed 0x{second_addr:08x}"
    )

    # Focal assertion: the second store must also write 0.
    # If it does not, the stale-comparator hypothesis is confirmed.
    assert second_wdata == 0x00000000, (
        f"STALE-COMPARATOR HYPOTHESIS CONFIRMED: "
        f"the control store wrote 0x00000000, but the test store wrote "
        f"0x{second_wdata:08x} instead of 0x00000000. "
        f"The equal-operand SLTIU result changed after an immediately "
        f"preceding true unsigned comparison. "
        f"Internal diagnostics: "
        f"first SLTIU (PC 0x08) alu_a=0x{diag.get('first_alu_a', 0):08x}, "
        f"alu_b=0x{diag.get('first_alu_b', 0):08x}, "
        f"alu_result=0x{diag.get('first_alu_result', 0):08x}, "
        f"alu_less_u={diag.get('first_alu_less_u', 0)}; "
        f"second SLTIU (PC 0x14) alu_a=0x{diag.get('second_alu_a', 0):08x}, "
        f"alu_b=0x{diag.get('second_alu_b', 0):08x}, "
        f"alu_result=0x{diag.get('second_alu_result', 0):08x}, "
        f"alu_less_u={diag.get('second_alu_less_u', 0)}."
    )
