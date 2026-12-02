# AWS IoT Edge Gateway

![Arduino](https://img.shields.io/badge/Arduino-C%2B%2B-00979D?logo=arduino&logoColor=white)
![Python](https://img.shields.io/badge/Python-3-3776AB?logo=python&logoColor=white)
![MQTT](https://img.shields.io/badge/MQTT-660066?logo=mqtt&logoColor=white)
![AWS IoT Core](https://img.shields.io/badge/AWS-IoT%20Core-FF9900?logo=amazonaws&logoColor=white)
![AWS IoT Greengrass](https://img.shields.io/badge/AWS-IoT%20Greengrass%20v2-FF9900?logo=amazonaws&logoColor=white)
![Raspberry Pi](https://img.shields.io/badge/Raspberry%20Pi-A22846?logo=raspberrypi&logoColor=white)

This repo has the four labs we did in the Software Architecture for IoT course at Åbo Akademi University in
autumn 2024. I worked on them in a team of three with Abhinandan Roul and Ha Nguyen.

The labs build on each other. We started with an Arduino that sends temperature readings over MQTT to a public
broker. Then we connected the same board to AWS IoT Core with certificates and mutual TLS. After that we set up a
Raspberry Pi as an AWS IoT Greengrass gateway that devices connect to locally. In the last lab we wrote a
Greengrass component that runs on the Pi and passes commands between AWS and a local device.

<p align="center">
  <img src="docs/images/hardware-mkr-wifi-1010.jpg" width="420" alt="Arduino MKR WiFi 1010 with an MCP9700 temperature sensor on a breadboard">
</p>

## What we used

- Arduino MKR WiFi 1010 with an MCP9700 temperature sensor, and a Raspberry Pi as the gateway
- C++ for the Arduino and Python for the gateway and the simulated device
- MQTT, with the HiveMQ public broker and the Mosquitto command line tools
- AWS IoT Core: things, certificates, policies and the MQTT test client
- AWS IoT Greengrass v2: cloud discovery, client device auth, the MQTT bridge and custom components
- AWS IoT Device SDK v2 for Python

## How the final setup works

In lab 4 we send `on` or `off` from the AWS IoT console. Our component on the Raspberry Pi picks up the message
and forwards it to the device. The device changes its status and replies, and the component sends the new status
back to AWS so we can see it in the console.

```mermaid
flowchart LR
    subgraph Cloud["AWS"]
        OP["MQTT test client"]
        CORE["AWS IoT Core"]
    end
    subgraph Edge["Raspberry Pi with Greengrass v2"]
        BR["MQTT bridge"]
        PS["Local pub/sub"]
        CMP["Our component<br/>hello_world_subscriber.py"]
        LB["Local MQTT broker"]
    end
    DEV["Device<br/>basic_discovery.py"]

    OP -- "system/change_status" --> CORE
    CORE --> BR --> PS --> CMP
    CMP -- "thing/set_status" --> PS --> BR --> LB --> DEV
    DEV -- "thing/status" --> LB --> BR --> PS --> CMP
    CMP -- "system/status" --> PS --> BR --> CORE --> OP
```

## The labs

| Lab | What we did |
|---|---|
| [Lab 1](lab1-mqtt-arduino/) | Wired up the sensor and wrote Arduino code that turns the LED on and off and sends the temperature when it gets a command over MQTT |
| [Lab 2](lab2-aws-iot-mutual-tls/) | Used the crypto chip on the board to create a key and a CSR, registered the board in AWS IoT Core and connected to it over mutual TLS |
| [Lab 3](lab3-greengrass-gateway/) | Set up the Raspberry Pi as a Greengrass gateway, connected a device to it through cloud discovery, measured how long connecting takes and tested a device with a deactivated certificate |
| [Lab 4](lab4-edge-computing/) | Wrote and deployed a Greengrass component that forwards commands and status messages between AWS and the device |

## Things we found

- Connecting to the gateway took between 0.85 and 2.24 seconds in our three runs. Ping to the Pi on the same
  Wi-Fi ranged from 26 ms to 1.7 s. Most of the connection time goes into the TLS handshake and setting up the
  MQTT session, so a device should keep its connection open and reuse it.
- We deactivated the certificate of a test device we called Snoopy, and it could still connect to the gateway and
  send messages. We think the gateway kept trusting the certificate it had already accepted. Revoking a device in
  AWS should also stop it at the gateway, so this is something we would look into further.
- Setting everything up in the AWS console took a lot of clicking. For many devices we would script it with the
  AWS CLI or CloudFormation and use fleet provisioning.
- All the message routing is in one file, [mqtt-bridge-config.json](lab4-edge-computing/greengrass-component/mqtt-bridge-config.json),
  so we could change where messages go without touching the device or component code.

## What we would add next

- CloudFormation or CDK templates for the things, policies and deployments
- Separate policies for each device using `${iot:Connection.Thing.ThingName}`
- Certificate rotation, and revocation checks on the gateway
- Device Shadow to keep track of the device state

## Repo layout

```
lab1-mqtt-arduino/          Arduino code for MQTT commands over Wi-Fi
lab2-aws-iot-mutual-tls/    Arduino code for connecting to AWS IoT Core with mutual TLS
lab3-greengrass-gateway/    Python client that measures connection time to the gateway
lab4-edge-computing/
  greengrass-component/     Component recipe, Python code and MQTT bridge config
  client-device/            Simulated device that reacts to status commands
docs/images/                Photo, diagram and logs
```

Each lab folder has its own README with more details.

## Team and credits

Abhinandan Roul · Ha Nguyen · Thanh Phuc Tran

The lab 1 sketch is based on course material by Sudeep Kanur (MIT). The lab 2 sketch is based on the Arduino
AWS IoT WiFi example (public domain), and the Python clients are based on the
[aws-iot-device-sdk-python-v2](https://github.com/aws/aws-iot-device-sdk-python-v2) samples (Apache-2.0).
Their license headers are kept in the files.
