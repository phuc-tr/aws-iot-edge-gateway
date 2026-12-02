# Lab 2: AWS IoT Core with mutual TLS and a hardware crypto chip

**Goal:** replace the open public broker with an authenticated, encrypted connection to AWS IoT Core.

## How the device gets an identity

1. The Arduino's **ECCX08 crypto co-processor** generates a private/public key pair. The private key is created
   inside the chip and **never leaves it**.
2. The `ECCX08CSR` example sketch (from the `ArduinoECCX08` library) produces a Certificate Signing Request
   (CSR) that contains only the public key.
3. In AWS IoT Core we created a Thing, registered the CSR, and AWS issued a device certificate.
4. We attached an IoT policy to the certificate and activated it.
5. The certificate is pasted into [AWS_IoT.ino](AWS_IoT/AWS_IoT.ino), and the device connects to the
   account's IoT endpoint on port 8883.

## Mutual TLS handshake

```mermaid
sequenceDiagram
    participant A as Arduino (ECCX08)
    participant C as AWS IoT Core

    A->>A: Generate key pair inside the crypto chip
    A->>C: CSR (public key only)
    C-->>A: Device certificate signed by AWS
    A->>C: TLS ClientHello (port 8883)
    C-->>A: Server certificate
    A->>A: Verify server cert against Amazon Root CA
    C->>A: Request client certificate
    A->>C: Device certificate + signature made inside the chip
    C->>C: Verify cert is registered, active and has a policy
    A->>C: MQTT publish/subscribe over the encrypted session
```

## Result

- The device publishes `{"message": "hello world"}` every 5 s to `saiot/19/<group>/outgoing`, and the AWS IoT
  MQTT test client receives it.
- Messages published from the console to the device's topic arrive on the board.
- **Second client:** we registered another Thing with a certificate created in the console and connected
  `mosquitto_pub` / `mosquitto_sub` using the device cert, private key and Amazon Root CA, which showed the same
  security model working from a Linux client.

## Trade-offs we discussed

| Pros | Cons |
|---|---|
| Both sides are authenticated: no passwords, which suits devices without a login | You need a PKI: issuing, rotating and revoking certificates for a whole fleet |
| Encryption + integrity: messages can't be read or modified in transit | The TLS handshake is expensive for small MCUs (time and energy) |
| The private key stays in the chip, so cloning a device means physical attack on the chip | Debugging failed handshakes is hard |

## Files

- `AWS_IoT/AWS_IoT.ino`: connects over Wi-Fi, keeps Wi-Fi and MQTT alive, publishes every 5 s, prints incoming messages
- `AWS_IoT/arduino_secrets.example.h`: copy to `arduino_secrets.h` and set your Wi-Fi, IoT endpoint and group name
