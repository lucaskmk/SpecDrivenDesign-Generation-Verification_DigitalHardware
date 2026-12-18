import cocotb
from cocotb.triggers import Timer
from rvgen.riscv_asm import assemble_rv32imfcb_zicond_zicsr


@cocotb.test()
async def test_addi_rs1_index_routing(dut):
    destination = 0x05
    immediate = -37

    dut.valid.value = 1
    dut.instr.value = 0x00000000

    # The encoding of these outputs was not supplied. Check that changing
    # only rs1 does not change the decoded operand kinds or operation.
    decode_ports = ("src1_kind", "src2_kind", "dst_kind", "operation")
    first_decode = None

    for source in (0x01, 0x02, 0x04, 0x08, 0x10):
        program = assemble_rv32imfcb_zicond_zicsr(
            f"addi x{destination}, x{source}, {immediate}"
        )
        instruction = program if isinstance(program, int) else program[0]
        dut.instr.value = instruction & 0xFFFFFFFF
        await Timer(1, unit="ns")

        expected = {
            "rs1_index": source,
            "rs2_index": immediate & 0x1F,
            "rd_index": destination,
            "immediate": immediate & 0xFFFFFFFF,
            "mem_read": 0,
            "mem_write": 0,
            "mem_width": 0x0,
            "load_unsigned": 0,
        }
        for port_name, expected_value in expected.items():
            observed = int(getattr(dut, port_name).value)
            assert observed == expected_value, (
                f"rs1=x{source}: {port_name} expected "
                f"0x{expected_value:X}, observed 0x{observed:X}"
            )

        decoded = {
            port_name: int(getattr(dut, port_name).value)
            for port_name in decode_ports
        }
        if first_decode is None:
            first_decode = decoded
        else:
            for port_name in decode_ports:
                assert decoded[port_name] == first_decode[port_name], (
                    f"rs1=x{source}: {port_name} expected "
                    f"0x{first_decode[port_name]:X}, "
                    f"observed 0x{decoded[port_name]:X}"
                )
