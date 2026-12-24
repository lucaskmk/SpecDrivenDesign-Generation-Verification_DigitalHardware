import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_integer_load_use_rs1_stalls_id(dut):
    """An integer load in ID/EX feeding the ID rs1 source holds PC and IF/ID and bubbles ID/EX."""
    # ID stage inputs: valid ALU-type instruction reading only x6 through rs1
    dut.id_valid.value = 1
    dut.id_serialize.value = 0
    dut.id_rs1.value = 0x06
    dut.id_rs2.value = 0x09
    dut.id_rs3.value = 0x14
    dut.id_use_rs1.value = 1
    dut.id_use_rs2.value = 0
    dut.id_use_fs1.value = 0
    dut.id_use_fs2.value = 0
    dut.id_use_fs3.value = 0

    # ID/EX stage inputs: valid integer load writing x6
    dut.ex_valid.value = 1
    dut.ex_serialize.value = 0
    dut.ex_mem_read.value = 1
    dut.ex_int_we.value = 1
    dut.ex_fp_we.value = 0
    dut.ex_rd.value = 0x06
    dut.ex_rs1.value = 0x05
    dut.ex_rs2.value = 0x0A
    dut.ex_rs3.value = 0x13
    dut.ex_wait.value = 0
    dut.ex_redirect.value = 0

    # EX/MEM stage inputs: bubble
    dut.mem_valid.value = 0
    dut.mem_serialize.value = 0
    dut.mem_mem_read.value = 0
    dut.mem_int_we.value = 0
    dut.mem_fp_we.value = 0
    dut.mem_rd.value = 0x00
    dut.mem_redirect.value = 0

    # MEM/WB stage inputs: bubble
    dut.wb_valid.value = 0
    dut.wb_int_we.value = 0
    dut.wb_fp_we.value = 0
    dut.wb_rd.value = 0x00

    await Timer(1, unit="ns")

    # Pipeline control row 4 (ID stall requested); no forwarding match exists
    expected_outputs = (
        ("stall_pc", dut.stall_pc, 0x1),
        ("stall_if_id", dut.stall_if_id, 0x1),
        ("stall_id_ex", dut.stall_id_ex, 0x0),
        ("flush_if_id", dut.flush_if_id, 0x0),
        ("flush_id_ex", dut.flush_id_ex, 0x1),
        ("flush_ex_mem", dut.flush_ex_mem, 0x0),
        ("fwd_rs1", dut.fwd_rs1, 0x0),
        ("fwd_rs2", dut.fwd_rs2, 0x0),
        ("fwd_fs1", dut.fwd_fs1, 0x0),
        ("fwd_fs2", dut.fwd_fs2, 0x0),
        ("fwd_fs3", dut.fwd_fs3, 0x0),
    )
    for name, port, expected in expected_outputs:
        observed = int(port.value)
        assert observed == expected, (
            f"{name} during integer load-use on rs1: "
            f"expected 0x{expected:X}, observed 0x{observed:X}"
        )
