# AWS IoT Edge Gateway: from a bare MQTT sensor to a Greengrass edge controller

![Arduino](https://img.shields.io/badge/Arduino-C%2B%2B-00979D?logo=arduino&logoColor=white)
![Python](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)
![MQTT](https://img.shields.io/badge/MQTT-660066?logo=mqtt&logoColor=white)
![AWS IoT Core](https://img.shields.io/badge/AWS-IoT%20Core-FF9900?logo=amazonaws&logoColor=white)
![AWS IoT Greengrass](https://img.shields.io/badge/AWS-IoT%20Greengrass%20v2-FF9900?logo=amazonaws&logoColor=white)
![Raspberry Pi](https://img.shields.io/badge/Raspberry%20Pi-A22846?logo=raspberrypi&logoColor=white)

An end-to-end IoT system built over four iterations: a microcontroller that talks plain MQTT, then
authenticates to AWS IoT Core with a hardware-protected key, then reaches the cloud through a Raspberry Pi
gateway, and finally runs control logic **at the edge** so commands are handled locally instead of in the cloud.

> Built for the *Software Architecture for IoT* course at Åbo Akademi University (autumn 2024) by a team of three.

<p align="center">
  <img src="docs/images/hardware-mkr-wifi-1010.jpg" width="420" alt="Arduino MKR WiFi 1010 with an MCP9700 temperature sensor on a breadboard">
</p>

## At a glance

| | |
|---|---|
| **Problem** | Connect constrained devices to the cloud securely, and keep working through a local gateway |
| **Devices** | Arduino MKR WiFi 1010 (on-board ECCX08 crypto chip, MCP9700 sensor) · Raspberry Pi (Greengrass core) · simulated Python device |
| **Protocols & security** | MQTT 3.1.1, QoS 0/1, topic wildcards · TLS with authentication in both directions (X.509) · key generated on-chip from a CSR |
| **Cloud** | AWS IoT Core (Things, certificates, policies) · AWS IoT Greengrass v2 (cloud discovery, client-device auth, MQTT bridge, custom components) |
| **Languages** | C++ (Arduino) · Python (AWS IoT Device SDK v2, Greengrass IPC) · JSON (component recipe, topic-routing config) |
| **Measured** | TLS + MQTT connection to the gateway: **0.85–2.24 s** vs. ICMP ping 26 ms–1.7 s on the same Wi-Fi |

## Final architecture (lab 4)

A cloud operator sends `on`/`off`. A custom Greengrass component on the Raspberry Pi intercepts it, forwards it
to the local device, collects the device's acknowledgement and publishes the new state back to the cloud.
The decision logic runs at the edge, and the device never talks to the internet directly.

```mermaid
flowchart LR
    subgraph Cloud["AWS cloud"]
        OP["Operator<br/>(MQTT test client)"]
        CORE["AWS IoT Core<br/>MQTT broker"]
    end
    subgraph Edge["Raspberry Pi: Greengrass v2 core"]
        BR["MQTT bridge<br/>(topic mapping)"]
        PS["Local pub/sub (IPC)"]
        CMP["Custom component<br/>hello_world_subscriber.py"]
        LB["Local MQTT broker<br/>+ client-device auth"]
    end
    DEV["Client device<br/>basic_discovery.py"]

    OP -- "system/change_status" --> CORE
    CORE --> BR --> PS --> CMP
    CMP -- "thing/set_status" --> PS --> BR --> LB -- "mutual TLS" --> DEV
    DEV -- "thing/status" --> LB --> BR --> PS --> CMP
    CMP -- "system/status" --> PS --> BR --> CORE --> OP
```

## How it was built, lab by lab

| # | Iteration | What I built / learned | Code |
|---|---|---|---|
| 1 | **Plain MQTT device** | Wired the sensor, wrote firmware that handles `ON`/`OFF`/`TEMP` commands from a public broker and replies with temperature readings | [lab1-mqtt-arduino](lab1-mqtt-arduino/) |
| 2 | **Secure cloud connection** | The on-board ECCX08 crypto chip generates the private key, which never leaves it. Registered the device's CSR with AWS IoT Core, attached an IoT policy, connected over TLS on port 8883 with certificates on both sides | [lab2-aws-iot-mutual-tls](lab2-aws-iot-mutual-tls/) |
| 3 | **Gateway pattern** | Provisioned a Raspberry Pi as a Greengrass v2 core, used cloud discovery so devices find their gateway, measured connection overhead, and tested a device whose certificate was revoked | [lab3-greengrass-gateway](lab3-greengrass-gateway/) |
| 4 | **Edge computing** | Wrote and deployed a Greengrass component (recipe + Python artifact) that routes commands between the cloud and local devices through a 6-rule MQTT bridge | [lab4-edge-computing](lab4-edge-computing/) |

## Engineering findings

- **Secure connections cost round-trips.** Opening a TLS + MQTT session to the gateway took 0.85–2.24 s,
  mostly handshake and authentication, not network delay. In production that argues for long-lived sessions
  and keep-alives over reconnecting for every message.
- **A revoked certificate was not enough.** A test device ("Snoopy") whose certificate we deactivated in the
  cloud could *still* connect through the gateway and publish/subscribe. We flagged this as a security gap.
  The gateway most likely kept accepting a credential it had cached, which means revocation has to be
  propagated to and enforced at the edge, not only in the cloud console.
- **Click-ops does not scale.** Setting up a Thing, certificate, policy and deployment took many manual steps in
  the AWS Console. For a fleet of thousands I would script it with the AWS CLI / CloudFormation, use fleet
  provisioning by claim, and group devices into Thing Groups for policies and deployments.
- **Routing is configuration.** All cloud ↔ edge ↔ device message flow lives in one declarative file
  ([mqtt-bridge-config.json](lab4-edge-computing/greengrass-component/mqtt-bridge-config.json)), so changing
  the routing requires no change to firmware or component code.

## What I'd add for production

- Infrastructure as code for Things, policies and Greengrass deployments (CloudFormation or CDK)
- Policies scoped per device with `${iot:Connection.Thing.ThingName}` instead of shared wildcard policies
- Certificate rotation and revocation checks on the gateway; AWS IoT Device Defender audits
- Device Shadow for desired/reported state, instead of hand-rolled `set_status` / `status` topics
- Structured JSON payloads with a schema, plus an offline message queue on the gateway

## Repository layout

```
lab1-mqtt-arduino/          Arduino firmware: MQTT command/response over Wi-Fi
lab2-aws-iot-mutual-tls/    Arduino firmware: AWS IoT Core over TLS with the ECC crypto chip
lab3-greengrass-gateway/    Python client that measures connection latency to the gateway
lab4-edge-computing/
  greengrass-component/     Component recipe, Python artifact, MQTT bridge config
  client-device/            Simulated device that acts on status commands
docs/images/                Hardware photo, diagrams, logs
```

Each lab folder has its own README with setup steps and results.

## Team and credits

Abhinandan Roul · Ha Nguyen · **Thanh Phuc Tran**

Starter code: the lab 1 sketch is based on course material by Sudeep Kanur (MIT), the lab 2 sketch on the
Arduino *AWS IoT WiFi* example (public domain), and the Python clients on
[aws-iot-device-sdk-python-v2](https://github.com/aws/aws-iot-device-sdk-python-v2) samples (Apache-2.0).
Their license headers are kept in the files.
