import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer, RisingEdge
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_auipc_result_via_store(dut):
    """Reproduce the AUIPC architectural result rejected by rv32ui-p-auipc."""
    # Smallest legal RV32I program.  The leading ADDI is only a support
    # instruction: it moves the AUIPC to pc=4 so that the architectural
    # result (pc + U) differs from a plain LUI (U verbatim) and from any
    # result that ignores the program counter.
    #   AUIPC x3, 0x1  -> x3 = 0x00000004 + 0x00001000 = 0x00001004
    #   SW x3, 0(x0)   -> commits x3 on the public data bus.
    program = assemble_rv32i(
        "addi x0, x0, 0\n"
        "auipc x3, 0x1\n"
        "sw x3, 0(x0)\n"
        "jal x0, halt\n"
        "halt: jal x0, halt\n"
    )

    # Instruction memory: a 1-D list of 32-bit words indexed by pc//4.
    max_pc = max(program.keys())
    rom = [0x00000000] * (max_pc // 4 + 1)
    for pc, word in program.items():
        rom[pc // 4] = word

    # The AUIPC is the second instruction (index 1), hence its pc is 4.
    auipc_pc = 0x00000004
    expected_data = (auipc_pc + 0x00001000) & 0xFFFFFFFF

    # Start one clock for the whole test.
    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    # Asynchronous reset: drive every input port to a known value.
    dut.rst.value = 1
    dut.instr_data.value = rom[0]
    dut.data_read_data.value = 0x00000000
    await Timer(1, unit="ns")

    # Release reset.  No extra Timer here: the next rising edge is the
    # first one that commits, and it executes the instruction at pc=0.
    dut.rst.value = 0

    # Two rising edges advance pc: 0 -> 4 -> 8.
    # After the second edge the current instruction is the SW at pc=8.
    for _ in range(2):
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        pc = int(dut.instr_addr.value)
        dut.instr_data.value = rom[pc // 4]
        dut.data_read_data.value = 0x00000000
        await Timer(1, unit="ns")

    # The store cycle is now active.  Sample the public data bus.
    await Timer(1, unit="ns")

    observed_addr = int(dut.data_addr.value)
    observed_write = int(dut.data_write.value)
    observed_width = int(dut.data_width.value)
    observed_data = int(dut.data_write_data.value)

    assert observed_write == 1, (
        f"expected data_write = 1 for the SW, observed {observed_write}"
    )
    assert observed_width == 0x2, (
        f"expected data_width = 0x2 (word), observed 0x{observed_width:X}"
    )
    assert observed_addr == 0x00000000, (
        f"expected data_addr = 0x00000000, observed 0x{observed_addr:08X}"
    )
    assert observed_data == expected_data, (
        f"expected data_write_data = 0x{expected_data:08X} "
        f"(AUIPC result: pc 0x{auipc_pc:08X} + 0x1000), "
        f"observed 0x{observed_data:08X}"
    )
