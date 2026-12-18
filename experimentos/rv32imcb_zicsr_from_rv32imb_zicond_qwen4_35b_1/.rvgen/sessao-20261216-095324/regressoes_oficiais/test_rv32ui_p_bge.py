import cocotb
from cocotb.triggers import RisingEdge, FallingEdge, Timer
from cocotb.clock import Clock


def _load_assembler():
    """Locate the assemble_rv32imcb_zicond_zicsr callable."""
    import importlib
    for mod_name in ("assemble_rv32imcb_zicond_zicsr", "riscv_asm", "rvgen.riscv_asm"):
        try:
            mod = importlib.import_module(mod_name)
        except Exception:
            continue
        for func_name in ("assemble_rv32imcb_zicond_zicsr", "assemble"):
            func = getattr(mod, func_name, None)
            if callable(func):
                return func
    raise RuntimeError("could not locate assemble_rv32imcb_zicond_zicsr")


def _to_rom_labels(result):
    """Normalize an assembler result into (rom, labels).

    rom: dict mapping byte address -> 32-bit instruction word.
    labels: dict mapping label name -> its value (address when available).
    """
    rom = {}
    labels = {}

    def collect(obj):
        if isinstance(obj, dict):
            for key, val in obj.items():
                if isinstance(key, int):
                    rom[int(key)] = int(val)
                elif isinstance(key, str):
                    labels[key] = val
        elif isinstance(obj, (list, tuple)):
            for item in obj:
                if isinstance(item, (list, tuple)) and len(item) == 2 and isinstance(item[0], int):
                    rom[int(item[0])] = int(item[1])
                elif isinstance(item, (dict, list, tuple)):
                    collect(item)

    if isinstance(result, dict):
        nested = False
        for key in ("rom", "words", "instructions", "program"):
            if key in result:
                collect(result[key])
                nested = True
        for key in ("labels", "symbols"):
            if key in result:
                collect(result[key])
                nested = True
        if not nested:
            collect(result)
    elif isinstance(result, (list, tuple)):
        addr = 0
        for item in result:
            if isinstance(item, (list, tuple)) and len(item) == 2 and isinstance(item[0], int):
                rom[int(item[0])] = int(item[1])
            elif isinstance(item, int):
                rom[addr] = item
                addr += 4
            elif isinstance(item, (dict, list, tuple)):
                collect(item)
    else:
        for attr in ("rom", "words", "instructions", "program"):
            if hasattr(result, attr):
                collect(getattr(result, attr))
        for attr in ("labels", "symbols"):
            if hasattr(result, attr):
                collect(getattr(result, attr))
    return rom, labels


def assemble_program(source):
    """Assemble source text through assemble_rv32imcb_zicond_zicsr."""
    func = _load_assembler()
    try:
        result = func(source)
    except TypeError:
        result = func(source.splitlines())
    return _to_rom_labels(result)


def apply_store(ram, addr, wdata, width):
    """Commit one store transaction into the word-array RAM model."""
    word_idx = (addr & 0xFFFFFFFC) >> 2
    off = addr & 0x3
    cur = ram[word_idx]
    if width == 0b10:
        ram[word_idx] = wdata & 0xFFFFFFFF
    elif width == 0b01:
        if off & 0x2:
            ram[word_idx] = (cur & 0x0000FFFF) | ((wdata & 0xFFFF) << 16)
        else:
            ram[word_idx] = (cur & 0xFFFF0000) | (wdata & 0xFFFF)
    else:
        shift = off * 8
        mask = (0xFF << shift) & 0xFFFFFFFF
        ram[word_idx] = (cur & (~mask & 0xFFFFFFFF)) | ((wdata << shift) & mask)


@cocotb.test()
async def test_bge_taken_signed_1_minus_1(dut):
    # Reproduce the architectural behavior rejected by official rv32ui-p-bge
    # case 6: TEST_BR2_OP_TAKEN(6, bge, 1, -1).  With x1 = 1 and x2 = -1 the
    # signed comparison 1 >= -1 holds, so `bge x1, x2, tgt` MUST be taken.
    # The program stores a distinctive value on the taken path and a different
    # one on the fall-through path; the single committed store witnesses which
    # path the CPU actually followed.
    source = "\n".join([
        "addi x1, x0, 1",
        "addi x2, x0, -1",
        "addi x5, x0, 0x100",
        "bge x1, x2, tgt",
        "addi x3, x0, 0x0B1",
        "sw x3, 0(x5)",
        "jal x0, stop",
        "tgt:",
        "addi x3, x0, 0x02A",
        "sw x3, 0(x5)",
        "stop:",
        "jal x0, stop",
    ])
    rom, _labels = assemble_program(source)

    TAKEN_VALUE = 0x0000002A
    FALLTHROUGH_VALUE = 0x000000B1
    STORE_ADDR = 0x00000100

    assert rom, "assembler produced an empty program"
    assert 0 in rom, "program was not placed at address 0x00000000"

    ram = [0x00000000] * 256
    store_log = []

    clock = Clock(dut.clk, 10, unit="ns")
    clock.start()

    # Asynchronous active-high reset; drive every input to a known value.
    dut.rst.value = 1
    dut.instr_data.value = rom[0]
    dut.data_read_data.value = 0x00000000
    await Timer(3, unit="ns")
    dut.rst.value = 0
    # PC = 0x00000000 and instr_data = rom[0]; the next rising edge executes it.

    for _ in range(40):
        await RisingEdge(dut.clk)
        pc = int(dut.instr_addr.value)
        if pc not in rom:
            break
        dut.instr_data.value = rom[pc]
        dut.data_read_data.value = 0x00000000
        # Mid-cycle the combinational bus outputs are stable; sample the store.
        await FallingEdge(dut.clk)
        if int(dut.data_write.value) == 1:
            addr = int(dut.data_addr.value)
            width = int(dut.data_width.value)
            wdata = int(dut.data_write_data.value)
            apply_store(ram, addr, wdata, width)
            store_log.append((addr, width, wdata))

    # Exactly one store must commit, and it must carry the taken-path value.
    assert len(store_log) == 1, (
        f"expected exactly 1 store transaction, observed {len(store_log)}"
    )
    addr, width, wdata = store_log[0]
    assert addr == STORE_ADDR, (
        f"expected store address 0x{STORE_ADDR:08X}, observed 0x{addr:08X}"
    )
    assert width == 0x2, (
        f"expected store width 0x2 (word), observed 0x{width:X}"
    )
    assert wdata == TAKEN_VALUE, (
        f"expected store data 0x{TAKEN_VALUE:08X} (bge taken), "
        f"observed 0x{wdata:08X}"
    )
    assert ram[STORE_ADDR >> 2] == TAKEN_VALUE, (
        f"expected RAM[0x{STORE_ADDR >> 2:X}] = 0x{TAKEN_VALUE:08X}, "
        f"observed 0x{ram[STORE_ADDR >> 2]:08X}"
    )
    assert ram[STORE_ADDR >> 2] != FALLTHROUGH_VALUE, (
        f"fall-through value 0x{FALLTHROUGH_VALUE:08X} must not be stored "
        f"(bge was not taken)"
    )
