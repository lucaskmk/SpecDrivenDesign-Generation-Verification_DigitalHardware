import cocotb
from cocotb.triggers import Timer


def reference_outputs(inputs):
    wb_eligible = (
        inputs["mem_wb_valid"] == 1
        and inputs["mem_wb_reg_write"] == 1
        and inputs["mem_wb_rd"] != 0x00
    )
    mem_eligible = (
        inputs["ex_mem_valid"] == 1
        and inputs["ex_mem_reg_write"] == 1
        and inputs["ex_mem_mem_read"] == 0
        and inputs["ex_mem_rd"] != 0x00
    )

    def select(stage, operand):
        index = inputs[f"{stage}_rs{operand}_index"]
        data = inputs[f"{stage}_rs{operand}_data"]
        if index == 0x00:
            return 0x00000000
        if stage == "ex" and mem_eligible and index == inputs["ex_mem_rd"]:
            return inputs["ex_mem_value"]
        if wb_eligible and index == inputs["mem_wb_rd"]:
            return inputs["mem_wb_value"]
        return data

    return {
        "id_operand1": select("id", 1),
        "id_operand2": select("id", 2),
        "ex_operand1": select("ex", 1),
        "ex_operand2": select("ex", 2),
    }


@cocotb.test()
async def test_id_operand1_x0_selects_zero(dut):
    inputs = {
        "id_rs1_index": 0x00,
        "id_rs2_index": 0x04,
        "id_rs1_data": 0x12345678,
        "id_rs2_data": 0x23456789,
        "ex_rs1_index": 0x05,
        "ex_rs2_index": 0x06,
        "ex_rs1_data": 0x3456789A,
        "ex_rs2_data": 0x456789AB,
        "ex_mem_valid": 0,
        "ex_mem_reg_write": 1,
        "ex_mem_mem_read": 0,
        "ex_mem_rd": 0x07,
        "ex_mem_value": 0x56789ABC,
        "mem_wb_valid": 0,
        "mem_wb_reg_write": 1,
        "mem_wb_rd": 0x08,
        "mem_wb_value": 0x6789ABCD,
    }

    for name, value in inputs.items():
        getattr(dut, name).value = value

    await Timer(1, unit="ns")

    observed = int(dut.id_operand1.value)
    assert observed == 0x00000000, (
        f"id_operand1: expected 0x00000000, observed 0x{observed:08X}"
    )

    for name, expected in reference_outputs(inputs).items():
        observed = int(getattr(dut, name).value)
        assert observed == expected, (
            f"{name}: expected 0x{expected:08X}, observed 0x{observed:08X}"
        )
