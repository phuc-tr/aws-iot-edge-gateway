# Lab 1: MQTT on an Arduino

In this lab we made an Arduino with a temperature sensor that we can control over MQTT through a public broker.

## Setup

- Arduino MKR WiFi 1010
- MCP9700 temperature sensor, with Vcc to 3.3 V, the output to A0 and GND to ground
- The public HiveMQ broker at `broker.hivemq.com:1883`
- The `WiFiNINA` and `ArduinoMqttClient` libraries

![Command flow](../docs/images/lab1-command-flow.png)

## What the code does

The board subscribes to `saiot/<group>/command` and replies on `saiot/<group>/response`.

| Command | What happens |
|---|---|
| `ON` | The onboard LED turns on |
| `OFF` | The onboard LED turns off |
| `TEMP` | The board takes 10 readings 100 ms apart, averages them, converts the value to °C and publishes it |
| Anything else | Nothing |

The starter code sent the temperature every second. We changed it so it only sends the temperature when it gets
the `TEMP` command, which means less traffic and less power used.

## Trying it

```bash
# Terminal 1: watch the responses
mosquitto_sub -h broker.hivemq.com -t "saiot/Group-I-Turku/response"

# Terminal 2: send commands
mosquitto_pub -h broker.hivemq.com -t "saiot/Group-I-Turku/command" -m "TEMP"
mosquitto_pub -h broker.hivemq.com -t "saiot/Group-I-Turku/command" -m "ON"
```

Before uploading the sketch, copy `arduino_secrets.example.h` to `arduino_secrets.h` and put in your Wi-Fi name and password.

## What we noticed

- The messages we received had QoS 0 and retain set to false. So the broker sends each message at most once and
  doesn't keep it, and a client that subscribes later won't see older readings.
- The public broker has no login, so anyone who knows the topic could send `OFF` to our board. We fixed that in lab 2.
