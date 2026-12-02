# Lab 2: AWS IoT Core with mutual TLS

In this lab we connected the Arduino to AWS IoT Core over an encrypted connection where both the board and AWS
check each other's certificates.

## Giving the board an identity

1. The MKR WiFi 1010 has an ECCX08 crypto chip. We used it to create a private and public key pair. The private
   key is created inside the chip and stays there.
2. We ran the `ECCX08CSR` example from the `ArduinoECCX08` library to get a certificate signing request (CSR)
   with the public key.
3. In AWS IoT Core we created a thing, uploaded the CSR and got a device certificate back.
4. We attached an IoT policy to the certificate and activated it.
5. We put the certificate into [AWS_IoT.ino](AWS_IoT/AWS_IoT.ino) and the board connected to our AWS IoT endpoint on port 8883.

## How the connection works

```mermaid
sequenceDiagram
    participant A as Arduino (ECCX08)
    participant C as AWS IoT Core

    A->>A: Create key pair inside the crypto chip
    A->>C: Send CSR with the public key
    C-->>A: Device certificate signed by AWS
    A->>C: Start TLS connection on port 8883
    C-->>A: Server certificate
    A->>A: Check the server certificate with the Amazon Root CA
    C->>A: Ask for the client certificate
    A->>C: Device certificate, signed with the key in the chip
    C->>C: Check that the certificate is registered, active and has a policy
    A->>C: MQTT publish and subscribe over the encrypted connection
```

## Results

- The board publishes `{"message": "hello world"}` every 5 seconds to `saiot/19/<group>/outgoing`, and we could
  see the messages in the AWS IoT MQTT test client.
- Messages we published from the console showed up on the board.
- We also registered a second thing with a certificate made in the AWS console and connected to it from Linux
  with `mosquitto_pub` and `mosquitto_sub`, using the certificate, the private key and the Amazon Root CA.

## Pros and cons we discussed

| Pros | Cons |
|---|---|
| Both sides prove who they are, and devices don't need a username or password | Someone has to manage the certificates for every device, including renewing and revoking them |
| Messages are encrypted and can't be changed on the way | The TLS handshake takes time and power on a small board |
| The private key stays in the chip, so copying the device is hard | Failed handshakes are hard to debug |

## Files

- `AWS_IoT/AWS_IoT.ino` connects to Wi-Fi and AWS IoT, publishes every 5 seconds and prints incoming messages
- `AWS_IoT/arduino_secrets.example.h` should be copied to `arduino_secrets.h` with your Wi-Fi, AWS IoT endpoint and group name
