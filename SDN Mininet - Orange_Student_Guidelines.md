**SDN Mininet based Simulation Project – Orange Problem** 

**Goal:** 

The goal of this assignment is to implement an SDN-based solution using **Mininet and  OpenFlow controller (Ryu/POX)** that demonstrates: 

• Controller–switch interaction 

• Flow rule design (match–action) 

• Network behavior observation 

**This project must be done individually, not in a group.**  

**Every project must include:** 

• Use Mininet for topology and use Ryu or POX controller 

• Implement explicit flow rules (OpenFlow) 

• Controller Logic must handle packet\_in events and match+action logic.  • Functional behavior must be clearly demonstrated (Using tools \- Wireshark, iperf etc).  

For Testing & Validation:  

• Demonstrate **working behavior clearly** 

• Show **at least 2 test scenarios**, e.g.: 

o Allowed vs blocked 

o Normal vs failure 

• Include **basic validation (or regression if applicable)** 

**Final Deliverable**  

**Students must submit:** 

Final demo code should be shared in GitHub repo with complete documentation.  

1\. **Working Demonstration** 

o Live demo in Mininet 

o Functional correctness 

2\. **Source Code on GitHub repo (final demo code), make it public** o Clean and modular 

o Proper comments 

3\. **README Documentation on GitHub repo** 

o Problem statement 

o Setup/Execution steps 

o Expected output 

4\. **Proof of Execution (can be added in ReadMe on student’s GitHub repo)** o Screenshots / logs (using Wireshark or other applicable tools): 

▪ Flow tables  
▪ Ping/iperf results 

All references must be mentioned clearly and cited.  

**Evaluation Criteria**

| Component  1\. Problem   Understanding &  Setup  2\. SDN Logic & Flow  Rule   Implementation  3\. Functional   Correctness (Demo)  4\. Performance   Observation &   Analysis  5\. Explanation, Viva  & Validation  Total  | Evaluation Criteria  | Marks  4  6  6  5  4  25 |
| ----- | ----- | :---: |
|  | Clear explanation of the problem and objective.  Correct Mininet topology creation. Proper controller  setup (Ryu/POX). Justification of topology and design  choice. |  |
|  | Correct handling of packet\_in events. Proper match– action rule design. Correct installation of flow rules  (priority, timeouts where applicable). Logical  correctness of controller behavior. |  |
|  | Project demonstrates intended functionality: •  Forwarding (Learning Switch) • Blocking/Filtering  (Firewall/Access Control) • Monitoring/Logging •  Routing/QoS behavior Clear working demo in Mininet. |  |
|  | Measurement and interpretation of basic metrics: •  Latency (ping) • Throughput (iperf) • Flow table  changes • Packet counts/statistics Clear explanation  of observed behavior. |  |
|  | Understanding of SDN concepts and implementation.  Ability to explain logic and results. Includes  **validation checks/regression testing (where  applicable)**. Ability to answer questions clearly. |  |
|  |  |  |

