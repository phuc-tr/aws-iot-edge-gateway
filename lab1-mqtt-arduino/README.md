# Lab 1: MQTT on an Arduino

An Arduino with a temperature sensor that can be controlled over MQTT through a public broker.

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

The starter code sent the temperature every second. It was changed to only send the temperature after a `TEMP`
command, which means less traffic and less power used.

## Trying it

```bash
# Terminal 1: watch the responses
mosquitto_sub -h broker.hivemq.com -t "saiot/Group-I-Turku/response"

# Terminal 2: send commands
mosquitto_pub -h broker.hivemq.com -t "saiot/Group-I-Turku/command" -m "TEMP"
mosquitto_pub -h broker.hivemq.com -t "saiot/Group-I-Turku/command" -m "ON"
```

Before uploading the sketch, copy `arduino_secrets.example.h` to `arduino_secrets.h` and put in your Wi-Fi name and password.

## Notes

- Received messages had QoS 0 and retain set to false. The broker sends each message at most once and doesn't keep
  it, so a client that subscribes later won't see older readings.
- The public broker has no login, so anyone who knows the topic could send `OFF` to the board. Lab 2 fixes that.
