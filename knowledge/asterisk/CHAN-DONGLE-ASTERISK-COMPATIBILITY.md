# chan_dongle — Asterisk compatibility and evidence matrix

**Knowledge ID:** `asterisk.driver.chan_dongle.compatibility`  
**Version:** 0.1.0  
**Reviewed:** 2026-12-13

## 1. Product rule

`chan_dongle` is a third-party Asterisk channel driver for certain Huawei UMTS USB modem families. Its compatibility must be established for the exact driver fork/commit, Asterisk version, build headers, kernel, hardware revision, modem firmware, SIM and carrier. Do not treat the mere presence of `chan_dongle.so` as proof that all modem functions work.

Separate these states:

1. module file exists;
2. module loads into Asterisk;
3. module registers CLI commands;
4. driver recognises a modem;
5. SIM/network state is ready;
6. an incoming/outgoing call can be placed;
7. bidirectional audio is intelligible;
8. the device recovers after hangup, replug and reboot.

Only the actual tests establish each state.

## 2. Upstream and fork evidence

| Driver source | Documentation statement | Evidence strength | What it does not prove |
|---|---|---|---|
| `wdoekes/asterisk-chan-dongle` | README labels the driver alpha-stage and names legacy Huawei UMTS families including K3715, E169/K3520, E155X, E175X, E261, K3765 | Upstream-derived legacy project documentation | Support for modern Asterisk branches, a specific firmware, LTE/VoLTE or any exact carrier |
| `pulpoff/asterisk-chan-dongle` | Fork README says it adds Asterisk 20 support; states testing with Asterisk 20.6.0 and Huawei E1762; lists several legacy UMTS families | Third-party fork's own README | Support for Asterisk 22.5.2, Huawei E173, other firmware or all devices in a listed family |
| `bg111/asterisk-chan-dongle` issue #301 | A contributor says their fork was updated for Asterisk 20 and points to pulpoff fork | Community issue, February 2026 | A formal upstream release, maintained compatibility matrix or support for the local Asterisk 22 build |

The original/legacy driver documentation explicitly warns that the project is alpha-stage. Treat public compatibility lists as hypotheses for qualification, not product guarantees.

## 3. Current Sysvera lab evidence

Observed on 2026-12-13:

| Field | Observation |
|---|---|
| OS | Ubuntu 26.04 |
| Kernel | 7.0.0-48-generic |
| Asterisk | 22.5.2~dfsg+~cs6.15.60671435-1 |
| Asterisk service | active |
| Module | chan_dongle.so |
| Module state | Running |
| Support level reported by Asterisk | extended |
| Device ID | dongle0 |
| Driver state | Free |
| Model/name | Huawei E173 |
| Firmware | 11.126.85.00.209 |
| Provider label | MegaFon |
| USB ID | 12d1:1436 |
| Active inbound call test | not recorded |
| Outbound call test | not recorded |
| Bidirectional audio | not recorded |
| Driver source commit/build provenance | unknown |

This demonstrates that the local `chan_dongle.so` binary loads in the locally installed Asterisk 22.5.2 build and recognises the Huawei E173 device. It does **not** establish that the driver is officially or generally compatible with Asterisk 22.5.2, nor that voice calling has passed. Record the module file hash, package/source provenance and build commit before making a reproducibility claim.

Asterisk CLI also reported that it could not open `/etc/asterisk/asterisk.conf` and used built-in defaults, while still connecting to the running control socket. Reconcile this client-side configuration-path warning with the actual systemd service invocation before modifying the PBX.

## 4. Required driver provenance record

For every deployment, capture:

- exact source URL and fork owner;
- immutable git commit SHA (never just `master`);
- patch set or local modifications;
- build command and Asterisk development headers used;
- compiler and linker versions;
- kernel version and architecture;
- module file path and SHA-256;
- module load output and Asterisk CLI support level;
- exact modem model, hardware revision, firmware and USB IDs;
- call and recovery test IDs.

Do not silently pull an unpinned driver branch on a production server.

## 5. Driver/module troubleshooting order

Read-only first:

1. check Asterisk service state and exact command-line/config path;
2. query `module show like dongle`;
3. locate `chan_dongle.so` in the configured module directory;
4. capture module file metadata and hash;
5. query `dongle show devices` through the Asterisk control interface;
6. compare the device table with USB/udev/tty inventory;
7. inspect the service and Asterisk logs, redacting subscriber identifiers;
8. check whether ModemManager or another process may own the relevant serial port.

Do not run `module load`, `module unload`, `dongle reset`, `dongle restart`, systemd restart or AT state-changing commands without a reviewed maintenance plan and explicit operator approval.

## 6. Voice acceptance gates

A deployment is not voice-qualified until all of these are separately evidenced:

- driver detects the exact modem and the expected device state is stable;
- SIM is ready and voice network registration is confirmed without contradictory state;
- an incoming call rings and reaches the intended Asterisk context;
- the call is answered and remains stable;
- caller audio reaches the bridge;
- bridge audio reaches the caller;
- an outbound call to an agreed test destination completes;
- hangup releases the device and channels;
- repeated calls, modem replug and cold boot recovery pass.

## 7. References

- Legacy driver README: https://github.com/wdoekes/asterisk-chan-dongle
- Asterisk-20 fork README: https://github.com/pulpoff/asterisk-chan-dongle
- Community issue discussing Asterisk 20 support: https://github.com/bg111/asterisk-chan-dongle/issues/301

These sources differ in age and maintenance status. Cite the exact source and its evidence level in any compatibility claim.
