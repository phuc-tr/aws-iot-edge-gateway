# Lab 3: Greengrass gateway

In this lab we set up a Raspberry Pi as an AWS IoT Greengrass v2 gateway. Devices connect to the Pi locally, and
the Pi forwards their messages to AWS IoT Core.

## Setup

1. We installed Java and Python on the Raspberry Pi and ran the Greengrass v2 installer. It created the core
   device, a thing group and the policies it needs.
2. We created a thing called `simthing_Group-I-Turku` with its certificate and keys, and used a laptop as that device.
3. We linked the device to the core and deployed the client device auth, local MQTT broker and MQTT bridge components.
4. The laptop used cloud discovery to find out the address of the gateway, and then connected to the Pi.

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

Connecting took much longer than a ping because of the TLS handshake, the certificate checks and setting up the
MQTT session. The shared Wi-Fi was also quite unstable, which you can see from the ping times. So a device should
connect once and keep the connection open.

## Testing a device with a deactivated certificate

We made a third device called Snoopy and deactivated its certificate in AWS IoT Core. When we connected it through
the gateway, it could still publish and receive messages. We think the gateway kept trusting the certificate it had
already accepted. In a real system we would want to check how long it takes for a revoked certificate to be
blocked at the gateway.

## Running it

Copy `pubsub_latency.py` into the `samples/` folder of
[aws-iot-device-sdk-python-v2](https://github.com/aws/aws-iot-device-sdk-python-v2), since it uses
`utils/command_line_utils.py` from there. Then run:

```bash
python3 pubsub_latency.py --endpoint <your-ats-endpoint> --ca_file root_ca.pem \
  --cert device.pem.crt --key device-private.pem.key \
  --client_id simthing_Group-I-Turku --topic 'saiot/Group-I-Turku/publish'
```
