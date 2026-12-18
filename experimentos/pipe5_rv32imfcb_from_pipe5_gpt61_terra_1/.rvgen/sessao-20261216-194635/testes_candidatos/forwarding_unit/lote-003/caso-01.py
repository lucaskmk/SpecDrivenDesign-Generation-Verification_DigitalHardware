import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_ex_mem_load_is_not_forwarded(dut):
    inputs = {
        "ex_mem_valid": 0,
        "ex_mem_mem_read": 0,
        "ex_mem_kind": 0x1,
        "ex_mem_rd": 0x09,
        "ex_mem_value": 0xA5B6C7D8,
        "mem_wb_valid": 0,
        "mem_wb_kind": 0x1,
        "mem_wb_rd": 0x12,
        "mem_wb_value": 0xDEADBEEF,
    }

    supplied = {
        "id": (0x10203040, 0x20304050, 0x30405060),
        "ex": (0x11223344, 0x50607080, 0x60708090),
    }
    for stage in ("id", "ex"):
        for n in range(1, 4):
            inputs[f"{stage}_index{n}"] = 0x00
            inputs[f"{stage}_kind{n}"] = 0x0
            inputs[f"{stage}_data{n}"] = supplied[stage][n - 1]

    inputs["ex_index1"] = 0x09
    inputs["ex_kind1"] = 0x1

    def eligible(prefix):
        kind = inputs[f"{prefix}_kind"]
        rd = inputs[f"{prefix}_rd"]
        return (
            inputs[f"{prefix}_valid"] == 1
            and kind in (0x1, 0x2)
            and not (kind == 0x1 and rd == 0x00)
            and (prefix != "ex_mem" or inputs["ex_mem_mem_read"] == 0)
        )

    def expected_operand(stage, n):
        kind = inputs[f"{stage}_kind{n}"]
        index = inputs[f"{stage}_index{n}"]
        if kind not in (0x1, 0x2) or (kind == 0x1 and index == 0x00):
            return 0x00000000

        producers = ("ex_mem", "mem_wb") if stage == "ex" else ("mem_wb",)
        for prefix in producers:
            if (
                eligible(prefix)
                and inputs[f"{prefix}_kind"] == kind
                and inputs[f"{prefix}_rd"] == index
            ):
                return inputs[f"{prefix}_value"]
        return inputs[f"{stage}_data{n}"]

    async def drive_and_check(changes, label):
        inputs.update(changes)
        for name, value in inputs.items():
            getattr(dut, name).value = value
        await Timer(1, unit="ns")
        for stage in ("id", "ex"):
            for n in range(1, 4):
                expected = expected_operand(stage, n)
                observed = int(getattr(dut, f"{stage}_operand{n}").value)
                assert observed == expected, (
                    f"{label}: {stage}_operand{n}: expected "
                    f"0x{expected:08X}, observed 0x{observed:08X}"
                )

    # With no eligible producer, the EX operand uses its supplied value.
    await drive_and_check({}, "fallback")

    # A matching, non-load EX/MEM producer is eligible.
    await drive_and_check({"ex_mem_valid": 1}, "eligible EX/MEM")

    # The same matching producer is excluded when it represents a load.
    await drive_and_check({"ex_mem_mem_read": 1}, "EX/MEM load")
    observed = int(dut.ex_operand1.value)
    expected = inputs["ex_data1"]
    assert observed == expected and observed != inputs["ex_mem_value"], (
        f"EX/MEM load: expected supplied value 0x{expected:08X}, "
        f"observed 0x{observed:08X}; producer value is "
        f"0x{inputs['ex_mem_value']:08X}"
    )
