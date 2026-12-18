import cocotb
from cocotb.clock import Clock
from cocotb.triggers import Timer

try:
    from rvgen.riscv_asm import assemble_rv32imb_zicond
except ImportError:
    from riscv_asm import assemble_rv32imb_zicond


def assemble_single_instruction(source):
    result = assemble_rv32imb_zicond(source)
    if isinstance(result, int):
        return result
    if isinstance(result, (bytes, bytearray)):
        return int.from_bytes(result[:4], byteorder="little")
    instruction = result[0]
    return int(instruction, 0) if isinstance(instruction, str) else int(instruction)


@cocotb.test()
async def test_addi_has_zero_data_address(dut):
    instruction = assemble_single_instruction("addi x1, x0, 7")

    dut.clk.value = 0
    dut.rst.value = 1
    dut.instr_data.value = instruction
    dut.data_read_data.value = 0x00000000
    Clock(dut.clk, 10, unit="ns").start(start_high=False)

    await Timer(1, unit="ns")
    dut.rst.value = 0
    await Timer(1, unit="ns")

    observed = int(dut.data_addr.value)
    assert observed == 0x00000000, (
        f"expected data_addr 0x00000000 for ADDI, observed 0x{observed:08X}"
    )
