import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_slti_stale_less_than_flag(dut):
    """Causal diagnostic: does SLTI consume a stale signed-less-than flag?

    Hypothesis under test: an equality `slti` reuses the previous instruction's
    less-than flag instead of comparing its own current operands.

    Program (label-based RV32I, served from a Python instruction map):
        start:
            addi x1, x0, 1
            slti x2, x1, 1       # equality; prior ALU less-than was true
            sw   x2, 0(x0)
            addi x3, x0, 0       # prior ALU less-than now false
            slti x4, x1, 1       # identical SLTI operands and expected result
            sw   x4, 4(x0)
        halt:
            jal  x0, halt

    Public input ports driven: clk, rst, instr_data, data_read_data.
    Confirmed internal paths read: pc, alu_a, alu_b, alu_result, alu_less_s,
    alu_equal.
    """
    program = assemble_rv32i(
        "start:\n"
        "    addi x1, x0, 1\n"
        "    slti x2, x1, 1\n"
        "    sw   x2, 0(x0)\n"
        "    addi x3, x0, 0\n"
        "    slti x4, x1, 1\n"
        "    sw   x4, 4(x0)\n"
        "halt:\n"
        "    jal  x0, halt\n"
    )

    # Drive every public input port to a known value.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000

    # rst is asynchronous and active high: propagate without a clock edge.
    await Timer(1, unit="ns")

    # Release reset; PC holds 0x00000000 until the first rising edge.
    dut.rst.value = 0
    await Timer(1, unit="ns")

    stores = []      # (addr, value) for each store cycle observed
    alu_trace = []   # (pc, alu_a, alu_b, alu_result, alu_less_s, alu_equal)
    max_cycles = 24
    reached_halt = False

    for _ in range(max_cycles):
        # Asynchronous instruction fetch: answer the current PC from the map.
        pc = int(dut.instr_addr.value)
        dut.instr_data.value = program.get(pc, 0x00000000)
        dut.data_read_data.value = 0x00000000  # data reads return zero
        await Timer(1, unit="ns")  # settle combinational outputs

        # Read confirmed internal paths (combinational, valid this cycle).
        alu_trace.append((
            pc,
            int(dut.alu_a.value),
            int(dut.alu_b.value),
            int(dut.alu_result.value),
            int(dut.alu_less_s.value),
            int(dut.alu_equal.value),
        ))

        # Sample the store transaction committed at the upcoming rising edge.
        if int(dut.data_write.value) == 1:
            stores.append((int(dut.data_addr.value),
                           int(dut.data_write_data.value)))

        # Rising edge commits the current instruction.
        dut.clk.value = 1
        await Timer(1, unit="ns")
        dut.clk.value = 0
        await Timer(1, unit="ns")

        # Halt is `jal x0, halt`: PC stops advancing. Stop once both stores
        # have been observed and the PC is stable.
        if int(dut.instr_addr.value) == pc and len(stores) >= 2:
            reached_halt = True
            break

    # Diagnostic dump of the ALU state per cycle.
    cocotb.log.info("ALU trace (pc, alu_a, alu_b, result, less_s, equal):")
    for (pc_v, a, b, r, ls, eq) in alu_trace:
        cocotb.log.info(
            f"  pc=0x{pc_v:08x} a=0x{a:08x} b=0x{b:08x} "
            f"result=0x{r:08x} less_s={ls} equal={eq}"
        )

    assert reached_halt, (
        f"expected the program to reach the halt loop, observed only "
        f"{len(stores)} store(s) within {max_cycles} cycles"
    )

    assert len(stores) == 2, (
        f"expected exactly 2 stores, observed {len(stores)}: "
        f"{[(f'0x{a:08x}', f'0x{v:08x}') for a, v in stores]}"
    )

    # Stores must appear to 0x00000000 then 0x00000004, in that order.
    assert stores[0][0] == 0x00000000, (
        f"expected first store address 0x00000000, "
        f"observed 0x{stores[0][0]:08x}"
    )
    assert stores[1][0] == 0x00000004, (
        f"expected second store address 0x00000004, "
        f"observed 0x{stores[1][0]:08x}"
    )

    # Focal discriminating assertion: both SLTI instructions have identical
    # source value (x1 == 1) and identical immediate (1), so both must store
    # the same value. If the first SLTI reused a stale true less-than flag,
    # the pair would be (0x00000001, 0x00000000) and this equality fails.
    v0 = stores[0][1]
    v1 = stores[1][1]
    assert v0 == v1, (
        f"SLTI store values differ: first=0x{v0:08x}, second=0x{v1:08x}; "
        f"expected equal values. A mismatch (e.g. 0x00000001 then "
        f"0x00000000) shows the first SLTI consumed a stale signed-less-than "
        f"flag from the preceding ALU operation."
    )

    # Architectural expectation: 1 < 1 is false, so both stores must be zero.
    assert v0 == 0x00000000 and v1 == 0x00000000, (
        f"expected both SLTI stores to be 0x00000000, observed "
        f"0x{v0:08x} and 0x{v1:08x}"
    )
