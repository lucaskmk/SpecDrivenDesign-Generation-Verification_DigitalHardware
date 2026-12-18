import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32i


@cocotb.test()
async def test_slti_rs1_one_imm_one_stores_zero(dut):
    """slti with rs1=0x00000001 and immediate=0x001 must yield 0x00000000.

    Reproduces the architectural case rejected by official rv32ui-p-slti
    (TEST_IMM_OP(3, slti, 0, 0x0000000000000001, 0x001)): the signed
    comparison 1 < 1 is false, so the destination register must equal
    0x00000000. The result is observed through one word store on the public
    data ports: data_write_data must be 0x00000000 and the addressed word
    must change from the 0xDEADBEEF sentinel to 0x00000000.

    Ports exercised (all declared by entity `cpu`):
      inputs  : clk, rst, instr_data, data_read_data
      outputs : instr_addr, data_addr, data_write, data_width, data_write_data
    """
    # Focal program. Only the slti operand pair named by the official evidence
    # is exercised; the remaining instructions are register setup and one
    # observable store, plus the mandatory halt loop.
    program = assemble_rv32i(
        "addi x1, x0, 1\n"
        "slti x2, x1, 1\n"
        "addi x3, x0, 64\n"
        "sw x2, 0(x3)\n"
        "halt: jal x0, halt\n"
    )
    rom = {}
    for pc, word in program.items():
        rom[int(pc)] = int(word) & 0xFFFFFFFF

    # Minimal external little-endian byte-addressed data-memory model.
    data_base = 0x00000040
    sentinel = 0xDEADBEEF
    ram = {}
    for i in range(4):
        ram[data_base + i] = (sentinel >> (8 * i)) & 0xFF

    def ram_word(base):
        word = 0
        for i in range(4):
            word |= ram.get(base + i, 0) << (8 * i)
        return word

    def apply_store(addr, width_code, wdata):
        # data_width: 0x0 -> byte, 0x1 -> halfword, 0x2 -> word.
        if width_code > 0x2:
            return
        nbytes = 1 << width_code
        for i in range(nbytes):
            ram[addr + i] = (wdata >> (8 * i)) & 0xFF

    # Drive every input port to a known value before any observation.
    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0x00000000
    dut.data_read_data.value = 0x00000000
    await Timer(1, unit="ns")

    observed = int(dut.instr_addr.value)
    assert observed == 0x00000000, (
        f"expected instr_addr 0x00000000 while rst=1, observed 0x{observed:08x}"
    )

    # Asynchronous reset: deassert without any clock edge, PC must hold.
    dut.rst.value = 0
    await Timer(1, unit="ns")
    observed = int(dut.instr_addr.value)
    assert observed == 0x00000000, (
        f"expected instr_addr 0x00000000 after reset deassert, "
        f"observed 0x{observed:08x}"
    )

    clock = Clock(dut.clk, 10, units="ns")
    cocotb.start_soon(clock.start())

    async def step():
        """Present the word at the current PC and commit it on one rising edge."""
        pc = int(dut.instr_addr.value)
        assert pc in rom, (
            f"expected the PC to address a program word, observed 0x{pc:08x}"
        )
        dut.instr_data.value = rom[pc]
        await Timer(1, unit="ns")

        snapshot = {
            "pc": pc,
            "data_write": int(dut.data_write.value),
            "data_width": int(dut.data_width.value),
            "data_addr": int(dut.data_addr.value),
            "data_write_data": int(dut.data_write_data.value),
        }

        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

        if snapshot["data_write"] == 1:
            apply_store(
                snapshot["data_addr"],
                snapshot["data_width"],
                snapshot["data_write_data"],
            )
        return snapshot

    # Support step: x1 = 0x00000001, so the slti source is genuinely 1.
    s0 = await step()
    assert s0["pc"] == 0x00000000, (
        f"expected first instruction at 0x00000000, observed 0x{s0['pc']:08x}"
    )
    assert s0["data_write"] == 0, (
        f"expected data_write 0 for addi, observed {s0['data_write']}"
    )
    observed = int(dut.instr_addr.value)
    assert observed == 0x00000004, (
        f"expected instr_addr 0x00000004 after addi, observed 0x{observed:08x}"
    )

    # Support step: the focal slti itself (result lands in x2, no bus effect).
    s1 = await step()
    assert s1["pc"] == 0x00000004, (
        f"expected slti at 0x00000004, observed 0x{s1['pc']:08x}"
    )
    assert s1["data_write"] == 0, (
        f"expected data_write 0 for slti, observed {s1['data_write']}"
    )
    observed = int(dut.instr_addr.value)
    assert observed == 0x00000008, (
        f"expected instr_addr 0x00000008 after slti, observed 0x{observed:08x}"
    )

    # Support step: store base address.
    s2 = await step()
    assert s2["pc"] == 0x00000008, (
        f"expected base setup at 0x00000008, observed 0x{s2['pc']:08x}"
    )
    assert s2["data_write"] == 0, (
        f"expected data_write 0 for addi, observed {s2['data_write']}"
    )
    observed = int(dut.instr_addr.value)
    assert observed == 0x0000000C, (
        f"expected instr_addr 0x0000000C after base setup, "
        f"observed 0x{observed:08x}"
    )

    # The sentinel proves the following change is caused by the store.
    observed = ram_word(data_base)
    assert observed == sentinel, (
        f"expected sentinel word 0x{sentinel:08x} before the store, "
        f"observed 0x{observed:08x}"
    )

    # Focal observation: sw x2, 0(x3) carries the slti result 0x00000000.
    s3 = await step()
    assert s3["pc"] == 0x0000000C, (
        f"expected store at 0x0000000C, observed 0x{s3['pc']:08x}"
    )
    assert s3["data_write"] == 1, (
        f"expected data_write 1 for sw, observed {s3['data_write']}"
    )
    assert s3["data_width"] == 0x2, (
        f"expected data_width 0x2 (word) for sw, observed 0x{s3['data_width']:x}"
    )
    assert s3["data_addr"] == data_base, (
        f"expected data_addr 0x{data_base:08x} for sw x2, 0(x3), "
        f"observed 0x{s3['data_addr']:08x}"
    )
    assert s3["data_write_data"] == 0x00000000, (
        "expected data_write_data 0x00000000 (slti rs1=0x00000001, imm=0x001 "
        f"is false), observed 0x{s3['data_write_data']:08x}"
    )

    observed = int(dut.instr_addr.value)
    assert observed == 0x00000010, (
        f"expected instr_addr 0x00000010 (halt loop) after the store, "
        f"observed 0x{observed:08x}"
    )

    observed = ram_word(data_base)
    assert observed == 0x00000000, (
        f"expected the word at 0x{data_base:08x} to become 0x00000000 after "
        f"the store, observed 0x{observed:08x}"
    )
