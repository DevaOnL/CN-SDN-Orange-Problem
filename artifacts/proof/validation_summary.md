# Validation Summary

## Assignment Fit

This project satisfies the Orange problem expectations:

- collects OpenFlow port byte counters
- estimates bandwidth and utilization
- displays utilization live in the controller output
- updates periodically every `1` second
- handles `packet_in` events
- installs explicit OpenFlow match/action rules
- demonstrates two scenarios:
  - idle / low-utilization behavior
  - loaded behavior with `iperf3`

## Proof Artifacts

- Ping proof: `artifacts/proof/pingall_result.txt`
- Iperf proof: `artifacts/proof/iperf_loaded.txt`
- Flow-table proof:
  - `artifacts/proof/flow_dump_s1.txt`
  - `artifacts/proof/flow_dump_s2.txt`
- Capture proof: `captures/loaded_trunk.pcapng`
- Plot proof:
  - `artifacts/plots/idle_utilization.png`
  - `artifacts/plots/loaded_utilization.png`
- Logged raw measurements:
  - `artifacts/logs/loaded_port_stats.csv`
  - `artifacts/logs/loaded_flow_stats.csv`

## Verified Results

- `pingall` succeeded with `0% dropped (12/12 received)`
- Loaded `iperf3` traffic from `h1` to `h3` achieved:
  - sender: `10.2 Mbits/sec`
  - receiver: `9.53 Mbits/sec`
- Packet capture was saved successfully to `captures/loaded_trunk.pcapng`
- The capture file size is about `21 MB`
- Learned `priority=1` rules appeared on both `s1` and `s2`
- Flow statistics for the `h1 <-> h3` path reached about `24,300,492` bytes on both switches

## Utilization Interpretation

The measured loaded path is:

```text
h1 -> s1-eth1 -> s1-eth3 -> s2-eth3 -> s2-eth1 -> h3
```

Peak utilization observed from `loaded_port_stats.csv`:

- `s1-eth1 -> h1`: `max_rx = 99.19%`
- `s1-eth3 -> s2`: `max_tx = 99.19%`
- `s2-eth3 -> s1`: `max_rx = 99.11%`
- `s2-eth1 -> h3`: `max_tx = 99.11%`
- `s1-eth2 -> h2` and `s2-eth2 -> h4` remained near idle
