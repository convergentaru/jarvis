# Asterisk ARI ExternalMedia — RTP/UDP and WebSocket transport selection

**Knowledge ID:** `asterisk.ari.externalmedia.transport`  
**Version:** 0.1.0  
**Reviewed:** 2026-12-13

## 1. Product decision

For the current Sysvera reference host running Asterisk 22.5.2, keep the existing ARI ExternalMedia **RTP over UDP** implementation. Do not switch to `chan_websocket` until the Asterisk version is upgraded to a release that includes it and the bridge has passed a separate compatibility test.

The Asterisk WebSocket channel driver was introduced in these release lines:

- Asterisk 23.0.0;
- Asterisk 22.6.0;
- Asterisk 21.11.0;
- Asterisk 20.16.0.

The local lab version, Asterisk 22.5.2, is earlier than the 22.6.0 minimum in its release line. Therefore the WebSocket media transport is not available in the current reference installation.

## 2. Current RTP/UDP ExternalMedia contract

The ARI `POST /channels/externalMedia` endpoint creates an ExternalMedia channel and places it into the requested Stasis application.

For the original ExternalMedia implementation:

- transport is UDP;
- encapsulation is RTP;
- RTP packets contain a standard RTP header;
- the application must specify a media format/codec such as `ulaw` or `g722`;
- the codec is not negotiated: Asterisk transcodes the bridge media into the exact format requested;
- the application must handle RTP packet framing, timing and pacing;
- the application must correctly manage media ports and channel/bridge lifecycles.

The local Sysvera reference uses a PCMU/u-law media path over UDP and a local RTP listener. Keep the chosen codec consistent across Asterisk ExternalMedia creation, bridge packetisation and the STT/TTS audio conversion.

## 3. WebSocket ExternalMedia

With `chan_websocket`, ARI can use:

- `transport=websocket`;
- `encapsulation=none`;
- a preconfigured or incoming WebSocket connection;
- a supported codec such as `ulaw`.

The WebSocket channel driver frames and re-times the media it receives and generates silence when appropriate. Binary WebSocket frames carry media; text frames carry control commands/events. This reduces the amount of RTP packet timing and framing code the application must manage.

It does not mean that arbitrary WebSocket transport is automatically compatible with an older Asterisk release. Check both the base feature version and the individual options/JSON control-message feature versions.

The JSON control-message format is documented as available in:

- Asterisk 20.18.0;
- Asterisk 22.8.0;
- Asterisk 23.2.0.

The `transport_data` ExternalMedia parameter for passing dial-string options is available in the same version family. Do not assume it exists in Asterisk 22.6.0 merely because the base `chan_websocket` driver exists there.

## 4. Decision matrix

| Host version | Recommended media path | Notes |
|---|---|---|
| Asterisk 22.5.2 (current reference) | RTP/UDP ExternalMedia | Known current architecture; WebSocket driver not yet available |
| Asterisk 22.6.x–22.7.x | RTP/UDP or test basic WebSocket media | Base WebSocket driver exists; JSON control format / transport_data are not yet available |
| Asterisk 22.8.x and later | Evaluate WebSocket/none | JSON control format and transport_data are documented from 22.8.0; still run a Sysvera bridge acceptance test |
| Asterisk 20.16.x–20.17.x | Evaluate WebSocket/none | Base driver available; JSON control features arrive at 20.18.0 |
| Asterisk 20.18.x and later | Evaluate WebSocket/none | Base driver and JSON control format documented; pin exact maintenance release |

This table describes the Asterisk feature floor, not the tested compatibility of a Sysvera Python bridge or its Hermes/STT/TTS pipeline.

## 5. Safe migration plan

A WebSocket migration is a feature project, not an automatic fix.

1. Record the current Asterisk release, `res_ari`, `chan_rtp`, `chan_websocket` module state and bridge implementation.
2. Keep the accepted RTP/UDP path as the rollback baseline.
3. Build a disposable test host on a release with the desired WebSocket feature level.
4. Implement a separate transport adapter. Do not mutate the existing RTP packetiser in place.
5. Test call setup, MEDIA_START/control events, codec agreement, inbound and outbound frames, silence handling, interruption, hangup and reconnect.
6. Measure first-audio latency, CPU, packet loss, memory, call stability and concurrent sessions.
7. Compare with the existing RTP/UDP baseline.
8. Promote only after the golden call suite passes and rollback is verified.

Do not upgrade the production/reference PBX solely to obtain WebSocket media without a maintenance window, package/source pinning and a tested rollback.

## 6. Common diagnostic separation

- ARI REST/API connectivity does not prove that the ExternalMedia channel was created.
- ExternalMedia channel creation does not prove RTP packets are flowing.
- RTP packet receipt does not prove the codec/sample rate matches the bridge.
- STT input arriving does not prove caller audio can be played back.
- TTS generation does not prove RTP playback is correctly paced.
- A successful agent response does not prove the call path survives hangup/reconnect.

Check each layer independently and preserve the original call/session ID when correlating logs.

## 7. References

- Official Asterisk WebSocket channel driver documentation: https://docs.asterisk.org/Configuration/Channel-Drivers/WebSocket/
- Official ARI External Media documentation: https://docs.asterisk.org/Development/Reference-Information/Asterisk-Framework-and-API-Examples/External-Media-and-ARI/
- Official ARI Channels REST API: https://docs.asterisk.org/Latest_API/API_Documentation/Asterisk_REST_Interface/Channels_REST_API/
- Official `chan_websocket` configuration version notes: https://docs.asterisk.org/Latest_API/API_Documentation/Module_Configuration/chan_websocket/

Always verify the current version and release notes for the exact target PBX before selecting the transport.
