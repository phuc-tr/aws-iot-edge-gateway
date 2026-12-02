# Lab 4: Edge computing with a Greengrass component

A Greengrass component on the Raspberry Pi handles commands from AWS. It forwards each command to the local
device, waits for the reply and sends the new status back to AWS.

![Architecture of the lab 4 setup](../docs/images/architecture.png)

## The three parts

### Topic routing in [mqtt-bridge-config.json](greengrass-component/mqtt-bridge-config.json)

The Greengrass MQTT bridge moves messages between three places: IotCore (AWS), LocalMqtt (the devices) and
Pubsub (the components on the Pi). Six mapping rules make sure that:

- `change_status` from AWS reaches the component
- `set_status` from the component reaches the device
- the device's reply reaches the component, and the component's reply reaches AWS

The topics use the `+` wildcard, so the same rules work for every device in the group.

### The component, [hello_world_subscriber.py](greengrass-component/artifacts/MyHelloWorldSubscriber/1.0.0/hello_world_subscriber.py)

Built on `GreengrassCoreIPCClientV2`, the component:

- subscribes to `system/change_status` and forwards each command to `thing/set_status`
- subscribes to `thing/status` and forwards it to `system/status`, so the device's status is visible in AWS
- catches errors for each message, so one bad message doesn't stop the component

The [recipe](greengrass-component/recipes/MyHelloWorldSubscriber-1.0.0.json) gives the component permission to
publish and subscribe, installs the SDK and starts the script. Deployment is done with the Greengrass CLI:

```bash
sudo /greengrass/v2/bin/greengrass-cli deployment create \
  --recipeDir recipes --artifactDir artifacts \
  --merge "MyHelloWorldSubscriber=1.0.0"
sudo tail -f /greengrass/v2/logs/MyHelloWorldSubscriber.log
```

### The device, [basic_discovery.py](client-device/basic_discovery.py)

This is the discovery sample from the AWS SDK, changed so that on a `set_status` message it reads the JSON, prints
the new status and publishes a reply on `thing/status` with QoS 1.

## Result

The component log on the Pi shows the `on` and `off` commands from AWS coming in and being forwarded to the device
about 10 ms later:

![Greengrass component log](../docs/images/lab4-greengrass-component-log.png)

The device printed `Status changed to on!` and `Status changed to off!`, and the status messages appeared on
`group-I-Turku/system/status` in the AWS console.

## Problems along the way

- The first Raspberry Pi couldn't install the AWS IoT SDK, so after a few tries we moved everything to another Pi.
- The lab instructions only described the goal, so we had to read the AWS docs to figure out how the three
  parts of the MQTT bridge work. Most of the early problems came from missing mapping rules.
