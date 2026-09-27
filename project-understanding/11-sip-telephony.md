# 11 — SIP and PSTN telephony

## Scope

`infra/sip/sip.yaml` and the optional Compose SIP profile are only a local SIP-service template.
They do not provision a telecom number, carrier trunk or production-ready inbound dispatch. A
public LiveKit SIP URI and configured Twilio/Telnyx trunk are required.

## Provision a test route

1. Configure a carrier SIP trunk or Telnyx SIP connection and number.
2. Create a LiveKit inbound SIP trunk and note its ID.
3. Set `LIVEKIT_URL`, API key/secret, `LIVEKIT_INBOUND_TRUNK_ID`, and
   `LIVEKIT_INBOUND_NUMBERS` in a protected environment.
4. Run `python scripts/create_sip_dispatch.py`; it creates an individual room dispatch rule for
   the configured agent name.
5. Route a test DID to LiveKit and validate caller identity, audio, interruptions, transfer, and
   hangup before adding load.

Human transfer is configured with `HUMAN_TRANSFER_NUMBER`; web calls only simulate a transfer.
Verify SIP transfer support and queue routing with the provider.

## Security and network

Restrict SIP source addresses, protect trunk credentials, configure TLS/SRTP if supported, constrain
RTP ranges, rate-limit calls and set maximum duration. Never expose the local SIP Compose ports to
the public internet. See [source guide](../infra/sip/README.md).
