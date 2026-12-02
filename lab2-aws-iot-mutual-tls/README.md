# Lab 2: AWS IoT Core with mutual TLS

The Arduino connects to AWS IoT Core over an encrypted connection where the board and AWS both check each other's
certificates.

## Giving the board an identity

1. The MKR WiFi 1010 has an ECCX08 crypto chip, which creates the private and public key pair. The private key is
   created inside the chip and stays there.
2. The `ECCX08CSR` example from the `ArduinoECCX08` library outputs a certificate signing request (CSR) with the
   public key.
3. In AWS IoT Core, a new thing is created from the CSR and AWS returns a device certificate.
4. An IoT policy is attached to the certificate, and the certificate is activated.
5. The certificate goes into [AWS_IoT.ino](AWS_IoT/AWS_IoT.ino), and the board connects to the AWS IoT endpoint on port 8883.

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

- The board publishes `{"message": "hello world"}` every 5 seconds to `saiot/19/<group>/outgoing`, and the
  messages show up in the AWS IoT MQTT test client.
- Messages published from the console show up on the board.
- A second thing, with a certificate created in the AWS console, was connected from Linux with `mosquitto_pub` and
  `mosquitto_sub` using the certificate, the private key and the Amazon Root CA.

## Pros and cons of mutual TLS

| Pros | Cons |
|---|---|
| Both sides prove who they are, and devices don't need a username or password | Someone has to manage the certificates for every device, including renewing and revoking them |
| Messages are encrypted and can't be changed on the way | The TLS handshake takes time and power on a small board |
| The private key stays in the chip, so copying the device is hard | Failed handshakes are hard to debug |

## Files

- `AWS_IoT/AWS_IoT.ino` connects to Wi-Fi and AWS IoT, publishes every 5 seconds and prints incoming messages
- `AWS_IoT/arduino_secrets.example.h` should be copied to `arduino_secrets.h` with your Wi-Fi, AWS IoT endpoint and group name
