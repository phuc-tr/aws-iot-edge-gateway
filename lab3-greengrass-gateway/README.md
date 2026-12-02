# Lab 3: Greengrass gateway, cloud discovery and connection latency

**Goal:** devices should not connect to the cloud directly. They connect to a nearby **gateway** (a Raspberry Pi
running AWS IoT Greengrass v2), which bridges selected topics to AWS IoT Core.

## Setup

1. Installed Java and Python on the Raspberry Pi and ran the Greengrass v2 installer with automatic provisioning.
   It created the core device, a Thing Group and the IoT/IAM policies.
2. Created a client Thing (`simthing_Group-I-Turku`) with its certificate and keys on a laptop.
3. Associated the client device with the core and deployed the **client device auth**, local **MQTT broker** and
   **MQTT bridge** components.
4. The laptop client used **cloud discovery** to ask AWS where its gateway is, then connected to the Pi locally.

## Discovery and connection

```mermaid
sequenceDiagram
    participant T as Client device
    participant C as AWS IoT Core
    participant G as Greengrass core (Raspberry Pi)

    Note over T,C: Discovery
    T->>C: HTTPS discovery request (mutual TLS)
    C->>C: Validate device certificate and policy
    C-->>T: Core IP/port + Greengrass group CA

    Note over T,G: Local connection
    T->>G: MQTT CONNECT over TLS (port 8883)
    G->>G: Client device auth checks the cert and local policy
    G-->>T: CONNACK

    Note over T,C: Data
    T->>G: Publish saiot/Group-I-Turku/publish
    G->>C: MQTT bridge forwards LocalMqtt to IotCore
```

## Measuring connection latency

[pubsub_latency.py](pubsub_latency.py) is the SDK `pubsub` sample with timing around the connect call:

```python
start_time = time.perf_counter()
connect_future = mqtt_connection.connect()
connect_future.result()
connection_latency = time.perf_counter() - start_time
print(f"Connected! Connection latency: {connection_latency:.6f} seconds")
```

| Run | Connection set-up time |
|---|---|
| 1 | 2.24 s |
| 2 | 0.85 s |
| 3 | 1.30 s |
| ICMP ping to the gateway | 26 ms – 1.7 s (noisy shared Wi-Fi) |

**Takeaway:** connecting costs far more than one network round-trip because of the TLS handshake, certificate
checks and MQTT session set-up. Devices should keep a long-lived connection instead of reconnecting for every reading.

## Security test: device with a revoked certificate

We created a third device ("Snoopy"), **deactivated its certificate** in AWS IoT Core and tried to use it
through the gateway. **It still connected, published and received messages.**

We expected it to be rejected. The likely cause is that the gateway kept trusting credentials it had already
accepted and cached, so revoking in the cloud did not take effect at the edge right away. The lesson for a real
deployment: check how quickly revocation reaches the gateways, and make the edge re-validate certificates.

## Running

Put `pubsub_latency.py` in the `samples/` folder of
[aws-iot-device-sdk-python-v2](https://github.com/aws/aws-iot-device-sdk-python-v2), which provides
`utils/command_line_utils.py`, then:

```bash
python3 pubsub_latency.py --endpoint <your-ats-endpoint> --ca_file root_ca.pem \
  --cert device.pem.crt --key device-private.pem.key \
  --client_id simthing_Group-I-Turku --topic 'saiot/Group-I-Turku/publish'
```
