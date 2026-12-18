import cocotb
from cocotb.triggers import Timer


def eligible(valid, kind, rd):
    return bool(valid) and kind in (0x1, 0x2) and not (kind == 0x1 and rd == 0x00)


def reference_operand(stage, kind, index, supplied, inputs):
    if kind not in (0x1, 0x2) or (kind == 0x1 and index == 0x00):
        return 0x00000000

    if (
        stage == "ex"
        and eligible(inputs["ex_mem_valid"], inputs["ex_mem_kind"], inputs["ex_mem_rd"])
        and inputs["ex_mem_mem_read"] == 0
        and kind == inputs["ex_mem_kind"]
        and index == inputs["ex_mem_rd"]
    ):
        return inputs["ex_mem_value"]

    if (
        eligible(inputs["mem_wb_valid"], inputs["mem_wb_kind"], inputs["mem_wb_rd"])
        and kind == inputs["mem_wb_kind"]
        and index == inputs["mem_wb_rd"]
    ):
        return inputs["mem_wb_value"]

    return supplied


@cocotb.test()
async def test_invalid_ex_mem_falls_back_to_ex_data(dut):
    inputs = {
        "id_index1": 0x00, "id_index2": 0x00, "id_index3": 0x00,
        "ex_index1": 0x05, "ex_index2": 0x00, "ex_index3": 0x00,
        "id_kind1": 0x0, "id_kind2": 0x0, "id_kind3": 0x0,
        "ex_kind1": 0x1, "ex_kind2": 0x0, "ex_kind3": 0x0,
        "id_data1": 0x10203040, "id_data2": 0x20304050, "id_data3": 0x30405060,
        "ex_data1": 0x11223344, "ex_data2": 0x40506070, "ex_data3": 0x50607080,
        "ex_mem_valid": 0,
        "ex_mem_mem_read": 0,
        "ex_mem_kind": 0x1,
        "ex_mem_rd": 0x05,
        "ex_mem_value": 0xA5B6C7D8,
        "mem_wb_valid": 0,
        "mem_wb_kind": 0x1,
        "mem_wb_rd": 0x05,
        "mem_wb_value": 0xDEADBEEF,
    }

    for name, value in inputs.items():
        getattr(dut, name).value = value

    await Timer(1, unit="ns")

    for stage in ("id", "ex"):
        for number in range(1, 4):
            expected = reference_operand(
                stage,
                inputs[f"{stage}_kind{number}"],
                inputs[f"{stage}_index{number}"],
                inputs[f"{stage}_data{number}"],
                inputs,
            )
            observed = int(getattr(dut, f"{stage}_operand{number}").value)
            assert observed == expected, (
                f"{stage}_operand{number}: expected 0x{expected:08X}, "
                f"observed 0x{observed:08X}"
            )
