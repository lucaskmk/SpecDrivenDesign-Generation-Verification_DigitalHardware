import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_integer_x0_is_not_forwarded_from_ex_mem(dut):
    """An EX integer source x0 is not forwarded despite an EX/MEM integer write to x0."""
    inputs = {
        "id_rs1": 0x09,
        "id_rs2": 0x12,
        "id_rs3": 0x14,
        "id_use_rs1": 0,
        "id_use_rs2": 0,
        "id_use_frs1": 0,
        "id_use_frs2": 0,
        "id_use_frs3": 0,
        # Focal factor: the integer source of channel a is register zero.
        "ex_rs1": 0x00,
        "ex_rs2": 0x12,
        "ex_rs3": 0x14,
        "ex_use_frs1": 0,
        "ex_use_frs2": 0,
        "ex_rd": 0x03,
        "ex_is_load": 0,
        "ex_x_we": 0,
        "ex_f_we": 0,
        # The EX/MEM destination matches and its integer write enable is set.
        "mem_rd": 0x00,
        "mem_x_we": 1,
        "mem_f_we": 0,
        "wb_rd": 0x0C,
        "wb_x_we": 0,
        "wb_f_we": 0,
    }
    for name, value in inputs.items():
        getattr(dut, name).value = value

    await Timer(1, unit="ns")

    expected_outputs = {
        "fwd_a": 0x0,
        "fwd_b": 0x0,
        "fwd_c": 0x0,
        "load_use_stall": 0,
    }
    for name, expected in expected_outputs.items():
        observed = int(getattr(dut, name).value)
        assert observed == expected, (
            f"{name}: expected 0x{expected:X}, observed 0x{observed:X} "
            f"with inputs {inputs}"
        )
