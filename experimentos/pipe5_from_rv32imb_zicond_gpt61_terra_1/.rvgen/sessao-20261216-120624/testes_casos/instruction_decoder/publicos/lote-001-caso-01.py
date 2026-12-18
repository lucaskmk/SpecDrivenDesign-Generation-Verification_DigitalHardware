import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imb_zicond


@cocotb.test()
async def test_addi_rs1_index_routing(dut):
    destination = 0x05
    immediate = -37

    dut.valid.value = 1
    dut.instr.value = 0x00000000

    for source in (0x01, 0x02, 0x04, 0x08, 0x10):
        program = assemble_rv32imb_zicond(
            f"addi x{destination}, x{source}, {immediate}"
        )
        instruction = program if isinstance(program, int) else program[0]
        dut.instr.value = instruction
        await Timer(1, unit="ns")

        expected = {
            "rs1_index": source,
            "rs2_index": immediate & 0x1F,
            "rd_index": destination,
            "uses_rs1": 1,
            "uses_rs2": 0,
            "immediate": immediate & 0xFFFFFFFF,
            "reg_write": 1,
            "mem_read": 0,
            "mem_write": 0,
            "mem_width": 0x0,
            "load_unsigned": 0,
            "is_div": 0,
        }
        for port_name, expected_value in expected.items():
            observed = int(getattr(dut, port_name).value)
            assert observed == expected_value, (
                f"rs1=x{source}: {port_name} expected "
                f"0x{expected_value:X}, observed 0x{observed:X}"
            )
