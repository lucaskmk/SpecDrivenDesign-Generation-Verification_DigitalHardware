import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, Timer

from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


def _assembled_words(result):
    """Convert assembler output into a sequence of 32-bit instruction words."""
    if isinstance(result, dict):
        items = sorted(result.items(), key=lambda item: int(item[0]))
        values = [value for _, value in items]
    elif isinstance(result, (bytes, bytearray)):
        if len(result) % 4:
            raise AssertionError("assembler output length must be a multiple of 4 bytes")
        values = [
            int.from_bytes(result[index:index + 4], "little")
            for index in range(0, len(result), 4)
        ]
    else:
        values = list(result)

    words = []
    for value in values:
        if isinstance(value, str):
            try:
                word = int(value, 0)
            except ValueError:
                word = int(value, 16)
        else:
            word = int(value)
        words.append(word & 0xFFFFFFFF)
    return words


@cocotb.test()
async def test_addi_from_x0_result_observed_on_store_bus(dut):
    source = """
        addi x5, x0, 42
        addi x0, x0, 0
        addi x0, x0, 0
        addi x0, x0, 0
        addi x0, x0, 0
        addi x0, x0, 0
        addi x0, x0, 0
        sw x5, 0(x0)
        addi x0, x0, 0
    """
    words = _assembled_words(assemble_rv32imfcb_zicond_zicsr(source))
    program = {4 * index: word for index, word in enumerate(words)}
    nop = _assembled_words(
        assemble_rv32imfcb_zicond_zicsr("addi x0, x0, 0")
    )[0]

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = 0
    dut.data_read_data.value = 0

    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await Timer(1, unit="ns")

    assert int(dut.instr_addr.value) == 0, (
        f"expected instr_addr 0x00000000 during reset, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )
    assert int(dut.data_write.value) == 0, (
        f"expected data_write 0 during reset, observed {int(dut.data_write.value)}"
    )

    await RisingEdge(dut.clk)
    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0, (
        f"expected instr_addr 0x00000000 while reset is held, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )

    dut.rst.value = 0
    await Timer(1, unit="ns")
    assert int(dut.instr_addr.value) == 0, (
        f"expected instr_addr 0x00000000 before the first post-reset edge, "
        f"observed 0x{int(dut.instr_addr.value):08X}"
    )

    store_observed = False
    for _ in range(24):
        fetch_address = int(dut.instr_addr.value)
        dut.instr_data.value = program.get(fetch_address, nop)
        dut.data_read_data.value = 0
        await Timer(1, unit="ns")

        if int(dut.data_write.value) == 1:
            observed_data = int(dut.data_write_data.value)
            assert observed_data == 0x0000002A, (
                f"expected store data 0x0000002A, observed 0x{observed_data:08X}"
            )
            store_observed = True
            await RisingEdge(dut.clk)
            await Timer(1, unit="ns")
            break

        await RisingEdge(dut.clk)
        await Timer(1, unit="ns")

    assert store_observed, "expected a valid store transaction exposing the ADDI result"
