# Linux USB, udev and ModemManager — GSM modem runbook

**Knowledge ID:** linux.usb.modem-udev-modemmanager  
**Version:** 0.1.0  
**Reviewed:** 2026-12-13

## 1. Purpose

This runbook separates four layers that are often confused:

1. USB enumeration by the kernel;
2. Linux device-node creation by udev;
3. modem probing and port grouping by ModemManager;
4. Asterisk channel-driver ownership of the exact AT/audio interfaces.

A modem may appear in lsusb but expose no usable AT port. A tty node may exist but be the wrong interface. ModemManager may probe or own a port that a legacy channel driver expects. None of these facts alone proves that voice calls work.

## 2. Read-only discovery sequence

Run these commands only on the approved host and retain the output in a redacted audit record:

    uname -a
    lsusb -nn
    usb-devices
    ls -l /dev/serial/by-id /dev/serial/by-path
    find /dev -maxdepth 1 -type c \( -name 'ttyUSB*' -o -name 'ttyACM*' \) -print
    udevadm info --query=all --name=/dev/ttyUSB0
    udevadm info --attribute-walk --name=/dev/ttyUSB0
    systemctl is-active ModemManager.service
    mmcli -L

Replace /dev/ttyUSB0 with a node discovered on this host. Never assume that the same interface number maps to AT command, audio or data ports on every firmware.

When available, gather:

- USB vendor ID and product ID;
- USB interface number and class;
- parent-device attributes;
- driver bound to each interface;
- udev properties such as ID_VENDOR_ID, ID_MODEL_ID, ID_SERIAL;
- persistent by-id/by-path links;
- ModemManager modem and port properties, with IMEI/IMSI/ICCID redacted.

Do not use a fixed sleep as the only solution to USB enumeration races. Prefer device identity and service ordering, then test cold boot and replug.

## 3. Persistent names

Preferred identity order:

1. a unique hardware serial exposed by the USB device, through /dev/serial/by-id;
2. a verified physical USB topology, through /dev/serial/by-path;
3. a custom udev symlink only when the exact parent/interface attributes are known.

A custom rule must match the right device and interface. Example shape only:

    ACTION!="add|change|move|bind", GOTO="sysvera_modem_end"
    SUBSYSTEM=="tty", SUBSYSTEMS=="usb", ATTRS{idVendor}=="VVVV", ATTRS{idProduct}=="PPPP", ATTRS{bInterfaceNumber}=="00", SYMLINK+="sysvera/modem0-at"
    LABEL="sysvera_modem_end"

Replace the placeholders with observed values. This example is not an installable rule until the exact interface mapping is proven. Matching only VID/PID may accidentally capture several ports from one composite modem. Use the attribute-walk output to choose the correct parent and interface.

After a rule is approved and installed, the controlled validation sequence is:

1. udevadm control --reload-rules;
2. trigger only the intended device/interface where possible;
3. unplug/replug during a maintenance window;
4. verify the symlink points to the intended tty;
5. cold reboot and verify again;
6. remove the rule and re-trigger if the mapping is wrong.

Do not run udevadm trigger globally on a production PBX merely to test one modem.

## 4. ModemManager interaction

ModemManager relies on udev events to discover individual modem ports and groups them into logical modem devices. The daemon may probe eligible AT/QMI/MBIM ports. A device can therefore appear in the kernel while ModemManager and a legacy driver disagree about which port should be used.

Before changing ModemManager:

1. record systemctl status ModemManager;
2. record mmcli -L and safe per-modem/per-port properties;
3. inspect udev tags on the exact tty;
4. determine whether ModemManager is actually probing or holding the port;
5. test the port's availability with the intended Asterisk driver.

Do not globally disable ModemManager as a first-line repair. First prefer a device- or port-scoped rule supported by the installed version.

### Relevant ModemManager udev tags

- ID_MM_PORT_IGNORE=1: ignore one specific port.
- ID_MM_DEVICE_IGNORE=1: ignore the whole modem device.
- ID_MM_PORT_TYPE_AT_PRIMARY=1: identify a known primary AT control port.
- ID_MM_PORT_TYPE_AT_SECONDARY=1: identify a secondary AT port.
- ID_MM_PORT_TYPE_AT_PPP=1: classify a port as a data-only AT/PPP port.

Do not apply these tags from a generic model-name match. They must be scoped using the exact device and interface attributes. A wrong ignore rule can make a modem disappear from ModemManager; a wrong port-type rule can make probing and grouping incorrect.

The ModemManager documentation notes that port-specific user rules are normally placed after generic 77-mm rules and before candidate 80-mm rules, commonly under 78-mm- or 79-mm- filenames. Verify the actual installed rule set and local distribution conventions before creating a rule.

## 5. udev matching semantics

- SUBSYSTEM and ATTR match the current device in the sysfs walk.
- SUBSYSTEMS and ATTRS match a device or one of its parent devices.
- A TTY port on a USB modem usually has a USB parent, so SUBSYSTEMS=="usb" can match; however, it can also match higher parents such as a USB controller. Avoid broad parent matches.
- Every rule should have a unique label and a narrow, documented effect.
- Avoid RUN commands in rules unless there is a specific reviewed requirement. Keep udev rules declarative.

## 6. Ownership and recovery

Do not allow multiple services to concurrently control the same serial AT port.

If a port is busy:

1. identify its current owner with read-only process/service inspection;
2. confirm whether ModemManager, Asterisk/chan_dongle or another service owns it;
3. do not kill processes blindly;
4. agree which service is authoritative for the intended deployment;
5. apply a port-scoped configuration change only after backup and approval;
6. verify the modem survives unplug/replug and reboot.

Asterisk restarts and modem resets can interrupt active calls. Check the Asterisk channel count before any state-changing operation.

## 7. Common false diagnoses

| Observation | What it proves | What it does not prove |
|---|---|---|
| lsusb lists Huawei | USB device enumerated | AT port exists or voice is supported |
| ttyUSB* appears | Kernel exposed a serial node | It is the AT control port |
| ATI responds | That port accepts an AT command | SIM is registered or calls work |
| mmcli -L lists modem | ModemManager grouped a device | chan_dongle can own its audio/AT ports |
| Asterisk says Voice: Yes | Driver reports a voice capability flag | A real GSM call and bidirectional audio work |
| Stable udev symlink exists | Name resolves consistently | Mapping remains correct after firmware/interface changes |

## 8. Sources

- ModemManager port/device detection: https://mobile-broadband.pages.freedesktop.org/docs/modemmanager/port-and-device-detection/
- ModemManager common udev tags: https://www.freedesktop.org/software/ModemManager/doc/latest/ModemManager/ModemManager-Common-udev-tags.html
- Debian udev persistent naming overview: https://wiki.debian.org/udev

Documentation is version-sensitive. Record the installed ModemManager version and verify tag support before changing rules.
