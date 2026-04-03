#!/usr/bin/env python3
"""Ryu controller for the Network Utilization Monitor project.

Features:
- OpenFlow 1.3 learning-switch behavior
- Periodic port and flow statistics polling
- CSV logging for proof-of-execution artifacts
- Live console output of RX/TX bandwidth utilization
"""

from __future__ import annotations

import csv
import threading
import time
from datetime import datetime
from operator import attrgetter
from pathlib import Path

from ryu.base import app_manager
from ryu.controller import ofp_event
from ryu.controller.handler import CONFIG_DISPATCHER, DEAD_DISPATCHER, MAIN_DISPATCHER
from ryu.controller.handler import set_ev_cls
from ryu.lib import hub
from ryu.lib.packet import ethernet, ether_types, packet
from ryu.ofproto import ofproto_v1_3


class NetworkUtilizationMonitor(app_manager.RyuApp):
    OFP_VERSIONS = [ofproto_v1_3.OFP_VERSION]

    POLL_INTERVAL_SECONDS = 1.0
    LINK_CAPACITY_BPS = 10_000_000
    SWITCH_NAMES = {
        1: "s1",
        2: "s2",
    }
    PORT_PEERS = {
        (1, 1): "h1",
        (1, 2): "h2",
        (1, 3): "s2",
        (2, 1): "h3",
        (2, 2): "h4",
        (2, 3): "s1",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.mac_to_port = {}
        self.datapaths = {}
        self.port_names = {}
        self.previous_port_samples = {}
        self.data_lock = threading.Lock()
        self.console_lock = threading.Lock()
        self.file_lock = threading.Lock()
        self.last_console_header_second = None

        self.project_root = Path(__file__).resolve().parents[1]
        self.logs_dir = self.project_root / "artifacts" / "logs"
        self.logs_dir.mkdir(parents=True, exist_ok=True)
        self.port_stats_path = self.logs_dir / "port_stats.csv"
        self.flow_stats_path = self.logs_dir / "flow_stats.csv"
        self._open_outputs()

        self.monitor_thread = hub.spawn(self._monitor)
        self.logger.info("Port statistics CSV: %s", self.port_stats_path)
        self.logger.info("Flow statistics CSV: %s", self.flow_stats_path)

    def stop(self):
        self._close_outputs()
        super().stop()

    def _open_outputs(self):
        self.port_stats_file = self.port_stats_path.open(
            "w", encoding="utf-8", newline="", buffering=1
        )
        self.flow_stats_file = self.flow_stats_path.open(
            "w", encoding="utf-8", newline="", buffering=1
        )
        self.port_writer = csv.DictWriter(
            self.port_stats_file,
            fieldnames=[
                "timestamp",
                "switch",
                "dpid",
                "port_no",
                "port",
                "peer",
                "rx_bytes",
                "tx_bytes",
                "delta_rx_bytes",
                "delta_tx_bytes",
                "rx_bps",
                "tx_bps",
                "rx_util_pct",
                "tx_util_pct",
            ],
        )
        self.flow_writer = csv.DictWriter(
            self.flow_stats_file,
            fieldnames=[
                "timestamp",
                "switch",
                "dpid",
                "table_id",
                "priority",
                "match",
                "packet_count",
                "byte_count",
                "actions",
            ],
        )
        self.port_writer.writeheader()
        self.flow_writer.writeheader()

    def _close_outputs(self):
        for handle_name in ("port_stats_file", "flow_stats_file"):
            handle = getattr(self, handle_name, None)
            if handle and not handle.closed:
                handle.flush()
                handle.close()

    @staticmethod
    def _dpid_str(dpid):
        return f"{dpid:016x}"

    def _switch_name(self, dpid):
        return self.SWITCH_NAMES.get(dpid, f"dpid-{dpid}")

    def _peer_name(self, dpid, port_no):
        return self.PORT_PEERS.get((dpid, port_no), "unknown")

    def _port_name(self, dpid, port_no):
        return self.port_names.get((dpid, port_no), f"{self._switch_name(dpid)}-eth{port_no}")

    def _write_port_row(self, row):
        with self.file_lock:
            self.port_writer.writerow(row)
            self.port_stats_file.flush()

    def _write_flow_row(self, row):
        with self.file_lock:
            self.flow_writer.writerow(row)
            self.flow_stats_file.flush()

    def _print_console_header(self, header_second):
        with self.console_lock:
            if header_second == self.last_console_header_second:
                return
            self.last_console_header_second = header_second
            self.logger.info(
                "%-8s %-4s %-8s %-6s %12s %12s %10s %10s",
                "time",
                "sw",
                "port",
                "peer",
                "rx_bps",
                "tx_bps",
                "rx_util%",
                "tx_util%",
            )

    def _print_console_row(self, row):
        timestamp = datetime.fromtimestamp(float(row["timestamp"]))
        second_key = timestamp.strftime("%H:%M:%S")
        self._print_console_header(second_key)
        self.logger.info(
            "%-8s %-4s %-8s %-6s %12.0f %12.0f %10.2f %10.2f",
            second_key,
            row["switch"],
            row["port"],
            row["peer"],
            float(row["rx_bps"]),
            float(row["tx_bps"]),
            float(row["rx_util_pct"]),
            float(row["tx_util_pct"]),
        )

    def _monitor(self):
        while True:
            with self.data_lock:
                datapaths = list(self.datapaths.values())
            for datapath in datapaths:
                self._request_port_descriptions(datapath)
                self._request_stats(datapath)
            hub.sleep(self.POLL_INTERVAL_SECONDS)

    def _request_port_descriptions(self, datapath):
        parser = datapath.ofproto_parser
        req = parser.OFPPortDescStatsRequest(datapath, 0)
        datapath.send_msg(req)

    def _request_stats(self, datapath):
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser

        port_req = parser.OFPPortStatsRequest(datapath, 0, ofproto.OFPP_ANY)
        flow_req = parser.OFPFlowStatsRequest(datapath)
        datapath.send_msg(port_req)
        datapath.send_msg(flow_req)

    def add_flow(self, datapath, priority, match, actions, buffer_id=None):
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser
        instructions = [parser.OFPInstructionActions(ofproto.OFPIT_APPLY_ACTIONS, actions)]

        if buffer_id is not None:
            mod = parser.OFPFlowMod(
                datapath=datapath,
                buffer_id=buffer_id,
                priority=priority,
                match=match,
                instructions=instructions,
            )
        else:
            mod = parser.OFPFlowMod(
                datapath=datapath,
                priority=priority,
                match=match,
                instructions=instructions,
            )
        datapath.send_msg(mod)

    @set_ev_cls(ofp_event.EventOFPStateChange, [MAIN_DISPATCHER, DEAD_DISPATCHER])
    def _state_change_handler(self, ev):
        datapath = ev.datapath
        with self.data_lock:
            if ev.state == MAIN_DISPATCHER:
                if datapath.id not in self.datapaths:
                    self.datapaths[datapath.id] = datapath
                    self.logger.info(
                        "Registered datapath %s (%s)",
                        self._switch_name(datapath.id),
                        self._dpid_str(datapath.id),
                    )
            elif ev.state == DEAD_DISPATCHER and datapath.id in self.datapaths:
                del self.datapaths[datapath.id]
                self.logger.info(
                    "Unregistered datapath %s (%s)",
                    self._switch_name(datapath.id),
                    self._dpid_str(datapath.id),
                )

    @set_ev_cls(ofp_event.EventOFPSwitchFeatures, CONFIG_DISPATCHER)
    def _switch_features_handler(self, ev):
        datapath = ev.msg.datapath
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser

        match = parser.OFPMatch()
        actions = [parser.OFPActionOutput(ofproto.OFPP_CONTROLLER, ofproto.OFPCML_NO_BUFFER)]
        self.add_flow(datapath, priority=0, match=match, actions=actions)
        self._request_port_descriptions(datapath)

    @set_ev_cls(ofp_event.EventOFPPortDescStatsReply, MAIN_DISPATCHER)
    def _port_desc_stats_reply_handler(self, ev):
        datapath = ev.msg.datapath
        ofproto = datapath.ofproto
        for port in ev.msg.body:
            if port.port_no >= ofproto.OFPP_MAX:
                continue
            name = port.name.decode("utf-8", errors="ignore").strip("\x00")
            self.port_names[(datapath.id, port.port_no)] = name

    @set_ev_cls(ofp_event.EventOFPPacketIn, MAIN_DISPATCHER)
    def _packet_in_handler(self, ev):
        msg = ev.msg
        datapath = msg.datapath
        ofproto = datapath.ofproto
        parser = datapath.ofproto_parser
        in_port = msg.match["in_port"]

        pkt = packet.Packet(msg.data)
        eth_pkt = pkt.get_protocol(ethernet.ethernet)
        if eth_pkt is None:
            return
        if eth_pkt.ethertype == ether_types.ETH_TYPE_LLDP:
            return

        dst = eth_pkt.dst
        src = eth_pkt.src
        dpid = datapath.id

        self.mac_to_port.setdefault(dpid, {})
        self.mac_to_port[dpid][src] = in_port

        out_port = self.mac_to_port[dpid].get(dst, ofproto.OFPP_FLOOD)
        actions = [parser.OFPActionOutput(out_port)]

        if out_port != ofproto.OFPP_FLOOD:
            match = parser.OFPMatch(in_port=in_port, eth_src=src, eth_dst=dst)
            if msg.buffer_id != ofproto.OFP_NO_BUFFER:
                self.add_flow(datapath, 1, match, actions, msg.buffer_id)
                return
            self.add_flow(datapath, 1, match, actions)

        out = parser.OFPPacketOut(
            datapath=datapath,
            buffer_id=msg.buffer_id,
            in_port=in_port,
            actions=actions,
            data=None if msg.buffer_id != ofproto.OFP_NO_BUFFER else msg.data,
        )
        datapath.send_msg(out)

    @set_ev_cls(ofp_event.EventOFPPortStatsReply, MAIN_DISPATCHER)
    def _port_stats_reply_handler(self, ev):
        datapath = ev.msg.datapath
        ofproto = datapath.ofproto
        dpid = datapath.id
        now = time.time()

        for stat in sorted(ev.msg.body, key=attrgetter("port_no")):
            if stat.port_no >= ofproto.OFPP_MAX:
                continue

            sample_key = (dpid, stat.port_no)
            previous = self.previous_port_samples.get(sample_key)
            delta_rx_bytes = 0
            delta_tx_bytes = 0
            rx_bps = 0.0
            tx_bps = 0.0
            rx_util_pct = 0.0
            tx_util_pct = 0.0

            if previous is not None:
                elapsed = max(now - previous["timestamp"], 1e-9)
                delta_rx_bytes = max(stat.rx_bytes - previous["rx_bytes"], 0)
                delta_tx_bytes = max(stat.tx_bytes - previous["tx_bytes"], 0)
                rx_bps = 8.0 * delta_rx_bytes / elapsed
                tx_bps = 8.0 * delta_tx_bytes / elapsed
                rx_util_pct = (rx_bps / self.LINK_CAPACITY_BPS) * 100.0
                tx_util_pct = (tx_bps / self.LINK_CAPACITY_BPS) * 100.0

            self.previous_port_samples[sample_key] = {
                "timestamp": now,
                "rx_bytes": stat.rx_bytes,
                "tx_bytes": stat.tx_bytes,
            }

            row = {
                "timestamp": f"{now:.6f}",
                "switch": self._switch_name(dpid),
                "dpid": self._dpid_str(dpid),
                "port_no": stat.port_no,
                "port": self._port_name(dpid, stat.port_no),
                "peer": self._peer_name(dpid, stat.port_no),
                "rx_bytes": stat.rx_bytes,
                "tx_bytes": stat.tx_bytes,
                "delta_rx_bytes": delta_rx_bytes,
                "delta_tx_bytes": delta_tx_bytes,
                "rx_bps": f"{rx_bps:.6f}",
                "tx_bps": f"{tx_bps:.6f}",
                "rx_util_pct": f"{rx_util_pct:.6f}",
                "tx_util_pct": f"{tx_util_pct:.6f}",
            }
            self._write_port_row(row)
            self._print_console_row(row)

    @set_ev_cls(ofp_event.EventOFPFlowStatsReply, MAIN_DISPATCHER)
    def _flow_stats_reply_handler(self, ev):
        datapath = ev.msg.datapath
        dpid = datapath.id
        now = time.time()

        flows = sorted(
            ev.msg.body,
            key=lambda flow: (flow.table_id, flow.priority, str(flow.match)),
        )
        for flow in flows:
            row = {
                "timestamp": f"{now:.6f}",
                "switch": self._switch_name(dpid),
                "dpid": self._dpid_str(dpid),
                "table_id": flow.table_id,
                "priority": flow.priority,
                "match": str(flow.match),
                "packet_count": flow.packet_count,
                "byte_count": flow.byte_count,
                "actions": self._serialize_instructions(flow.instructions),
            }
            self._write_flow_row(row)

    @staticmethod
    def _serialize_instructions(instructions):
        serialized = []
        for instruction in instructions:
            if hasattr(instruction, "actions"):
                actions = ",".join(str(action) for action in instruction.actions) or "-"
                serialized.append(f"{instruction.__class__.__name__}({actions})")
            else:
                serialized.append(str(instruction))
        return " | ".join(serialized) if serialized else "-"
