# Network Utilization Monitor

Measure and display bandwidth utilization across an SDN network using `Mininet + Ryu + OpenFlow 1.3`.

This repository is tailored for `CachyOS` and avoids Ubuntu-specific setup commands from the handout.

## Problem Statement

This project targets the **SDN Mininet based Simulation Project - Orange Problem**. The assignment asks for an SDN-based solution using `Mininet` and an `OpenFlow controller (Ryu or POX)` that clearly demonstrates:

- controller-switch interaction
- explicit OpenFlow flow-rule design using match/action logic
- observable network behavior under test scenarios

The project brief also expects:

- `packet_in` handling in the controller
- at least `2` test scenarios
- proof of execution using tools such as `iperf`, `Wireshark`, or similar
- a documented GitHub repository with setup steps, expected output, and observed results

## Why This Solution Fits The Orange Problem

- `Mininet` is used to build and run the topology.
- `Ryu` is used as the OpenFlow controller.
- The controller handles `packet_in` events and installs explicit `priority=1` forwarding rules after learning MAC locations.
- The network behavior is observed through `pingall`, `iperf3`, `ovs-ofctl dump-flows`, controller console output, and CSV logs.
- The two requested scenarios are covered by:
  - `Scenario A`: idle / near-zero utilization after ARP settles
  - `Scenario B`: loaded utilization during `iperf3` traffic
- Basic validation is supported by repeatable cleanup, environment checks, connectivity tests, and artifact generation scripts.

## What This Project Does

- Uses a fixed `2-switch, 4-host` topology:
  - `h1, h2 -> s1`
  - `h3, h4 -> s2`
  - `s1 <-> s2` trunk
- Implements a `learning switch` in the Ryu controller to satisfy:
  - `packet_in` handling
  - explicit match/action flow-rule installation
- Polls switch `port stats` and `flow stats` every `1 second`
- Computes per-port utilization using byte-counter deltas
- Displays live `RX` and `TX` utilization in the controller console
- Writes proof-of-execution artifacts for screenshots, plots, and analysis

## Repository Layout

```text
controller/network_utilization_controller.py
topology/network_utilization_topology.py
scripts/check_env.sh
scripts/reset_mininet.sh
scripts/plot_utilization.py
artifacts/logs/
artifacts/plots/
captures/
```

## Fixed Topology

```text
h1 --- s1 --- s2 --- h3
       |       |
       h2      h4
```

Port mapping:

- `s1-eth1 <-> h1`
- `s1-eth2 <-> h2`
- `s1-eth3 <-> s2-eth3`
- `s2-eth1 <-> h3`
- `s2-eth2 <-> h4`

All links use `TCLink` with `bw=10`, so the utilization denominator is:

```text
10 Mbps = 10,000,000 bps
```

## Utilization Formula

The controller computes utilization from port counters:

```text
delta_rx_bytes = current_rx_bytes - previous_rx_bytes
delta_tx_bytes = current_tx_bytes - previous_tx_bytes
rx_bps = 8 * delta_rx_bytes / delta_t
tx_bps = 8 * delta_tx_bytes / delta_t
rx_util_pct = rx_bps / 10,000,000 * 100
tx_util_pct = tx_bps / 10,000,000 * 100
```

The polling interval is `1 second`, so `delta_t` should be very close to `1`.

## CachyOS Setup

### 1. Install system packages

Main repo packages:

```bash
sudo pacman -Syu --needed base-devel git openvswitch iperf iperf3 python python-pip python-matplotlib python-pandas
```

AUR packages:

```bash
paru -S --needed mininet
```

Notes:

- `openvswitch`, `iperf`, and `iperf3` are available in the main CachyOS/Arch repos.
- `mininet` is available through AUR on this machine.
- `python-ryu` currently fails to build on this `Python 3.14 + setuptools 82` stack, so this repository uses a project-local compatible Ryu install instead.

### 2. Install the controller runtime in a project-local virtual environment

```bash
./scripts/setup_controller_env.sh
```

This creates `.venv-ryu/` and installs:

- a patched `Ryu 4.34`
- its Python dependencies
- a working `ryu-manager` inside the virtual environment

Why this exists:

- the packaged `python-ryu` build currently breaks on newer Python packaging APIs
- the script applies a minimal compatibility patch only to Ryu's packaging and WebSocket import path
- the SDN controller logic in this project still runs as a normal Ryu application
### 3. Start Open vSwitch

The Arch package file list includes these systemd units:

- `ovsdb-server.service`
- `ovs-vswitchd.service`

Start them with:

```bash
sudo systemctl enable --now ovs-vswitchd.service
```

Why this command:

- `ovs-vswitchd.service` is the unit that is enable-able on this system
- it `Requires=ovsdb-server.service`, so starting it also starts the database server

### 4. Verify tools

```bash
./scripts/check_env.sh
```

You should see `FOUND` for:

- `mn`
- `ovs-vsctl`
- `ovs-ofctl`
- `iperf3`
- `tshark`

The controller manager itself will live at:

```bash
.venv-ryu/bin/ryu-manager
```
### 5. Reset stale Mininet state before each fresh run

```bash
./scripts/reset_mininet.sh
```

Important:

- run cleanup before starting the controller
- Mininet cleanup kills `ryu-manager`, so if you run cleanup after the controller is up, the switches will fail to connect

## Running the Project

Use separate terminals.

### Terminal 1: Reset stale Mininet state first

```bash
cd /path/to/CN_SDN_Orange_Problem
./scripts/reset_mininet.sh
```

### Terminal 2: Start the controller

```bash
cd /path/to/CN_SDN_Orange_Problem
./scripts/run_controller.sh
```

The controller will create:

- `artifacts/logs/port_stats.csv`
- `artifacts/logs/flow_stats.csv`

### Terminal 3: Start the topology

```bash
cd /path/to/CN_SDN_Orange_Problem
sudo python3 topology/network_utilization_topology.py
```

Optional one-shot connectivity check:

```bash
sudo python3 topology/network_utilization_topology.py --pingall
```

## Validation Workflow

### 1. Initial connectivity and controller registration

From the Mininet CLI:

```text
mininet> pingall
```

Expected result:

- `0% dropped`
- controller console shows that `s1` and `s2` registered
- `port_stats.csv` and `flow_stats.csv` start filling up

### 2. Scenario A: Idle utilization

Inside Mininet:

```text
mininet> pingall
```

Then leave the network idle for about `10-15 seconds`.

Capture:

- one controller-console screenshot showing near-zero rates after ARP settles
- one idle plot

Generate the plot:

```bash
python3 scripts/plot_utilization.py \
  --input artifacts/logs/port_stats.csv \
  --output artifacts/plots/idle_utilization.png \
  --title "Idle network utilization"
```

### 3. Scenario B: Loaded utilization

For clean per-scenario graphs, restart the controller and topology before the loaded run so the CSV logs begin fresh.

Inside Mininet:

```text
mininet> h3 iperf3 -s -1 &
mininet> h1 iperf3 -c 10.0.0.3 -t 20 -i 1
```

Expected behavior:

- `s1-eth1` shows transmit or receive activity for the `h1` edge
- `s1-eth3` and `s2-eth3` show trunk-link activity
- `s2-eth1` shows activity for the `h3` edge
- `s1-eth2` and `s2-eth2` should stay near zero

Generate the loaded plot:

```bash
python3 scripts/plot_utilization.py \
  --input artifacts/logs/port_stats.csv \
  --output artifacts/plots/loaded_utilization.png \
  --title "Loaded network utilization"
```

### 4. Flow-table proof

From the host shell, while the topology is running:

```bash
sudo ovs-ofctl -O OpenFlow13 dump-flows s1
sudo ovs-ofctl -O OpenFlow13 dump-flows s2
```

Expected proof:

- table-miss rule present
- learned forwarding rules appear after traffic starts
- `flow_stats.csv` contains packet and byte counters for controller analysis

### 5. Packet capture proof

Capture traffic on the inter-switch link:

```bash
sudo tshark -i s1-eth3 -a duration:20 -w captures/loaded_trunk.pcapng
```

This gives you a `.pcapng` artifact that can be opened in Wireshark for screenshots.

If writing directly into the project folder fails on your system, use this safe workaround:

```bash
sudo tshark -i s1-eth3 -a duration:25 -w /tmp/loaded_trunk.pcapng
sudo cp /tmp/loaded_trunk.pcapng captures/loaded_trunk.pcapng
sudo chown "$USER":"$USER" captures/loaded_trunk.pcapng
```

## Verified Results

The implementation has already been validated on this machine with the intended Orange-problem workflow.

## Results At A Glance

| Check | Result | Evidence |
| ----- | ----- | ----- |
| Topology connectivity | `0% dropped (12/12 received)` | `artifacts/proof/pingall_result.txt` |
| Loaded throughput | `10.2 Mbits/sec` sender, `9.53 Mbits/sec` receiver | `artifacts/proof/iperf_loaded.txt` |
| Learned forwarding rules | `priority=1` entries present on `s1` and `s2` | `artifacts/proof/flow_dump_s1.txt`, `artifacts/proof/flow_dump_s2.txt` |
| Packet capture proof | inter-switch traffic captured successfully | `captures/loaded_trunk.pcapng` |
| Idle utilization plot | generated | `artifacts/plots/idle_utilization.png` |
| Loaded utilization plot | generated | `artifacts/plots/loaded_utilization.png` |

Observed results from the successful run:

- `pingall` completed with `0% dropped (12/12 received)`
- `iperf3` from `h1 -> h3` completed successfully with:
  - sender throughput: `10.3 Mbits/sec`
  - receiver throughput: `9.53 Mbits/sec`
- `ovs-ofctl -O OpenFlow13 dump-flows s1` and `s2` both showed learned `priority=1` forwarding rules for the tested traffic path
- `flow_stats.csv` recorded the learned `h1 <-> h3` flows with byte counters reaching about `24,300,492` bytes on both switches

Peak utilization observed from `artifacts/logs/port_stats.csv` during the loaded test:

- `s1-eth1 -> h1`: `max_rx = 99.19%`
- `s1-eth3 -> s2`: `max_tx = 99.19%`
- `s2-eth3 -> s1`: `max_rx = 99.11%`
- `s2-eth1 -> h3`: `max_tx = 99.11%`
- `s1-eth2 -> h2` and `s2-eth2 -> h4` stayed near idle at about `0.30%` or less

These results match the intended forwarding path for the Orange problem:

```text
h1 -> s1-eth1 -> s1-eth3 -> s2-eth3 -> s2-eth1 -> h3
```

Current generated artifacts:

- `artifacts/logs/port_stats.csv`
- `artifacts/logs/flow_stats.csv`
- `artifacts/logs/loaded_port_stats.csv`
- `artifacts/logs/loaded_flow_stats.csv`
- `artifacts/plots/idle_utilization.png`
- `artifacts/plots/loaded_utilization.png`
- `captures/loaded_trunk.pcapng`

## Embedded Plots

### Idle utilization

![Idle utilization plot](artifacts/plots/idle_utilization.png)

### Loaded utilization

![Loaded utilization plot](artifacts/plots/loaded_utilization.png)

## Screenshot Gallery

Save the final screenshots under `artifacts/screenshots/` using these exact filenames so they render correctly on GitHub.

### Mininet connectivity proof

![Mininet pingall result](artifacts/screenshots/mininet_pingall.png)

### Controller idle proof

![Controller idle utilization](artifacts/screenshots/controller_idle.png)

### Controller loaded proof

![Controller loaded utilization](artifacts/screenshots/controller_loaded.png)

### Flow-table proof

![Learned flow tables on s1 and s2](artifacts/screenshots/flow_tables.png)

### Wireshark capture proof

![Wireshark view of loaded trunk capture](artifacts/screenshots/wireshark_loaded_trunk.png)

## Proof Of Execution Artifacts

The repository now contains reusable proof artifacts for the final submission:

- `artifacts/proof/pingall_result.txt`
- `artifacts/proof/iperf_loaded.txt`
- `artifacts/proof/flow_dump_s1.txt`
- `artifacts/proof/flow_dump_s2.txt`
- `artifacts/proof/validation_summary.md`
- `captures/loaded_trunk.pcapng`

These are backed by the generated data files:

- `artifacts/logs/loaded_port_stats.csv`
- `artifacts/logs/loaded_flow_stats.csv`
- `artifacts/plots/idle_utilization.png`
- `artifacts/plots/loaded_utilization.png`

## Output Artifacts

### Live console

The controller prints a table every second with:

- `time`
- `switch`
- `port`
- `peer`
- `rx_bps`
- `tx_bps`
- `rx_util%`
- `tx_util%`

### CSV files

`artifacts/logs/port_stats.csv` columns:

- `timestamp`
- `switch`
- `dpid`
- `port_no`
- `port`
- `peer`
- `rx_bytes`
- `tx_bytes`
- `delta_rx_bytes`
- `delta_tx_bytes`
- `rx_bps`
- `tx_bps`
- `rx_util_pct`
- `tx_util_pct`

`artifacts/logs/flow_stats.csv` columns:

- `timestamp`
- `switch`
- `dpid`
- `table_id`
- `priority`
- `match`
- `packet_count`
- `byte_count`
- `actions`

### Plots

The plot script produces a PNG with two subplots:

- RX utilization vs time
- TX utilization vs time

Each monitored port gets its own line with a label such as:

```text
s1:s1-eth3->s2
```

## Submission Checklist

- Public GitHub repo
- Source code with comments
- README with setup, run, expected output, proof artifacts, and observations
- One controller-output proof item, either screenshot or saved log
- One flow-table proof item for `s1` and `s2`, either screenshot or saved dump
- One `iperf3` proof item, either screenshot or saved log
- One Wireshark or `tshark` proof artifact
- Idle and loaded plots in `artifacts/plots/`

Notes for final submission completeness:

- the SDN implementation itself is correct for the Orange problem
- the idle plot and packet-capture artifact are already present
- the README is already wired for these screenshot files:
  - `artifacts/screenshots/mininet_pingall.png`
  - `artifacts/screenshots/controller_idle.png`
  - `artifacts/screenshots/controller_loaded.png`
  - `artifacts/screenshots/flow_tables.png`
  - `artifacts/screenshots/wireshark_loaded_trunk.png`
- screenshots are supplementary polish on top of the log and capture artifacts already in the repo

## Suggested Viva Talking Points

- Why `port stats` are the primary source for link utilization
- Why `flow stats` are still useful for SDN proof and traffic analysis
- How the learning-switch logic works
- Why a table-miss rule is necessary
- Why the trunk-link utilization should match on both switches within normal measurement variance
- Why the first sample is often near zero or noisy before deltas stabilize

## References

- Mininet Overview: https://mininet.org/overview/
- Mininet Walkthrough: https://mininet.org/walkthrough/
- Ryu Book: https://book.ryu-sdn.org/en/html/
- OpenFlow 1.3 support in Open vSwitch tools: https://man.archlinux.org/man/ovs-ofctl.8.en
- Arch package file list for Open vSwitch services: https://archlinux.org/packages/extra/x86_64/openvswitch/files/
