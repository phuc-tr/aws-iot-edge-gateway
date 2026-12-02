# Lab 1: MQTT command/response on an Arduino

**Goal:** turn a microcontroller with a temperature sensor into a device that can be controlled remotely through a public MQTT broker.

## Setup

- **Board:** Arduino MKR WiFi 1010
- **Sensor:** MCP9700 analog temperature sensor (Vcc → 3.3 V, Vout → A0, GND)
- **Broker:** public `broker.hivemq.com:1883` (plain MQTT, no TLS; that comes in lab 2)
- **Libraries:** `WiFiNINA`, `ArduinoMqttClient`

![Command flow](../docs/images/lab1-command-flow.png)

## Behaviour

The device subscribes to `saiot/<group>/command` and replies on `saiot/<group>/response`:

| Command | Action |
|---|---|
| `ON` | turns the onboard LED on |
| `OFF` | turns the onboard LED off |
| `TEMP` | reads the sensor (average of 10 samples, 100 ms apart), converts the ADC value to °C and publishes it |
| anything else | ignored, no response |

The original sketch published the temperature every second. We changed it to publish **only when asked**,
which cuts network traffic and power use, the usual trade-off for battery-powered devices.

## Try it

```bash
# Terminal 1: watch responses
mosquitto_sub -h broker.hivemq.com -t "saiot/Group-I-Turku/response"

# Terminal 2: send commands
mosquitto_pub -h broker.hivemq.com -t "saiot/Group-I-Turku/command" -m "TEMP"
mosquitto_pub -h broker.hivemq.com -t "saiot/Group-I-Turku/command" -m "ON"
```

Before uploading, copy `arduino_secrets.example.h` to `arduino_secrets.h` and fill in your Wi-Fi credentials.

## Observations

- Received messages had **QoS 0** (at most once, no acknowledgement) and **retain = false**, so a subscriber
  that connects later misses earlier readings. That is fine for a live sensor value, but not for state the
  device needs on boot.
- A public broker with no authentication means *anyone* can send `OFF` to this device. That is the
  motivation for lab 2.
