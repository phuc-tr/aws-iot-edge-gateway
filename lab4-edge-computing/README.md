# Lab 4: Edge computing with a Greengrass component

In this lab we wrote a Greengrass component that runs on the Raspberry Pi. When we send a command from AWS, the
component forwards it to the local device, waits for the device to reply and sends the new status back to AWS.

## Message flow

```mermaid
sequenceDiagram
    participant O as AWS IoT MQTT test client
    participant G as Our component on the Raspberry Pi
    participant D as Device (simThing)

    O->>G: group-I-Turku/system/change_status {"message": "on"}
    G->>D: group-I-Turku/thing/set_status
    D->>D: Print "Status changed to on!"
    D->>G: group-I-Turku/thing/status
    G->>O: group-I-Turku/system/status
```

## The three parts

### Topic routing in [mqtt-bridge-config.json](greengrass-component/mqtt-bridge-config.json)

The Greengrass MQTT bridge moves messages between three places: IotCore (AWS), LocalMqtt (the devices) and
Pubsub (the components on the Pi). We added six mapping rules so that:

- `change_status` from AWS reaches our component
- `set_status` from our component reaches the device
- the device's reply reaches our component, and our component's reply reaches AWS

The topics use the `+` wildcard, so the same rules work for every device in the group.

### The component, [hello_world_subscriber.py](greengrass-component/artifacts/MyHelloWorldSubscriber/1.0.0/hello_world_subscriber.py)

The component uses `GreengrassCoreIPCClientV2`. It:

- subscribes to `system/change_status` and forwards each command to `thing/set_status`
- subscribes to `thing/status` and forwards it to `system/status`, so we can see the device's status in AWS
- catches errors for each message, so one bad message doesn't stop the component

The [recipe](greengrass-component/recipes/MyHelloWorldSubscriber-1.0.0.json) gives the component permission to
publish and subscribe, installs the SDK and starts the script. We deployed it with the Greengrass CLI:

```bash
sudo /greengrass/v2/bin/greengrass-cli deployment create \
  --recipeDir recipes --artifactDir artifacts \
  --merge "MyHelloWorldSubscriber=1.0.0"
sudo tail -f /greengrass/v2/logs/MyHelloWorldSubscriber.log
```

### The device, [basic_discovery.py](client-device/basic_discovery.py)

We changed the discovery sample from the AWS SDK so that when it gets a `set_status` message, it reads the JSON,
prints the new status and publishes a reply on `thing/status` with QoS 1.

## Result

The component log on the Pi shows the `on` and `off` commands from AWS coming in and being forwarded to the device
about 10 ms later:

![Greengrass component log](../docs/images/lab4-greengrass-component-log.png)

The device printed `Status changed to on!` and `Status changed to off!`, and we saw the status messages on
`group-I-Turku/system/status` in the AWS console.

## Problems we ran into

- Our first Raspberry Pi couldn't install the AWS IoT SDK. After a few tries we moved everything to another Pi.
- The lab instructions only described the goal, so we had to read the AWS docs to understand how the three parts
  of the MQTT bridge work. Most of our early problems came from missing mapping rules.
