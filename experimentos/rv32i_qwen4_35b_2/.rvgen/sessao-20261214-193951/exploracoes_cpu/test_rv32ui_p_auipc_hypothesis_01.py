import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer

from rvgen.riscv_asm import assemble_rv32i


def w32(value):
    # Every 32-bit DUT port value must fit its declared width exactly.
    return int(value) & 0xFFFFFFFF


@cocotb.test()
async def test_sub_funct7_bit5_boundary(dut):
    # Causal experiment: an R-type SUB whose only distinguishing feature is
    # funct7(5)=1 (funct7=0x20, funct3=0x0) must commit rs1-rs2, not rs1+rs2.
    # The architectural observation is the SUB result stored to RAM; the internal
    # PC is read as a supporting diagnostic for the same cycle.
    program = assemble_rv32i(
        "addi x5, x0, 16\n"
        "addi x6, x0, 4\n"
        "add x7, x5, x6\n"
        "sub x8, x5, x6\n"
        "sw x7, 256(x0)\n"
        "sw x8, 260(x0)\n"
        "halt: jal x0, halt\n"
    )

    # Virtual 32-bit-word RAM behind the public data ports (little-endian).
    ram = [0] * 256
    ram_mask = len(ram) - 1

    def ram_word(addr):
        return ram[(int(addr) >> 2) & ram_mask] & 0xFFFFFFFF

    def ram_write(addr, width, wdata):
        base = int(addr) & 0xFFFFFFFC
        idx = (base >> 2) & ram_mask
        word = ram[idx]
        if width == 0:  # byte
            shift = (int(addr) & 0x3) * 8
            word = (word & ~(0xFF << shift)) | ((int(wdata) & 0xFF) << shift)
        elif width == 1:  # halfword
            shift = (int(addr) & 0x3) * 8
            word = (word & ~(0xFFFF << shift)) | ((int(wdata) & 0xFFFF) << shift)
        else:  # word
            word = int(wdata)
        ram[idx] = word & 0xFFFFFFFF

    # Instruction addresses in program order: the ADD control is the third
    # instruction and the SUB boundary case is the fourth.
    add_pc = sorted(program.keys())[2]
    sub_pc = sorted(program.keys())[3]

    # Single clock for the DUT.
    dut.clk.value = 0
    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    # Drive every input port to a known value. rst is asynchronous, active high.
    dut.rst.value = 1
    dut.instr_data.value = w32(0x00000000)
    dut.data_read_data.value = w32(0x00000000)
    await Timer(1, unit="ns")

    # Fetch the word for pc = 0x00000000, then release reset.
    dut.instr_data.value = w32(program.get(0x00000000, 0x00000000))
    dut.rst.value = 0
    await Timer(1, unit="ns")

    budget = 64
    cycles = 0
    last_addr = None
    repeats = 0
    pending_write = None

    # Internal diagnostic samples captured mid-cycle for the ADD and SUB cycles.
    internal = {}

    while cycles < budget:
        # Mid-cycle: pc is stable.
        await FallingEdge(dut.clk)
        await Timer(1, unit="ns")

        # Direct read of the simulator-confirmed internal PC signal.
        pc_now = w32(dut.pc.value)
        if pc_now == add_pc or pc_now == sub_pc:
            internal[pc_now] = {
                "pc": pc_now,
            }

        # Refresh the asynchronous instruction ROM and data RAM responses.
        ia = w32(dut.instr_addr.value)
        dut.instr_data.value = w32(program.get(ia & 0xFFFFFFFC, 0x00000000))
        dut.data_read_data.value = w32(ram_word(int(dut.data_addr.value)))

        # Capture the store transaction that the upcoming rising edge commits.
        if int(dut.data_write.value) == 1:
            pending_write = (
                w32(dut.data_addr.value),
                int(dut.data_width.value),
                w32(dut.data_write_data.value),
            )
        else:
            pending_write = None

        # Rising edge: the virtual RAM commits the captured write.
        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")
        cycles += 1
        if pending_write is not None:
            ram_write(*pending_write)
            pending_write = None

        # Termination detection: the halt loop holds one instruction address.
        ia_now = w32(dut.instr_addr.value)
        if ia_now == last_addr:
            repeats += 1
            if repeats >= 2:
                break
        else:
            repeats = 0
            last_addr = ia_now

    add_info = internal.get(add_pc, {})
    sub_info = internal.get(sub_pc, {})

    # Control: operand fetch, ADD path and store path commit 0x00000014.
    observed_control = ram_word(0x00000100)
    assert observed_control == 0x00000014, (
        "expected RAM[0x00000100] = 0x00000014 (add control), "
        f"observed 0x{observed_control:08X}"
    )

    # Focal: SUB at the funct7 bit-5 boundary must yield 16 - 4 = 0x0000000C.
    observed_sub = ram_word(0x00000104)
    assert observed_sub == 0x0000000C, (
        "expected RAM[0x00000104] = 0x0000000C (correct SUB at the "
        f"funct7=0x20 boundary), observed 0x{observed_sub:08X}; "
        f"internal sub-cycle pc=0x{sub_info.get('pc', 0):08X}; "
        f"add-cycle pc=0x{add_info.get('pc', 0):08X}; "
        "0x00000014 would confirm SUB misdecoded as ADD"
    )
