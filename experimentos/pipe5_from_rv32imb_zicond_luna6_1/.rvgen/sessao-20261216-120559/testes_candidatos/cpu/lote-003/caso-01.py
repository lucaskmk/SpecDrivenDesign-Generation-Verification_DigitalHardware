import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer
from rvgen.riscv_asm import assemble_rv32imb_zicond


WORD_MASK = 0xFFFFFFFF


def _assembled_words(source):
    result = assemble_rv32imb_zicond(source)
    if isinstance(result, bytes):
        words = [
            int.from_bytes(result[offset:offset + 4], "little")
            for offset in range(0, len(result), 4)
        ]
    else:
        words = [int(word) for word in result]
    return [word & WORD_MASK for word in words]


def _drive_fitting_value(port, value):
    """Drive a value masked to the declared width of the DUT port."""
    try:
        width = len(port)
    except TypeError:
        width = 1
    port.value = int(value) & ((1 << width) - 1)


@cocotb.test()
async def test_pipeline_architectural_behavior(dut):
    program = _assembled_words(
        "addi x1, x0, 5\n"
        "addi x2, x0, 7\n"
        "add x3, x1, x2\n"
        "sw x3, 0(x0)\n"
        "lw x4, 0(x0)\n"
        "addi x5, x4, 1\n"
        "sw x5, 4(x0)\n"
        "beq x5, x5, branch_taken\n"
        "addi x6, x0, 99\n"
        "sw x6, 8(x0)\n"
        "branch_taken:\n"
        "bne x5, x3, branch_second\n"
        "sw x6, 72(x0)\n"
        "branch_second:\n"
        "jal x0, jump_target\n"
        "sw x6, 76(x0)\n"
        "jump_target:\n"
        "addi x9, x0, 42\n"
        "sw x9, 12(x0)\n"
        "addi x10, x0, -7\n"
        "addi x11, x0, 2\n"
        "div x12, x10, x11\n"
        "rem x13, x10, x11\n"
        "sw x12, 16(x0)\n"
        "sw x13, 20(x0)\n"
        "divu x16, x10, x11\n"
        "remu x17, x10, x11\n"
        "sw x16, 24(x0)\n"
        "sw x17, 28(x0)\n"
        "div x18, x10, x0\n"
        "rem x19, x10, x0\n"
        "sw x18, 32(x0)\n"
        "sw x19, 36(x0)\n"
        "addi x14, x0, 127\n"
        "sb x14, 40(x0)\n"
        "lb x15, 40(x0)\n"
        "sw x15, 44(x0)\n"
        "addi x14, x0, -128\n"
        "sb x14, 41(x0)\n"
        "lb x15, 41(x0)\n"
        "sw x15, 48(x0)\n"
        "lbu x15, 41(x0)\n"
        "sw x15, 52(x0)\n"
        "addi x14, x0, 291\n"
        "sh x14, 54(x0)\n"
        "lh x15, 54(x0)\n"
        "sw x15, 56(x0)\n"
        "lhu x15, 54(x0)\n"
        "sw x15, 60(x0)\n"
        "lui x14, 8\n"
        "addi x14, x14, 1\n"
        "sh x14, 58(x0)\n"
        "lh x15, 58(x0)\n"
        "sw x15, 64(x0)\n"
        "lhu x15, 58(x0)\n"
        "sw x15, 68(x0)\n"
        "done:\n"
        "jal x0, done\n"
    )

    instructions = {
        (index * 4) & WORD_MASK: word
        for index, word in enumerate(program)
    }
    halt_instruction = 0x0000006F

    _drive_fitting_value(dut.clk, 0)
    _drive_fitting_value(dut.rst, 1)
    _drive_fitting_value(dut.instr_data, program[0])
    _drive_fitting_value(dut.data_read_data, 0)

    clock = Clock(dut.clk, 10, unit="ns")
    clock.start()

    await Timer(1, unit="ns")
    _drive_fitting_value(dut.rst, 0)

    memory = {}
    observed_transactions = []

    def read_aligned_word(address):
        aligned_address = address & 0xFFFFFFFC
        return sum(
            (memory.get((aligned_address + byte_index) & WORD_MASK, 0) & 0xFF)
            << (8 * byte_index)
            for byte_index in range(4)
        ) & WORD_MASK

    def commit_store(address, width, data):
        sizes = {0x0: 1, 0x1: 2, 0x2: 4}
        size = sizes.get(width, 0)
        address &= WORD_MASK
        data &= WORD_MASK
        for byte_index in range(size):
            memory[(address + byte_index) & WORD_MASK] = (
                data >> (8 * byte_index)
            ) & 0xFF

    # Respond to asynchronous instruction and data reads before each active edge.
    # Capture the MEM-stage transaction before that edge and commit it on the edge.
    for _ in range(300):
        await FallingEdge(dut.clk)

        instruction_address = int(dut.instr_addr.value) & WORD_MASK
        instruction_word = instructions.get(instruction_address, halt_instruction)
        _drive_fitting_value(dut.instr_data, instruction_word)

        data_address = int(dut.data_addr.value) & WORD_MASK
        _drive_fitting_value(
            dut.data_read_data,
            read_aligned_word(data_address),
        )

        await Timer(1, unit="ns")

        store_pending = None
        if int(dut.data_write.value) == 1:
            store_pending = (
                int(dut.data_width.value),
                int(dut.data_addr.value) & WORD_MASK,
                int(dut.data_write_data.value) & WORD_MASK,
            )
            observed_transactions.append(store_pending)

        await RisingEdge(dut.clk)
        if store_pending is not None:
            commit_store(
                store_pending[1],
                store_pending[0],
                store_pending[2],
            )
        await Timer(1, unit="ns")

    expected_transactions = [
        (0x2, 0x00000000, 0x0000000C),
        (0x2, 0x00000004, 0x0000000D),
        (0x2, 0x0000000C, 0x0000002A),
        (0x2, 0x00000010, 0xFFFFFFFD),
        (0x2, 0x00000014, 0xFFFFFFFF),
        (0x2, 0x00000018, 0x7FFFFFFC),
        (0x2, 0x0000001C, 0x00000001),
        (0x2, 0x00000020, 0xFFFFFFFF),
        (0x2, 0x00000024, 0xFFFFFFF9),
        (0x0, 0x00000028, 0x0000007F),
        (0x2, 0x0000002C, 0x0000007F),
        (0x0, 0x00000029, 0xFFFFFF80),
        (0x2, 0x00000030, 0xFFFFFF80),
        (0x2, 0x00000034, 0x00000080),
        (0x1, 0x00000036, 0x00000123),
        (0x2, 0x00000038, 0x00000123),
        (0x2, 0x0000003C, 0x00000123),
        (0x1, 0x0000003A, 0x00008001),
        (0x2, 0x00000040, 0xFFFF8001),
        (0x2, 0x00000044, 0x00008001),
    ]

    assert observed_transactions == expected_transactions, (
        "expected the ordered architectural store transactions "
        f"{expected_transactions}, observed {observed_transactions}"
    )

    expected_words = {
        0x00000000: 0x0000000C,
        0x00000004: 0x0000000D,
        0x0000000C: 0x0000002A,
        0x00000010: 0xFFFFFFFD,
        0x00000014: 0xFFFFFFFF,
        0x00000018: 0x7FFFFFFC,
        0x0000001C: 0x00000001,
        0x00000020: 0xFFFFFFFF,
        0x00000024: 0xFFFFFFF9,
        0x0000002C: 0x0000007F,
        0x00000030: 0xFFFFFF80,
        0x00000034: 0x01230080,
        0x00000038: 0x80010123,
        0x0000003C: 0x00000123,
        0x00000040: 0xFFFF8001,
        0x00000044: 0x00008001,
    }
    for address, expected_value in expected_words.items():
        observed_value = read_aligned_word(address)
        assert observed_value == expected_value, (
            f"expected memory word at 0x{address:08X} to be "
            f"0x{expected_value:08X}, observed 0x{observed_value:08X}"
        )

    for address in (0x00000008, 0x00000048, 0x0000004C):
        assert not any(
            transaction[1] == address for transaction in observed_transactions
        ), (
            f"expected no speculative store to 0x{address:08X}, "
            f"observed a store transaction"
        )
