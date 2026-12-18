# ADR-007 — Firmware: toolchain, node architecture, offline behaviour, updates

**Status:** ACCEPTED — 14 Nov 2026 (Toolchain: B, PlatformIO/pioarduino + Arduino-ESP32 3.x. Parts 2–5 accepted as proposed. Matthew wants the learning curve this brings.)
**Date:** 14 Nov 2026
**Deciders:** Matthew (decision), Claude (options and recommendation)
**Related:** ADR-001 (sensor nodes, debounce), ADR-004 (MQTT to EMQX), ADR-005 (per-device credentials, TLS verification on), ADR-003 (offline behaviour defined; OTA path designed not automated)

## Terms used in this card (also in glossary.md)

- **Toolchain** — compiler, build system, flasher and IDE that turn source into a binary on the chip.
- **ESP-IDF** — Espressif's official C framework for ESP32 (FreeRTOS-based). The Arduino-ESP32 core is built *on top of* it.
- **PlatformIO** — a VS Code-based build system that manages boards, frameworks, pinned library versions and tests from one `platformio.ini`. Since the official Espressif platform stopped supporting Arduino core 3.x, the community **pioarduino** fork provides it.
- **NVS** — non-volatile storage: a small key-value area in flash for config (Wi-Fi, credentials).
- **Watchdog** — a hardware timer that reboots the chip if the firmware stops responding.
- **OTA** — over-the-air firmware update.
- **Hardware-in-the-loop (HIL)** — testing firmware on the real board with real or simulated inputs.
- **Captive portal** — a device opens its own Wi-Fi hotspot with a setup web page for first-time configuration.

## Context

v1 firmware (lost; reconstructible from PDF screenshots): Arduino IDE sketch on ESP32-S3, Adafruit NeoPixel on GPIO 13 driving 7 × 256 LEDs, Wi-Fi credentials hard-coded, Firebase SSE stream + 5 s poll, `setInsecure()`, no identity, no offline behaviour, no tests. v2 needs: sensor nodes (N bays each) and indicator nodes, MQTT over TLS with per-device credentials, debounce/hysteresis, heartbeat, defined behaviour on network loss, credentials never in source, an update path designed, and tests that run in CI without hardware. Hardware is in Bandung; board variant unknown until then. Verified, Nov 2026: Arduino core 3.x is not officially supported by PlatformIO; the pioarduino fork exists for that reason; ESP-IDF offers the strongest tooling for flash encryption and secure boot; the usual recommendation ladder is Arduino IDE for prototyping, PlatformIO for maintainable mid-size projects, ESP-IDF for low-level control.

## Part 1 — Toolchain

| Option | What it is | For | Against |
|---|---|---|---|
| A. Arduino IDE + Arduino-ESP32 core | What v1 used | Zero learning cost; biggest library pool (NeoPixel, sensors, MQTT, JSON) | No pinned dependencies, no project structure, no unit tests, not CI-friendly. Fine for a sketch, wrong for "done properly". |
| **B. PlatformIO (pioarduino fork) + Arduino-ESP32 3.x, in VS Code** *(recommended)* | Same Arduino APIs and libraries, inside a real build system | Pinned library versions in `platformio.ini`; multiple build environments (sensor node, indicator node, host tests); Unity unit tests on the host; CI builds the firmware on every PR; same editor as the rest of the project. Arduino 3.x sits on ESP-IDF 5.x, so ESP-IDF APIs (esp-mqtt, NVS, OTA, watchdog) are callable when needed. | Dependence on a community fork for the Arduino 3.x platform — verify health at setup; two IDE extensions (PlatformIO + Claude Code) in one VS Code. |
| C. ESP-IDF with the official VS Code extension | Espressif's production framework | Industry-standard for commercial ESP32 firmware; native esp-mqtt, TLS, OTA, NVS, secure boot, flash encryption; fewer but higher-quality components | Steepest curve (C, FreeRTOS, menuconfig, CMake); fewer third-party libraries; slower builds; learning C is explicitly not the goal. |

**Recommendation: B**, with **C as the documented upgrade path** if the product ever needs secure boot/flash encryption or a certified build. B keeps v1's libraries and Matthew's familiarity while adding the three things v1 lacked: pinned dependencies, tests, CI.

## Part 2 — Node architecture (proposed, not multi-option)

- **One firmware, two roles**, chosen by NVS config: `sensor` (reads N bays, publishes occupancy + heartbeat) and `indicator` (subscribes to bay states, drives LEDs). A node can hold both roles (sensor + indicator for the same bays) — the likely v2.0 bench setup.
- **Indicator shows server state, not raw sensor state.** The server decides the bay state (reservation + sensor + overrides). The indicator never shortcuts the server; otherwise rules live in two places.
- **Debounce/hysteresis in the sensor role**: two thresholds (occupied below X cm, free above Y cm) and a hold time (N s) before publishing a change. Values are config, not constants.
- **Topics** (contract finalised in ADR-008): `lots/{lot}/devices/{device}/occupancy`, `.../heartbeat`, `.../status`; indicator subscribes to `lots/{lot}/bays/+/state`.
- **Heartbeat** every 15 s with firmware version, uptime, RSSI, free heap.
- **Time**: NTP on boot; events carry device timestamps; server stores both device and received time.

## Part 3 — Offline behaviour (proposed)

| Situation | Sensor role | Indicator role |
|---|---|---|
| Wi-Fi down | Keep sampling; buffer last 50 state changes with timestamps in RAM; reconnect with exponential backoff (1 s → 60 s) | After 30 s without broker contact show **"unknown"** pattern (e.g. slow blue breathe), not the last known colour |
| Wi-Fi up, broker down | Same buffering; TLS reconnect with backoff | Same "unknown" pattern |
| Reconnected | Flush buffer in order (QoS 1, retained = false); publish a `status: reconnected` | Resubscribe; server sends current states (retained messages on `bays/+/state`) |
| Power loss | Nothing to do; NVS holds config; on boot publish `status: boot` | On boot show "unknown" until first state arrives |
| Firmware hang | Hardware watchdog reboots after 30 s | Same |

Principle: **a stale colour is worse than an honest "unknown".** A driver who sees green at an occupied bay loses trust; one who sees blue knows the sign is offline.

## Part 4 — Provisioning and updates (proposed)

- **Provisioning**: first boot with no config opens a **captive portal** (or accepts a serial command set) to enter Wi-Fi SSID/password, lot id, device id and device secret generated by the backend (ADR-005). Stored in NVS. Nothing in source. Reset button held 10 s wipes config.
- **Server certificate verification on**: the broker's CA bundle is compiled into the firmware. Rotation plan noted.
- **OTA in v2.0 = designed, not automated**: partition table with two OTA app slots from day one; heartbeat reports version; a manual `HTTPUpdate` from a signed URL is implemented and tested once on the bench. Automated rollout, rollback-on-boot-failure and signature verification are v2.x.

## Part 5 — Testing (proposed)

- **Host unit tests** (PlatformIO `native` environment, Unity): debounce/hysteresis state machine, buffer flush ordering, topic/payload builders, config parsing. Run in CI on every PR, no hardware needed.
- **Simulated sensor mode**: build flag that replaces sensor reads with a scripted sequence, so the whole chain (node → broker → backend → app) can be exercised in Cilegon without the matrices.
- **HIL smoke test** (manual, Bandung): checklist in the test plan — boot, provision, connect TLS, publish, indicator update < 1 s, pull Wi-Fi, observe "unknown", restore, observe flush.

## Low-stakes sub-decisions (delegated unless Matthew objects)
- MQTT client library: ArduinoMqttClient or PubSubClient (TLS via WiFiClientSecure) by default; esp-mqtt if QoS/robustness needs it.
- JSON: ArduinoJson. LEDs: Adafruit NeoPixel (as v1) or FastLED — bench test brightness/power behaviour.
- Logging: serial with levels; optional MQTT `status` channel for remote log lines.

## Consequences
- Repo: `firmware/` with `platformio.ini` (envs: `node_s3`, `native_test`), `src/`, `lib/`, `test/`, `README` with flash instructions.
- Hardware spec must fix: sensor wiring per bay, GPIO map (data on 13 as v1 unless the board variant forces a change), level shifting for WS2812B data if needed, power injection, enclosure.
- Interface contract (ADR-008) owns the exact payloads.
- CLAUDE.md "ask before changing": wiring, pin map, firmware assumptions, dependency versions.

## Decision

**B.** PlatformIO (pioarduino platform) with Arduino-ESP32 3.x in VS Code; one firmware with `sensor`/`indicator` roles; server-state-only indicator; buffered offline behaviour with an honest "unknown" pattern; captive-portal/serial provisioning into NVS; TLS verification on; two OTA partitions with manual signed update in v2.0; host unit tests + simulated-sensor build + HIL checklist. ESP-IDF remains the documented upgrade path for secure boot / flash encryption.

## Rejected options

- **A. Arduino IDE:** no dependency pinning, no tests, no CI — fails "done properly".
- **C. ESP-IDF now:** right for a certified commercial product; wrong curve for this stage, and learning C is not the goal. Reachable from B when specific IDF features are needed.

## Open risks

1. **pioarduino fork health** — verify activity and Arduino-core version at setup; fallback is ESP-IDF with Arduino as a component.
2. **Board variant unknown** (flash/PSRAM) — `platformio.ini` board definition is a placeholder until the module is read in Bandung; firmware must not assume PSRAM.
3. **WS2812B data integrity over longer runs** — v1 drove the first matrix directly from a 3.3 V GPIO; a level shifter may be needed. Hardware spec item; bench test.
4. **TLS + MQTT memory on ESP32-S3** — WiFiClientSecure with a CA bundle costs RAM; keep payloads small; measure free heap in heartbeat from day one.
5. **Captive portal UX at install** — a human process; document it with photos in the hardware spec.

## Sources
- Arduino 3.x not supported by official PlatformIO; pioarduino fork: https://gist.github.com/homonto ; https://community.platformio.org/t/esp32-framework/44307/2
- ESP-IDF vs Arduino trade-offs (secure boot, flash encryption, component quality): https://zbotic.in/esp-idf-vs-arduino-framework-for-esp32-pros-and-cons/
- Toolchain ladder (Arduino IDE / PlatformIO / ESP-IDF): https://jisaku.com/posts/batch98-esp32-s3-iot-projects-2026
- Arduino as an ESP-IDF component: https://esphome.io/guides/esp32_arduino_to_idf.html
