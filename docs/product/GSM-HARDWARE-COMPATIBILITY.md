# GSM hardware compatibility and multi-line strategy

## 1. Product rule

The product contract is a supported **voice channel**, not a particular USB modem. Huawei E173 + chan_dongle is the reference lab adapter. A USB modem that provides mobile data does not automatically provide voice calling. Every hardware/network combination must pass the voice test matrix before it is advertised as supported.

## 2. Current reference adapter

| Item | Current observation | Product status |
|---|---|---|
| Modem | Huawei E173 | Lab reference only |
| Asterisk driver | chan_dongle | Lab reference adapter |
| Device name | dongle0 | Single device configured |
| Voice capability | Driver reports Voice: Yes | capability observed; real inbound call still required |
| SIM registration | Driver reports registered on home network | current observation only; re-check at each boot |
| Signal | RSSI has been reported around -85 dBm | snapshot only; record during calls |
| Audio/data device links | stable /dev/huawei-audio and /dev/huawei-data symlinks present | lab-specific |
| Incoming GSM acceptance | no fresh call event in the last recorded pre-call snapshot | NOT ACCEPTED |
| Multi-modem | not tested | NOT SUPPORTED YET |

A registration state and a voice-capability flag are not proof that a live incoming voice call reaches Asterisk. In the lab, the driver has also reported a contradictory “No Service” mode alongside a registered state. Capture fresh AT/driver output and a real call before diagnosing the carrier edge as healthy.

## 3. Compatibility record required per device

For every modem or gateway, record:
- manufacturer, exact model, hardware revision, firmware and USB IDs;
- connection type: USB serial, USB audio, Ethernet/SIP or other;
- carrier, country/region, SIM type and supported radio technology;
- voice registration and incoming/outgoing call support;
- Asterisk channel driver or SIP interface and tested version;
- stable device naming after reboot and USB re-enumeration;
- caller-ID presentation and DTMF behaviour;
- bidirectional audio codec, sample rate, RMS, clipping and packet loss;
- call answer, hangup and reconnect behaviour;
- concurrent call capability and tested call count;
- power consumption, heat and hub/cabling requirements;
- known limitations and the evidence/test IDs.

Do not infer support for 2G, 3G, LTE or VoLTE from the model name alone. Test the device with the actual SIM, carrier and local network.

## 4. Recommended adapter strategy

### Adapter A — USB modem plus chan_dongle
Useful for the first low-cost lab deployment. It binds hardware directly to Asterisk and is sensitive to modem firmware, serial-port layout and the channel-driver build. Keep all device-specific settings behind a small adapter configuration.

### Adapter B — GSM/LTE/VoLTE gateway exposing SIP
Preferred candidate for a repeatable multi-line product. The gateway handles radio registration and exposes SIP channels to Asterisk. This can reduce dependence on legacy USB serial/audio behaviour. Validate its SIP, codec, DTMF, caller-ID, failover and per-channel licensing before choosing it.

### Adapter C — ordinary SIP trunk
Useful where a customer already has a supported voice trunk. This shares the same AI agent and RTP bridge but is not a GSM/SIM deployment. Keep it as a separate transport option.

## 5. Multi-modem / multi-line design

The current bridge is a **single-concurrent-call** reference. Do not attach multiple modem devices and assume that the system scales.

Before multi-line release, implement and test:
1. Stable hardware identity for each modem; never rely only on transient ttyUSB numbering.
2. One explicit Asterisk device/channel mapping per modem.
3. Per-line incoming context, caller identity, signal state and recovery policy.
4. Unique active-call/session identifiers across all channels.
5. RTP session isolation and safe allocation of media ports/sockets.
6. Per-line call state: idle, ringing, answered, active, releasing, failed.
7. Defined second-call policy: another free line, queue, busy message or human handoff.
8. GPU/agent concurrency policy. If the local model has one inference slot, line count must not exceed the measured queue/latency objective.
9. Per-line metrics and alarms; one modem failing must not tear down other calls.
10. Controlled recovery after USB replug, SIM loss, Asterisk reload and bridge restart.

The initial commercial single-line package should be reliable before any multi-line work is sold.

## 6. Hardware qualification sequence

- H1: cold boot; device appears with stable identity.
- H2: SIM ready and voice registered; no contradictory driver state left unexplained.
- H3: inbound ringing observed.
- H4: Asterisk answers; channel reaches the correct Stasis application.
- H5: caller audio reaches the bridge and STT.
- H6: bridge audio reaches the caller intelligibly.
- H7: repeated calls and hangups leave no stale channel or device lock.
- H8: USB unplug/replug or controlled gateway reconnect recovers.
- H9: sustained test at the declared call rate.
- H10: second device is added and failure isolation is verified.

Only after H1–H9 is a device eligible for the single-line supported list. Multi-line support requires H10 and a separate concurrency/soak report.

## 7. Product claims

Until qualification is complete, say:
- “Pilot hardware: Huawei E173, tested in the reference lab.”
- “Additional GSM/LTE/VoLTE gateways are qualified per model, firmware, carrier and region.”

Do not say:
- “Works with any USB modem.”
- “All GSM modems support voice.”
- “Unlimited lines/calls.”
- “Multi-modem redundancy is supported” before failure isolation has been tested.
