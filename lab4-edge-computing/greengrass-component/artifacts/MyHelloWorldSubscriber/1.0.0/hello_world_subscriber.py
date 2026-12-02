import sys
import time
import traceback

from awsiot.greengrasscoreipc.clientv2 import GreengrassCoreIPCClientV2
from awsiot.greengrasscoreipc.model import PublishMessage, BinaryMessage

CLIENT_DEVICE_CHANGE_STATUS_TOPIC = 'group-I-Turku/system/change_status'
TARGET_DEVICE_SET_STATUS_TOPIC = 'group-I-Turku/thing/set_status'
CLIENT_DEVICE_STATUS_TOPIC = 'group-I-Turku/thing/status'
TARGET_DEVICE_STATUS_TOPIC = 'group-I-Turku/system/status'
TIMEOUT = 10

def on_change_status_message(event):
    try:
        message = str(event.binary_message.message, 'utf-8')
        print('Received change status message: %s' % message)

        # Publish the message to the set_status topic
        publish_message = PublishMessage(binary_message=BinaryMessage(message=message.encode()))
        ipc_client.publish_to_topic(
            topic=TARGET_DEVICE_SET_STATUS_TOPIC,
            publish_message=publish_message
        )
        print(f'Forwarded message to {TARGET_DEVICE_SET_STATUS_TOPIC}: {message}')
    except Exception as e:
        print('Error processing change status message:', str(e))
        traceback.print_exc()

def on_status_message(event):
    try:
        message = str(event.binary_message.message, 'utf-8')
        print('Received status message: %s' % message)

        # Forward the message to the system status topic
        publish_message = PublishMessage(binary_message=BinaryMessage(message=message.encode()))
        ipc_client.publish_to_topic(
            topic=TARGET_DEVICE_STATUS_TOPIC,
            publish_message=publish_message
        )
        print(f'Forwarded message to {TARGET_DEVICE_STATUS_TOPIC}: {message}')
    except Exception as e:
        print('Error processing status message:', str(e))
        traceback.print_exc()

try:
    ipc_client = GreengrassCoreIPCClientV2()

    # Subscribe to the change status topic
    _, change_status_operation = ipc_client.subscribe_to_topic(
        topic=CLIENT_DEVICE_CHANGE_STATUS_TOPIC,
        on_stream_event=on_change_status_message
    )
    print(f'Successfully subscribed to topic: {CLIENT_DEVICE_CHANGE_STATUS_TOPIC}')

    # Subscribe to the status topic
    _, status_operation = ipc_client.subscribe_to_topic(
        topic=CLIENT_DEVICE_STATUS_TOPIC,
        on_stream_event=on_status_message
    )
    print(f'Successfully subscribed to topic: {CLIENT_DEVICE_STATUS_TOPIC}')

    # Keep the main thread alive
    try:
        while True:
            time.sleep(10)
    except InterruptedError:
        print('Subscribe interrupted.')

    # Close both subscriptions
    change_status_operation.close()
    status_operation.close()
except Exception:
    print('Exception occurred when using IPC.', file=sys.stderr)
    traceback.print_exc()
    exit(1)
