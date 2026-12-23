#!/usr/bin/env python3
"""Create a clean standalone Avalon-MM DDR4B Qsys system (50 MHz 32b slave -> emif_ddr4_b)
by cloning the exact validated `emif_ddr4_b` module from the DE5a-Net reference project."""
from __future__ import annotations

import xml.etree.ElementTree as ET
from pathlib import Path

REF_QSYS = Path("/home/soc/linux-bash-fpga/fpga/ep_g3x8_avmm256_stream_ddr4b.qsys")
OUT_QSYS = Path(__file__).resolve().parent / "ddr4b_sys.qsys"


def main() -> None:
    ref_tree = ET.parse(REF_QSYS)
    ref_root = ref_tree.getroot()
    emif_mod = None
    for m in ref_root.findall("module"):
        if m.attrib.get("name") == "emif_ddr4_b":
            emif_mod = m
            break
    if emif_mod is None:
        raise RuntimeError("emif_ddr4_b module not found in reference Qsys")

    # Reset SYS_INFO_UNIQUE_ID so qsys-generate assigns cleanly
    for p in emif_mod.findall("parameter"):
        if p.attrib.get("name") == "SYS_INFO_UNIQUE_ID":
            p.attrib["value"] = "$${FILENAME}_emif_ddr4_b"

    emif_xml = ET.tostring(emif_mod, encoding="unicode")

    qsys_xml = f"""<?xml version="1.0" encoding="UTF-8"?>
<component
   name="$${{FILENAME}}"
   displayName="$${{FILENAME}}"
   version="1.0"
   description="Standalone 32-bit Avalon-MM to DE5a-Net DDR4B EMIF bridge"
   tags=""
   categories="System"
   tool="Qsys">
 <parameter name="device" value="10AX115N2F45E1SG" />
 <parameter name="deviceFamily" value="Arria 10" />
 <parameter name="deviceSpeedGrade" value="1" />
 <parameter name="generationId" value="0" />
 <parameter name="timeStamp" value="0" />
 <parameter name="sopcBorderPoints" value="false" />
 <parameter name="testbenchSystem" value="false" />
 <parameter name="hideFromQSYS" value="false" />
 <parameter name="internal" value="false" />
 <parameter name="bonusData"><![CDATA[element clk_50 {{}}]]></parameter>

 <interface name="clk_50" internal="clk_50.clk_in" type="clock" dir="end" />
 <interface name="reset_50" internal="clk_50.clk_in_reset" type="reset" dir="end" />
 <interface name="ddr_s0" internal="cpu_bridge.s0" type="avalon" dir="end" />
 <interface name="emif_ddr4_b_mem" internal="emif_ddr4_b.mem" type="conduit" dir="end" />
 <interface name="emif_ddr4_b_oct" internal="emif_ddr4_b.oct" type="conduit" dir="end" />
 <interface name="emif_ddr4_b_pll_ref_clk" internal="emif_ddr4_b.pll_ref_clk" type="clock" dir="end" />
 <interface name="emif_ddr4_b_status" internal="emif_ddr4_b.status" type="conduit" dir="end" />
 <interface name="emif_reset_n" internal="emif_ddr4_b.global_reset_n" type="reset" dir="end" />

 <module name="clk_50" kind="clock_source" version="19.1" enabled="1">
  <parameter name="clockFrequency" value="50000000" />
  <parameter name="clockFrequencyKnown" value="true" />
  <parameter name="inputClockFrequency" value="0" />
  <parameter name="resetSynchronousEdges" value="NONE" />
 </module>

 <module name="cpu_bridge" kind="altera_avalon_mm_bridge" version="19.1" enabled="1">
  <parameter name="ADDRESS_UNITS" value="SYMBOLS" />
  <parameter name="ADDRESS_WIDTH" value="32" />
  <parameter name="DATA_WIDTH" value="32" />
  <parameter name="LINEWRAPBURSTS" value="0" />
  <parameter name="MAX_BURST_SIZE" value="1" />
  <parameter name="MAX_PENDING_RESPONSES" value="4" />
  <parameter name="PIPELINE_COMMAND" value="1" />
  <parameter name="PIPELINE_RESPONSE" value="1" />
  <parameter name="SYMBOL_WIDTH" value="8" />
  <parameter name="USE_AUTO_ADDRESS_WIDTH" value="0" />
  <parameter name="USE_RESPONSE" value="0" />
 </module>

 <module name="jtag_master" kind="altera_jtag_avalon_master" version="19.1" enabled="1">
  <parameter name="AUTO_DEVICE" value="10AX115N2F45E1SG" />
  <parameter name="AUTO_DEVICE_FAMILY" value="Arria 10" />
  <parameter name="AUTO_DEVICE_SPEEDGRADE" value="1" />
  <parameter name="COMPONENT_CLOCK" value="0" />
  <parameter name="FAST_VER" value="0" />
  <parameter name="FIFO_DEPTHS" value="2" />
  <parameter name="PLI_PORT" value="50000" />
  <parameter name="USE_PLI" value="0" />
 </module>

 <module name="cc_ddr4b" kind="altera_avalon_mm_clock_crossing_bridge" version="19.1" enabled="1">
  <parameter name="ADDRESS_UNITS" value="SYMBOLS" />
  <parameter name="ADDRESS_WIDTH" value="32" />
  <parameter name="COMMAND_FIFO_DEPTH" value="4" />
  <parameter name="DATA_WIDTH" value="32" />
  <parameter name="MASTER_SYNC_DEPTH" value="2" />
  <parameter name="MAX_BURST_SIZE" value="1" />
  <parameter name="RESPONSE_FIFO_DEPTH" value="4" />
  <parameter name="SLAVE_SYNC_DEPTH" value="2" />
  <parameter name="SYMBOL_WIDTH" value="8" />
  <parameter name="USE_AUTO_ADDRESS_WIDTH" value="0" />
 </module>

 {emif_xml}

 <connection kind="clock" version="19.1" start="clk_50.clk" end="cpu_bridge.clk" />
 <connection kind="clock" version="19.1" start="clk_50.clk" end="jtag_master.clk" />
 <connection kind="clock" version="19.1" start="clk_50.clk" end="cc_ddr4b.s0_clk" />
 <connection kind="clock" version="19.1" start="emif_ddr4_b.emif_usr_clk" end="cc_ddr4b.m0_clk" />

 <connection kind="reset" version="19.1" start="clk_50.clk_reset" end="cpu_bridge.reset" />
 <connection kind="reset" version="19.1" start="clk_50.clk_reset" end="jtag_master.clk_reset" />
 <connection kind="reset" version="19.1" start="clk_50.clk_reset" end="cc_ddr4b.s0_reset" />
 <connection kind="reset" version="19.1" start="emif_ddr4_b.emif_usr_reset_n" end="cc_ddr4b.m0_reset" />

 <connection kind="avalon" version="19.1" start="cpu_bridge.m0" end="cc_ddr4b.s0">
  <parameter name="arbitrationPriority" value="1" />
  <parameter name="baseAddress" value="0x0000" />
  <parameter name="defaultConnection" value="false" />
 </connection>
 <connection kind="avalon" version="19.1" start="jtag_master.master" end="cc_ddr4b.s0">
  <parameter name="arbitrationPriority" value="1" />
  <parameter name="baseAddress" value="0x0000" />
  <parameter name="defaultConnection" value="false" />
 </connection>
 <connection kind="avalon" version="19.1" start="cc_ddr4b.m0" end="emif_ddr4_b.ctrl_amm_0">
  <parameter name="arbitrationPriority" value="1" />
  <parameter name="baseAddress" value="0x0000" />
  <parameter name="defaultConnection" value="false" />
 </connection>

 <interconnectRequirement for="$system" name="qsys_mm.clockCrossingAdapter" value="HANDSHAKE" />
 <interconnectRequirement for="$system" name="qsys_mm.enableEccProtection" value="FALSE" />
 <interconnectRequirement for="$system" name="qsys_mm.insertDefaultSlave" value="FALSE" />
 <interconnectRequirement for="$system" name="qsys_mm.maxAdditionalLatency" value="1" />
</component>
"""
    OUT_QSYS.write_text(qsys_xml, encoding="utf-8")
    print(f"OK: gerado {OUT_QSYS}")


if __name__ == "__main__":
    main()
