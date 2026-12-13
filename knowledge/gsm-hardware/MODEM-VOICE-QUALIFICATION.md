# Huawei USB GSM voice modem qualification — Sysvera field guide

**Knowledge ID:** `gsm.hardware.huawei.voice-qualification`  
**Version:** 0.1.0  
**Reviewed:** 2026-12-13  
**Scope:** legacy Huawei USB UMTS/3G modem families used with Asterisk `chan_dongle`. This is a candidate register, not a universal compatibility guarantee.

## 1. Compatibility evidence levels

Use these statuses in the registry:

- `field_tested`: exact hardware revision + firmware + USB IDs + carrier/SIM/region passed cold boot, modem detection, inbound and outbound voice calls, bidirectional audio, hangup and recovery.
- `upstream_documented`: a primary driver/vendor document explicitly names the combination, but Sysvera has not run the full qualification.
- `community_reported`: compatibility table, forum, fork README or user report. Treat as a test lead only.
- `detected_only`: device enumerates or responds to AT commands, but voice is unproven.
- `unknown`: insufficient identifying evidence.
- `rejected`: a repeatable, scoped test demonstrates the combination cannot meet the required use.

Never promote a device from a marketing model name or an AT response alone.

## 2. Legacy chan_dongle candidate families

The original jstasiak mirror documents an alpha-stage Huawei UMTS channel driver and names these candidate families:

| Family | Upstream legacy README | Sysvera status |
|---|---|---|
| Huawei K3715 | Named candidate | Not field-tested |
| Huawei E169 / K3520 | Named candidate | Not field-tested |
| Huawei E155X | Named family | Not field-tested |
| Huawei E175X | Named family | Not field-tested |
| Huawei K3765 | Named candidate | Not field-tested |

The mirror's latest visible commit is from 2013 and describes Asterisk 10/11 compatibility patches. A newer fork may add Asterisk-version support, but each fork must be pinned and tested. Do not infer Asterisk 22 compatibility from a 2013 README.

## 3. Community compatibility notes — leads only

A community-maintained table currently records the following. These entries are not manufacturer guarantees and may be firmware-, carrier- and region-specific.

| Model | Reported voice | Reported SMS | Reported USSD | Caveat in community table |
|---|---:|---:|---:|---|
| E153 | yes | yes | yes | User report |
| E1550 | yes | yes | yes | Firmware 11.608.12.10.209 reported not to work in Linux |
| E1552 | yes | yes | yes | No universal firmware claim |
| E169 / E1692 | yes | yes | yes | Community table |
| E173 | yes | yes | no | Brazil-market 21.x firmware reported as a non-downgradable exception |
| E175X | yes | yes | yes | Community table |
| E1752C | yes | yes | yes | Multiple USB interfaces may appear |
| E1752 | yes, with a caveat | yes | yes | Voice function reported disabled on some units |
| K3715 | yes | yes | yes | Community table |
| E150 | no / one-way exception | unknown | unknown | Known one-way-audio reports |

Do not quote a table entry as proof for another unit of the same model. Record the exact hardware ID, firmware, region, SIM and operator.

## 4. Huawei E173 — current Sysvera lab record

The existing reference lab has:

- model label: Huawei E173;
- Asterisk: 22.5.2;
- driver/device: `chan_dongle`, `dongle0`;
- network operator observed: MegaFon;
- driver once reported a Voice capability flag and a registered indicator;
- a contradictory `No Service` mode was also observed;
- one RSSI snapshot was approximately -85 dBm;
- local persistent symlinks were `/dev/huawei-audio` and `/dev/huawei-data`.

The exact USB VID/PID, hardware revision and firmware revision have not yet been recorded in the accepted registry. The last known-good pre-call snapshot had no fresh inbound call event, no accepted outbound voice test and no two-way audio result. Status remains **detected_only / not voice-qualified**.

Do not change its USB composition, firmware, radio mode, SIM lock or voice settings until the exact unit is identified and backed up.

## 5. USB interface and firmware variation

A single Huawei modem can expose multiple USB interfaces. The number and function of tty, data and audio interfaces may vary with firmware and USB-composition settings. A community note reports that the E1752C interface count varies with `AT^U2DIAG` configuration.

For every unit, record after cold boot and replug:

- `lsusb -nn` vendor/product IDs;
- `usb-devices` descriptors;
- full `udevadm info --attribute-walk` for each candidate TTY;
- `/dev/serial/by-id` and `/dev/serial/by-path` links;
- `/sys/bus/usb/devices` interface numbers and drivers;
- available AT port responses and the exact port used;
- modem USB composition and firmware version, when safely queryable.

A changing `/dev/ttyUSB0` number is not a stable device identity.

## 6. AT command risk classification

AT command support depends on modem firmware. Never assume that a Huawei command documented for one family works on another.

| Command / family | Purpose | Classification |
|---|---|---|
| `ATI`, `AT+CGMI`, `AT+CGMM`, `AT+CGMR` | Read manufacturer, model and revision where implemented | Read-only discovery |
| `AT^CVOICE=?` | Query reported voice feature support on some Huawei firmware | Read-only query, response must be recorded verbatim |
| `AT^CVOICE=0` | Reported by third-party E173 guides as enabling voice on some firmware | State-changing; manual confirmation required |
| `AT^U2DIAG=0` | Changes USB device composition on some Huawei firmware | State-changing; can remove/reorder interfaces |
| `AT+CFUN=1,1` | Reboots/resets radio functionality on supported devices | Disruptive state-changing action |
| `AT^CARDLOCK=...` | SIM/network unlock operation on some firmware | High-risk; do not run automatically |
| `AT^SYSCFG=...` | Changes radio access technology / band / roaming preferences | High-risk state-changing operation |

The table is a classification guide, not a command recipe. Do not expose unlock codes, SIM PINs or NCK values to the model. Never try guessed unlock codes; attempts may be limited and irreversible.

Before any state-changing AT command, require exact model + firmware match, primary documentation or a verified lab record, a clear explanation of impact, a recovery path, and explicit operator approval.

## 7. SIM and PIN handling

Some legacy chan_dongle documentation says that a SIM should have its PIN disabled before use. This is a legacy driver requirement, not a universal security recommendation.

Do not silently remove the SIM PIN. First establish whether the installed driver and firmware can handle the intended SIM security workflow. If a PIN must be supplied, store it in a customer-local secret store and never in public Git, model memory, RAG text or normal logs.

The agent may explain where to configure a SIM PIN, but must never ask the caller for it or repeat it aloud.

## 8. Power and USB topology for multi-modem hosts

A community hardware guide cites typical USB modem consumption around 5 V / 500 mA (about 2.5 W) and warns that several modems can exceed the available current on a shared host port or unpowered hub. It also notes that some powered hubs may create RF interference.

For each deployment record:

- modem current under idle, registration and active call;
- USB root-hub and port topology;
- hub model, power supply and per-port current budget;
- disconnect/re-enumeration behaviour during transmit bursts;
- RF interference and call quality under simultaneous device load.

Do not approve a multi-modem installation based only on the number of USB sockets. Use a qualified powered hub and verify RF/audio stability under load.

## 9. Qualification checklist

1. Cold boot and stable USB detection.
2. Exact model, revision, USB IDs and firmware captured.
3. SIM ready and voice registration confirmed without contradictory state.
4. Asterisk driver loads with pinned build and no unresolved warnings.
5. Inbound ring reaches the correct Asterisk device/channel.
6. Call is answered and bidirectional audio is intelligible.
7. Outbound call succeeds to a permitted test destination.
8. Hangup releases channel and modem cleanly.
9. Repeated calls and reboot/replug recovery pass.
10. Sustained call test passes for the declared operating envelope.

Only then set status `field_tested` for that exact combination.

## Sources and evidence quality

- Original legacy driver mirror (upstream-derived README; dated project history): https://github.com/jstasiak/asterisk-chan-dongle
- Asterisk Service compatibility table (community reports; not a vendor guarantee): https://asterisk-service.com/en_US/page/chan-dongle-modems
- MikoPBX E173/chan_dongle guide (third-party practical guide; verify every command against the exact firmware): https://docs.mikopbx.ru/mikopbx/faq/voip-gateways/calls-through-huawei-e173

For source dates and the confidence classification, see the knowledge source manifest. Do not scrape all web pages into the training set: retain short, attributed technical notes and versioned evidence.
