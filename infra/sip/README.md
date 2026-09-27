# SIP/PSTN ingress and human transfer

`sip.yaml` is a local LiveKit SIP-service template. The `sip` Compose profile is optional; enabling
the container alone does not establish a PSTN trunk. A routable LiveKit/SIP deployment, carrier
credentials, configured inbound trunk and dispatch rule are prerequisites.

## Inbound call setup

1. Create a Twilio Elastic SIP Trunk or Telnyx SIP connection and obtain its SIP domain/credentials.
2. In LiveKit Cloud/API, create an inbound SIP trunk with the provider's authentication and phone
   number configuration.
3. Set `LIVEKIT_INBOUND_TRUNK_ID` and comma-separated E.164 `LIVEKIT_INBOUND_NUMBERS` in the
   environment; load `.env` in the shell if running outside the app.
4. Run `python scripts/create_sip_dispatch.py`. It creates an individual room dispatch rule and
   assigns the `telecom-support` agent.
5. Point the carrier DID at the LiveKit SIP URI. Place a test call and verify agent startup, caller
   ID handling, barge-in, transfer and hangup.

The template `dispatch-rules.example.json` is descriptive, not a ready-to-apply production resource.
Do not commit trunk passwords, SIP credentials or real phone numbers.

## Human transfer

`HUMAN_TRANSFER_NUMBER` configures the destination used by the mock contact-centre response. The
agent attempts SIP participant transfer only for SIP calls; browser sessions simulate the handoff.
Verify carrier transfer support, E.164 format, queue availability, failure handling and emergency
call policy before production.

## Network and security

The deployment needs public/routable SIP signalling and media paths. Open only the required SIP
and RTP ranges, configure TLS/SRTP where supported, restrict source ranges, set call duration and
rate limits, and protect the LiveKit API. The local Compose ports must not be exposed to the public
internet.
