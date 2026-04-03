#!/usr/bin/env python3
"""Custom Mininet topology for the Network Utilization Monitor project."""

from __future__ import annotations

import argparse

from mininet.cli import CLI
from mininet.link import TCLink
from mininet.log import info, setLogLevel
from mininet.net import Mininet
from mininet.node import OVSKernelSwitch, RemoteController


DEFAULT_CONTROLLER_IP = "127.0.0.1"
DEFAULT_CONTROLLER_PORT = 6653
LINK_BANDWIDTH_MBPS = 10


def build_network(controller_ip, controller_port):
    net = Mininet(controller=None, switch=OVSKernelSwitch, link=TCLink, autoSetMacs=True)

    info(
        "*** Adding controller c0 at %s:%s\n"
        % (controller_ip, controller_port)
    )
    net.addController(
        "c0",
        controller=RemoteController,
        ip=controller_ip,
        port=controller_port,
    )

    info("*** Adding switches with fixed DPIDs\n")
    s1 = net.addSwitch("s1", dpid="0000000000000001", protocols="OpenFlow13")
    s2 = net.addSwitch("s2", dpid="0000000000000002", protocols="OpenFlow13")

    info("*** Adding hosts with Mininet default-style IPs\n")
    h1 = net.addHost("h1", ip="10.0.0.1/8")
    h2 = net.addHost("h2", ip="10.0.0.2/8")
    h3 = net.addHost("h3", ip="10.0.0.3/8")
    h4 = net.addHost("h4", ip="10.0.0.4/8")

    info("*** Adding 10 Mbps links with fixed switch ports\n")
    net.addLink(h1, s1, port2=1, bw=LINK_BANDWIDTH_MBPS)
    net.addLink(h2, s1, port2=2, bw=LINK_BANDWIDTH_MBPS)
    net.addLink(s1, s2, port1=3, port2=3, bw=LINK_BANDWIDTH_MBPS)
    net.addLink(h3, s2, port2=1, bw=LINK_BANDWIDTH_MBPS)
    net.addLink(h4, s2, port2=2, bw=LINK_BANDWIDTH_MBPS)
    return net


def print_topology_map():
    info("*** Topology map\n")
    info("    s1-eth1 <-> h1\n")
    info("    s1-eth2 <-> h2\n")
    info("    s1-eth3 <-> s2-eth3\n")
    info("    s2-eth1 <-> h3\n")
    info("    s2-eth2 <-> h4\n")


def parse_args():
    parser = argparse.ArgumentParser(description="Launch the fixed 2-switch, 4-host topology.")
    parser.add_argument(
        "--controller-ip",
        default=DEFAULT_CONTROLLER_IP,
        help="Remote controller IP address (default: 127.0.0.1).",
    )
    parser.add_argument(
        "--controller-port",
        type=int,
        default=DEFAULT_CONTROLLER_PORT,
        help="Remote controller TCP port (default: 6653).",
    )
    parser.add_argument(
        "--pingall",
        action="store_true",
        help="Run pingall immediately after the network starts.",
    )
    parser.add_argument(
        "--no-cli",
        action="store_true",
        help="Start the topology and exit immediately after optional checks.",
    )
    return parser.parse_args()


def main():
    args = parse_args()
    setLogLevel("info")
    net = build_network(args.controller_ip, args.controller_port)
    try:
        info("*** Starting network\n")
        net.start()
        print_topology_map()
        if args.pingall:
            info("*** Running pingall\n")
            net.pingAll()
        if not args.no_cli:
            info("*** Starting Mininet CLI\n")
            CLI(net)
    finally:
        info("*** Stopping network\n")
        net.stop()


if __name__ == "__main__":
    main()
