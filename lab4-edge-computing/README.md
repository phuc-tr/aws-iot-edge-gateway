# Lab 4: Edge computing with a custom Greengrass component

**Goal:** move control logic from the cloud to the gateway. A cloud command should reach a local device
through code running on the Raspberry Pi, and the device's acknowledgement should come back the same way.

## Message flow

```mermaid
sequenceDiagram
    participant O as Operator (AWS IoT MQTT client)
    participant G as Greengrass component (Raspberry Pi)
    participant D as Client device (simThing)

    O->>G: group-I-Turku/system/change_status  {"message": "on"}
    G->>D: group-I-Turku/thing/set_status
    D->>D: print "Status changed to on!"
    D->>G: group-I-Turku/thing/status
    G->>O: group-I-Turku/system/status
```

## The three pieces

### 1. Topic routing: [`mqtt-bridge-config.json`](greengrass-component/mqtt-bridge-config.json)

The Greengrass MQTT bridge has three message buses: **IotCore** (cloud), **LocalMqtt** (devices) and
**Pubsub** (components on the gateway, via IPC). Six mapping rules connect them so that:

- cloud `change_status` reaches the component (`IotCore → Pubsub`)
- the component's `set_status` reaches the device (`Pubsub → LocalMqtt`)
- the device's replies reach the component, and the component's replies reach the cloud

Because of the `+` wildcards, one rule set works for every device in the group.

### 2. Edge controller: [`hello_world_subscriber.py`](greengrass-component/artifacts/MyHelloWorldSubscriber/1.0.0/hello_world_subscriber.py)

A long-running Greengrass component using `GreengrassCoreIPCClientV2`:

- subscribes to `system/change_status` and forwards each command to `thing/set_status`
- subscribes to `thing/status` and mirrors it to `system/status`, so the cloud sees the confirmed device state
- handles errors per message, so one bad message does not crash the component

It is packaged with a [component recipe](greengrass-component/recipes/MyHelloWorldSubscriber-1.0.0.json) that
declares its IPC permissions and lifecycle (install the SDK, run the script), and deployed locally:

```bash
sudo /greengrass/v2/bin/greengrass-cli deployment create \
  --recipeDir recipes --artifactDir artifacts \
  --merge "MyHelloWorldSubscriber=1.0.0"
sudo tail -f /greengrass/v2/logs/MyHelloWorldSubscriber.log
```

### 3. Client device: [`basic_discovery.py`](client-device/basic_discovery.py)

The SDK discovery sample, extended so that on each `set_status` message it parses the JSON, applies the new
status and publishes an acknowledgement on `thing/status` with QoS 1.

## Result

The component log on the Raspberry Pi shows `on` and `off` commands from the cloud being received and
forwarded to the device within milliseconds:

![Greengrass component log](../docs/images/lab4-greengrass-component-log.png)

The device printed `Status changed to on!` / `Status changed to off!`, and the operator saw the mirrored state
on `group-I-Turku/system/status`.

## Problems we solved

- **A faulty gateway.** The first Raspberry Pi could not install the AWS IoT SDK. After ruling out our own
  configuration, we moved the setup to a replacement device.
- **Missing documentation.** The lab gave only the goal, so we worked out the bridge's three-bus model
  (IotCore / LocalMqtt / Pubsub) from the AWS docs. Most early failures were missing mapping rules, not code bugs.
