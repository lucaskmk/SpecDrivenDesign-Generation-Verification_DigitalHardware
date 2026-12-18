import cocotb
from cocotb.triggers import Timer


def encode_rori(rd, rs1, shamt):
    return (
        (0x30 << 25)
        | ((shamt & 0x1F) << 20)
        | ((rs1 & 0x1F) << 15)
        | (0x5 << 12)
        | ((rd & 0x1F) << 7)
        | 0x13
    )


@cocotb.test()
async def test_rori_immediate_rotation_regression(dut):
    # The shamt=4 case exercises the RORI encoding and rotation path implicated
    # by the simulator failure. The other cases cover zero and boundary amounts.
    cases = [
        (4, 0x18000000),
        (0, 0x80000001),
        (1, 0xC0000000),
        (31, 0x00000003),
    ]

    pc = 0xFFFFFFFC
    rd = 9
    rs1 = 6

    for shamt, expected_result in cases:
        dut.instr.value = encode_rori(rd, rs1, shamt)
        dut.pc.value = pc
        dut.rs1_data.value = 0x80000001
        dut.rs2_data.value = 0xA5C39E71
        dut.data_read_data.value = 0xD36A91E7

        await Timer(1, unit="ns")

        expected_outputs = {
            "rd_addr": rd,
            "rd_data": expected_result,
            "rd_write": 1,
            "next_pc": 0x00000000,
            "data_addr": 0x00000000,
            "data_write": 0,
            "data_width": 0x2,
            "data_write_data": 0x00000000,
        }

        for name, expected in expected_outputs.items():
            observed = int(getattr(dut, name).value)
            assert observed == expected, (
                f"RORI shamt=0x{shamt:02X}: {name} expected "
                f"0x{expected:08X}, observed 0x{observed:08X}"
            )
