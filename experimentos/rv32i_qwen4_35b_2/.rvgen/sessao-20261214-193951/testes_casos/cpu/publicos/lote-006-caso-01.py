import cocotb
from cocotb.triggers import Timer, RisingEdge
from cocotb.clock import Clock
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_jal_nonzero_displacement_successor(dut):
    # Local guard: a public output must never carry an undefined logic level.
    def assert_fully_defined(sig, name):
        text = str(sig.value)
        for ch in text:
            assert ch == '0' or ch == '1', (
                f"{name}: undefined logic level '{ch}' observed"
            )

    # Minimal legal RV32I program image. Every entry is a legal instruction;
    # no ALU, load, store, U-type, or conditional-branch instruction is used.
    #   0x00000000: jal x0, target          reset-vector entry; non-zero
    #                                          forward displacement; rd = x0
    #   0x00000004: jal x0, target          inert filler, never fetched; it
    #                                          pushes the target past pc+4
    #   0x00000008: target: jal x0, target  target entry; zero-displacement halt
    program = assemble_rv32i(
        "jal x0, target\n"
        "jal x0, target\n"
        "target: jal x0, target\n"
    )

    # 1-D instruction-memory model indexed by instr_addr // 4. The range guard
    # and the array index are kept in the same conditional expression.
    max_pc = max(program.keys())
    rom = [0x00000000] * (max_pc // 4 + 1)
    for pc, instr in program.items():
        rom[pc // 4] = instr

    # Golden expectation from the legal source: the 'target' label resolves to
    # 0x00000008. This is distinct from the reset vector (0x00000000) and from
    # the one-stride successor of the jump's own address (0x00000004).
    expected_target = 0x00000008

    # ---- Support: reset assertion with the clock quiescent (edge-free) ----
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000

    await Timer(1, unit="ns")

    # Re-asserted support fact (not new coverage): reset holds the fetch
    # address at the reset vector with no rising edge applied.
    observed = int(dut.instr_addr.value)
    assert observed == 0x00000000, (
        f"reset hold: expected instr_addr = 0x00000000, "
        f"observed 0x{observed:08X}"
    )

    # Re-asserted guard: the public data bus is idle under reset.
    assert int(dut.data_write.value) == 0, (
        f"reset guard: expected data_write = 0, "
        f"observed {int(dut.data_write.value)}"
    )
    assert int(dut.data_width.value) == 0x0, (
        f"reset guard: expected data_width = 0x0, "
        f"observed 0x{int(dut.data_width.value):X}"
    )

    # ---- Support: asynchronous reset release, no clock boundary ----
    dut.rst.value = 0
    await Timer(1, unit="ns")

    # ---- Support: fetch-model response at the reset vector ----
    # The fetch address is still 0x00000000; serve the word stored there.
    idx = 0 // 4
    dut.instr_data.value = rom[idx] if (0 <= idx < len(rom)) else 0x00000000

    await Timer(1, unit="ns")

    # Re-asserted support fact: the pre-retire fetch address equals the reset
    # vector.
    observed = int(dut.instr_addr.value)
    assert observed == 0x00000000, (
        f"pre-retire: expected instr_addr = 0x00000000, "
        f"observed 0x{observed:08X}"
    )

    # Re-asserted guards during the jump cycle: data bus idle, byte/idle width
    # encoding (never the reserved encoding), and no undefined output level.
    assert int(dut.data_write.value) == 0, (
        f"jump-cycle guard: expected data_write = 0, "
        f"observed {int(dut.data_write.value)}"
    )
    assert int(dut.data_width.value) == 0x0, (
        f"jump-cycle guard: expected data_width = 0x0, "
        f"observed 0x{int(dut.data_width.value):X}"
    )
    assert_fully_defined(dut.instr_addr, "instr_addr (jump cycle)")
    assert_fully_defined(dut.data_addr, "data_addr (jump cycle)")
    assert_fully_defined(dut.data_write_data, "data_write_data (jump cycle)")

    # ---- Focal: the single committed instruction cycle ----
    # Start the one and only clock, then wait for the first rising edge, which
    # retires the displaced JAL at the reset vector.
    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")

    # NEW EVIDENCE: after the displaced JAL retires, the public fetch address
    # equals the jump target implied by the non-zero displacement.
    observed = int(dut.instr_addr.value)
    assert observed == expected_target, (
        f"JAL successor: expected instr_addr = 0x{expected_target:08X}, "
        f"observed 0x{observed:08X}"
    )

    # The observed target is observably different from both the reset vector
    # and the default one-stride successor of the jump's own address.
    assert observed != 0x00000000, (
        f"JAL successor: target must differ from the reset vector 0x00000000, "
        f"observed 0x{observed:08X}"
    )
    assert observed != 0x00000004, (
        f"JAL successor: target must differ from the one-stride successor "
        f"0x00000004, observed 0x{observed:08X}"
    )
