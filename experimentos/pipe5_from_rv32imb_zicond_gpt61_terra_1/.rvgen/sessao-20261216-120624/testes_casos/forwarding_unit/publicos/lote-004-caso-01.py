import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_id_fallback_on_eligible_mem_wb_mismatch(dut):
    inputs = {
        "id_rs1_index": 0x03,
        "id_rs2_index": 0x04,
        "id_rs1_data": 0x11223344,
        "id_rs2_data": 0x55667788,
        "ex_rs1_index": 0x05,
        "ex_rs2_index": 0x06,
        "ex_rs1_data": 0x99AABBCC,
        "ex_rs2_data": 0xDDEEFF00,
        "ex_mem_valid": 0,
        "ex_mem_reg_write": 1,
        "ex_mem_mem_read": 0,
        "ex_mem_rd": 0x03,
        "ex_mem_value": 0x12345678,
        "mem_wb_valid": 1,
        "mem_wb_reg_write": 1,
        "mem_wb_rd": 0x07,
        "mem_wb_value": 0x87654321,
    }

    for name, value in inputs.items():
        getattr(dut, name).value = value

    def expected_operand(stage, number):
        index = inputs[f"{stage}_rs{number}_index"]
        if index == 0:
            return 0x00000000

        ex_mem_eligible = (
            inputs["ex_mem_valid"] == 1
            and inputs["ex_mem_reg_write"] == 1
            and inputs["ex_mem_mem_read"] == 0
            and inputs["ex_mem_rd"] != 0
        )
        mem_wb_eligible = (
            inputs["mem_wb_valid"] == 1
            and inputs["mem_wb_reg_write"] == 1
            and inputs["mem_wb_rd"] != 0
        )

        if stage == "ex" and ex_mem_eligible and inputs["ex_mem_rd"] == index:
            return inputs["ex_mem_value"]
        if mem_wb_eligible and inputs["mem_wb_rd"] == index:
            return inputs["mem_wb_value"]
        return inputs[f"{stage}_rs{number}_data"]

    await Timer(1, unit="ns")

    for stage in ("id", "ex"):
        for number in (1, 2):
            name = f"{stage}_operand{number}"
            expected = expected_operand(stage, number)
            observed = int(getattr(dut, name).value)
            assert observed == expected, (
                f"{name}: expected 0x{expected:08X}, observed 0x{observed:08X}"
            )
