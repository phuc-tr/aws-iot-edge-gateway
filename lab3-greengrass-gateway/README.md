# Lab 3: Greengrass gateway

A Raspberry Pi running AWS IoT Greengrass v2 acts as a gateway. Devices connect to the Pi locally, and the Pi
forwards their messages to AWS IoT Core.

## Setup

1. We installed Java and Python on the Raspberry Pi and ran the Greengrass v2 installer. The installer
   creates the core device, a thing group and the policies it needs.
2. A thing called `simthing_Group-I-Turku` was created with its certificate and keys, and a laptop acted as that device.
3. The device was linked to the core, and the client device auth, local MQTT broker and MQTT bridge components
   were deployed to it.
4. The laptop uses cloud discovery to get the address of the gateway, then connects to the Pi.

## Discovery and connection

```mermaid
sequenceDiagram
    participant T as Device (laptop)
    participant C as AWS IoT Core
    participant G as Greengrass core (Raspberry Pi)

    Note over T,C: Discovery
    T->>C: Discovery request over HTTPS with mutual TLS
    C->>C: Check the device certificate and policy
    C-->>T: Gateway IP and port, and the Greengrass group CA

    Note over T,G: Local connection
    T->>G: MQTT connect over TLS on port 8883
    G->>G: Client device auth checks the certificate and policy
    G-->>T: Connection accepted

    Note over T,C: Data
    T->>G: Publish to saiot/Group-I-Turku/publish
    G->>C: MQTT bridge forwards the message to AWS IoT Core
```

## Measuring connection time

[pubsub_latency.py](pubsub_latency.py) is the `pubsub` sample from the AWS SDK with a timer around the connect call:

```python
start_time = time.perf_counter()
connect_future = mqtt_connection.connect()
connect_future.result()
connection_latency = time.perf_counter() - start_time
print(f"Connected! Connection latency: {connection_latency:.6f} seconds")
```

| Run | Time to connect |
|---|---|
| 1 | 2.24 s |
| 2 | 0.85 s |
| 3 | 1.30 s |
| Ping to the gateway | 26 ms to 1.7 s |

Connecting takes much longer than a ping because of the TLS handshake, the certificate checks and setting up the
MQTT session. The shared Wi-Fi was also quite unstable, as the ping times show. So a device should connect once
and keep the connection open.

## Device with a deactivated certificate

We made a third device called Snoopy and deactivated its certificate in AWS IoT Core. Connected through the
gateway, it could still publish and receive messages. Most likely the gateway kept trusting the certificate it had already
accepted. In a real system it would be important to know how long a revoked certificate keeps working at the gateway.

## Running it

Copy `pubsub_latency.py` into the `samples/` folder of
[aws-iot-device-sdk-python-v2](https://github.com/aws/aws-iot-device-sdk-python-v2), since it uses
`utils/command_line_utils.py` from there. Then run:

```bash
python3 pubsub_latency.py --endpoint <your-ats-endpoint> --ca_file root_ca.pem \
  --cert device.pem.crt --key device-private.pem.key \
  --client_id simthing_Group-I-Turku --topic 'saiot/Group-I-Turku/publish'
```
