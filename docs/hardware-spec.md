# Smart Parking v2 — Hardware Specification

**Version:** 0.1 draft — 15 Nov 2026
**Status:** In use; changes arrive by pull request (until 22 Dec 2026 this line said "For Matthew's review"). Follows ADR-001 (sensors), ADR-007 (firmware, node roles) and ADR-008 (`device_bay.channel`). Decisions taken today: **16×16 WS2812B matrices stay as the v2.0 indicator** (Matthew, 15 Nov); **4 bays per node** (Matthew, 15 Nov). Board variant and sensor choice remain **[BENCH]** — fixed when the kit is in hand in Bandung. Prices are Tokopedia-class estimates, Nov 2026, marked **[VERIFY]**.

---

## 1. Terms used here (also in glossary.md)

- **Strapping pin** — a GPIO the chip reads at reset to decide how to boot. Pull it the wrong way with your wiring and the board will not start. ESP32-S3: GPIO0, 3, 45, 46.
- **Level shifter / voltage divider** — the ESP32 runs at 3.3 V; some parts talk at 5 V. A divider (two resistors) brings a 5 V *input* down to 3.3 V; a level shifter chip (74AHCT125) pushes a 3.3 V *output* up to 5 V.
- **Blind zone** — the minimum distance an ultrasonic sensor can measure (25 cm for JSN-SR04T): the transducer is still ringing from its own pulse.
- **Hysteresis** — two thresholds instead of one (occupied below 60 cm, free above 90 cm) so a reading hovering at 75 cm does not flicker.
- **Power injection** — feeding 5 V into an LED matrix at more than one point so the far end does not brown out (turns orange/dim).
- **BOM** — bill of materials: the shopping list.
- **IP65** — enclosure rating: dust-tight and protected against water jets. The minimum for an outdoor box.

## 2. Node architecture

One firmware, two roles (ADR-007). The v2.0 bench node runs **both roles for the same 4 bays**: it reads 4 sensors and drives up to 4 matrices.

```
                 ┌──────────────────────── IP65 box ─────────────────────────┐
  230 V AC ──►  │  5 V / 10 A PSU ──┬──► ESP32-S3-DevKitC-1 (5V pin)          │
                 │                   ├──► JSN-SR04T ×4 (5 V)                    │
                 │                   └──► 74AHCT125 level shifter (5 V)         │
                 │  ESP32 GPIO ──► trig/echo ×4 ──► sensors (cable to each bay) │
                 │  ESP32 GPIO13 ──► 74AHCT125 ──► LED data out                  │
                 └─────────────┬─────────────────────────┬──────────────────────┘
                   5 V + GND + data (per matrix, injected)│
                 ┌─────────────▼───┐  ┌─────────────▼───┐   ... ×4
                 │ 16×16 WS2812B   │  │ 16×16 WS2812B   │
                 │ bay B1 sign     │  │ bay B2 sign     │
                 └─────────────────┘  └─────────────────┘
```

Why 4 per node: short cable runs (sensors have a fixed 2.5 m lead), one PSU per node, one failure takes 4 bays down rather than 8, and `device_bay` makes adding a fifth node a provisioning step, not a code change. A 20-bay lot = 5 nodes.

## 3. Controller board

| Item | Spec | Status |
|---|---|---|
| Board | **ESP32-S3-DevKitC-1** (ESP32-S3-WROOM-1 module) | Model in hand **[BENCH]** — read the module marking: `N8` (8 MB flash, no PSRAM), `N8R8`, `N16R8` (8 MB PSRAM) |
| Firmware assumption | **No PSRAM** (ADR-007 risk 2). If the module has PSRAM it is a bonus, never a requirement | Fixed |
| Power in | 5 V on the `5V` header pin from the node PSU (on-board LDO makes 3.3 V). Not via USB in the field | Fixed |
| Status LED | On-board RGB (GPIO48 on v1.0, GPIO38 on v1.1 boards) — heartbeat blink, provisioning colour | **[BENCH]** check board revision |
| Reserved GPIO — never wire | 0, 3, 45, 46 (strapping); 19, 20 (native USB); 26–32 (flash); 33–37 (PSRAM on R8 modules — avoid on all variants so the firmware is identical) | Fixed |
| Safe GPIO used | 4, 5, 6, 7, 15, 16, 17, 18 (sensors); 13 (LED data, as v1); 14 (config/reset button); 8, 9 (I²C, spare for a ToF sensor test); 21, 47 (spare) | Fixed |

## 4. Pin map (the `channel → GPIO → bay` table ADR-008 requires)

`channel` is what the firmware publishes; the server maps it to a bay via `device_bay`. Bay labels below are the bench example only.

| Channel | Function | GPIO | Signal | Notes |
|---|---|---|---|---|
| 0 | Sensor trig | 4 | 3.3 V out, 10 µs pulse | |
| 0 | Sensor echo | 5 | 5 V in → divider → 3.3 V | 1 kΩ series from ECHO, 2 kΩ to GND, junction to GPIO |
| 1 | Sensor trig | 6 | | |
| 1 | Sensor echo | 7 | via divider | |
| 2 | Sensor trig | 15 | | |
| 2 | Sensor echo | 16 | via divider | |
| 3 | Sensor trig | 17 | | |
| 3 | Sensor echo | 18 | via divider | |
| 0–3 | LED data | 13 | 3.3 V out → 74AHCT125 → 5 V | One data line; the four matrices are chained in channel order 0→3 (256 LEDs each, 1,024 total) |
| — | Config / factory-reset button | 14 | input, internal pull-up, to GND | hold 10 s = wipe NVS (FR-DEV-05) |
| — | I²C SDA / SCL | 8 / 9 | 3.3 V | spare, for a VL53L1X bench comparison (ADR-001) |
| — | Status RGB | 48 or 38 | on-board | |

Sensor channels fire **sequentially with ≥ 60 ms spacing** (never all at once) — the 75° beam means neighbouring bays would hear each other's echo. 4 channels × 60 ms ≈ 4 readings/s per bay, well above FR-OCC-01's 1/s.

## 5. Sensor — JSN-SR04T (default; alternates bench-tested per ADR-001)

| Parameter | Value | Design consequence |
|---|---|---|
| Supply | 5 V (rated 3.0–5.5 V, but unreliable at 3.3 V) | Run at 5 V from the node rail |
| Current | ~30 mA active, 5 mA idle | 4 sensors ≈ 120 mA — negligible |
| Range / blind zone | 25 cm – 4.5 m / < 25 cm unreliable | Mount so an *empty* bay reads ≥ 1 m and an *occupied* bay reads ≥ 30 cm |
| Beam | ~75° wide | Sequential triggering; aim into the bay, not along the row |
| Echo logic level | 5 V | Divider on every echo line (GPIO is not 5 V-tolerant) |
| Trigger | 10 µs high; 3.3 V is enough | Direct from GPIO |
| Probe cable | 2.5 m fixed | Node box within 2.5 m of each sensor, or extend with shielded 2-core (community reports OK to ~10 m) **[BENCH]** |
| Rev | v2.0 / v3.0 boards differ; some have a mode resistor (UART vs trig/echo) | Use trig/echo mode; note the revision in the BOM when bought |

### Mounting options (choose on the bench, both must be supported by config)

| Option | Where | Empty reads | Occupied reads | Default thresholds | Pros / cons |
|---|---|---|---|---|---|
| **A. Pole, front-facing** (v1 style, indicator pole at the bay head, sensor at bumper height ~50 cm) | Aimed at the car's front | 2–4 m (the wall or next row) or no echo | 30–80 cm | occupied < 60 cm, free > 90 cm (§3 of requirements) | Cheap, uses the indicator pole; a person standing at the pole reads "occupied"; motorcycles may be missed |
| **B. Overhead** (ceiling or canopy, ~2.5–3 m, pointing down) | Centre of the bay | 2.5–3 m (floor) | 1–1.8 m (roof/bonnet) | occupied < 200 cm, free > 240 cm | Industry-standard; immune to pedestrians at the pole; needs a ceiling, longer cable, harder install |

"No echo" (timeout) must be treated as **free** in option A and **unknown** in option B — a firmware config flag, not a constant.

## 6. Indicator — 16×16 WS2812B matrix per bay (decided 15 Nov)

### 6.1 Electrical facts
- 256 LEDs × up to 60 mA (full white, full brightness) = **15.4 A per matrix**. That is the number to design *against*, not for.
- Our states are single colours (green / amber / red / blue) and patterns. A single colour at full brightness ≈ 20 mA/LED → 5.1 A per matrix. Still too much ×4.
- **Design rule:** firmware caps global brightness at **25 %** and patterns light **≤ 50 % of pixels**. Worst case per matrix ≈ 256 × 20 mA × 0.25 = **1.3 A**; budget **2 A per matrix** for margin and white-ish "unknown" tests. Four matrices = 8 A → **5 V / 10 A PSU per node**.
- The brightness cap is a **firmware constant with a hard upper bound** (ask-before item in CLAUDE.md): raising it past 40 % without re-rating the PSU is the one way to burn something.

### 6.2 Wiring rules (per matrix)
- **Power injection:** 5 V + GND into each matrix directly from the PSU terminals (18 AWG), not daisy-chained through the previous matrix.
- **Capacitor:** 1000 µF / 10 V across 5 V–GND at each matrix input.
- **Data resistor:** 330–470 Ω in series on the data line, close to the first LED.
- **Level shifter:** 74AHCT125 between GPIO13 (3.3 V) and the first matrix's DIN (5 V). v1 worked without one at short range; at > 1 m or with a 5 V-powered strip, 3.3 V data is marginal and causes random flicker. Rp 10k of insurance.
- **Data cable:** ≤ 2 m between matrices; twist data with GND; longer runs need a second shifter or a differential driver — a reason to keep bays per node at 4.
- **Common ground** between PSU, ESP32 and every matrix.

### 6.3 States → display (FR-IND-02; patterns are proposals, confirm on the bench)
| State | Colour | Pattern |
|---|---|---|
| `free` | green | solid fill at 25 % |
| `reserved_empty` | amber | solid, slow pulse (2 s) |
| `occupied_verified` | red | solid |
| `occupied_unverified` | red | diagonal stripes, or a "?" glyph — operator attention |
| `wrong_bay` | red | X glyph |
| `unknown` | blue | slow breathe, or "—" glyph |
| boot / provisioning | white border | until first state arrives |

The matrix's real advantage: it can show **glyphs and digits**. Use that — a bay number, a "?" — rather than only colour.

### 6.4 Alternative indicators — for Matthew's own research (not decided)

Matrices make a great bench sign and a poor 20-bay product: 20 × 2 A = 40 A of 5 V, five 10 A supplies, and ~Rp 3 M of LEDs just for indicators. Options to compare later:

| Option | Current per bay (worst) | Est. cost per bay [VERIFY] | Notes / research questions |
|---|---|---|---|
| **8- or 12-LED WS2812B ring** | 0.5–0.7 A full white; ~0.1 A in practice | Rp 15–25k | Same firmware, same data line, 4 rings per node on a 5 V/3 A adapter. Visible enough at 10 m? Needs a diffuser dome |
| **Single 5 V WS2811 "pixel" (12 mm) or 10 mm RGB LED in a lamp housing** | 60 mA | Rp 5–10k | Cheapest; one pixel = one bay; what the commercial guidance lights use (one red/green per bay) |
| **30 cm WS2812B strip segment (18 LEDs)** | ~1 A | Rp 20–30k | Good for a bar above the bay; easy to see from the aisle |
| **Matrix only at the entrance** as a lot summary ("FREE 12 / B3 B7 B9") | 2 A | reuse one v1 matrix | Keeps the matrices' strength (digits) where it matters; per-bay indicators become cheap |
| Commercial guidance light (red/green dome, 12/24 V) | 0.1 A | Rp 60–120k | Industrial look; needs a driver per lamp or a 24 V rail |

Questions to answer in that research: visibility at 10–15 m in daylight; weatherproofing (rings need a dome); total current per node; whether a 5 V rail over 10 m cable is viable or a 12/24 V rail + local buck converter is better; cost per bay at 20 bays.

## 7. Power

| Node load (4 bays, both roles) | Current at 5 V |
|---|---|
| ESP32-S3 DevKitC (Wi-Fi TX peaks) | 0.5 A |
| 4 × JSN-SR04T | 0.12 A |
| 4 × matrix at design cap | 8.0 A |
| **Total design load** | **≈ 8.6 A → 5 V / 10 A PSU** (LRS-50-5 class, ~Rp 100k [VERIFY]) |
| Same node with 4 LED rings instead | ≈ 1.0 A → 5 V / 3 A adapter |

Rules:
- One PSU per node, in the node box; **mains wiring and the 230 V side are done by an electrician for any real install**. The bench uses a 5 V adapter or a bench PSU.
- Fuse on the 5 V output (10 A) and a fuse per matrix feed (3 A).
- 18 AWG for 5 V runs up to 2 m at 2 A; thicker or shorter beyond that (voltage drop turns red into orange).
- No physical actuator (gate/barrier) exists in v2.0, so the safety discussion the brief requires for actuators is **not yet triggered**; the only hazards here are mains inside the box and LED current.

## 8. Enclosure and installation
- **Node box:** IP65 ABS, ~200×150×80 mm, cable glands for: mains in, 4 sensor leads, 4 matrix feeds. DIN-rail or standoff mounting for PSU and DevKitC.
- **Sensor mounting (option A):** on the indicator pole at ~50 cm height, aimed at the bay centre; bracket angle adjustable ±15°.
- **Matrix housing:** v1 enclosure reused; add a diffuser for daylight readability; mount at 1.8–2.2 m on the pole.
- **Wi-Fi:** node box within reach of the lot's access point; `rssi` in the heartbeat is the survey tool — below −75 dBm, move the AP or add one.
- **Labels:** every sensor lead and matrix feed labelled with `device_id/channel`; the same string appears in `device_bay`.

## 9. Bill of materials — one 4-bay node (estimates, Tokopedia, Nov 2026 [VERIFY])

| Item | Qty | Unit (Rp) | Line (Rp) | Have? |
|---|---|---|---|---|
| ESP32-S3-DevKitC-1 | 1 | 90–150k | 120k | ✔ v1 board (variant [BENCH]) |
| JSN-SR04T | 4 | 61–80k | 280k | — |
| 16×16 WS2812B matrix | 4 | 120–180k | 600k | ✔ 7 from v1 |
| 5 V / 10 A PSU (LRS-50-5 class) | 1 | 100k | 100k | — |
| 74AHCT125 | 1 | 10k | 10k | — |
| 1000 µF caps, 330 Ω, 1k/2k resistors, fuses | set | 40k | 40k | — |
| IP65 box + glands | 1 | 60–80k | 70k | — |
| 18 AWG cable, terminals, shielded 2-core for sensors | set | 60k | 60k | — |
| **Node total, buying everything** | | | **≈ Rp 1.28 M** | |
| **Node total, reusing v1 board + matrices** | | | **≈ Rp 560k** | |
| **Per bay (reusing)** | | | **≈ Rp 140k** | inside ADR-001's Rp 100–200k band |
| Per bay with new matrices | | | ≈ Rp 320k | above the band — the reason §6.4 exists |

Bench kit for the first bench session (M3): **one node, 4 sensors, 2 matrices** (not 4) → ≈ Rp 500k new parts. Optional for ADR-001's comparison: 1 × VL53L1X (~Rp 130k), 1 × HLK-LD2410 (~Rp 70k).

## 10. Bench test checklist (feeds the test plan)
1. Board variant read and recorded; `platformio.ini` board set; PSRAM absent/present noted.
2. Each sensor on the bench: distance vs reading at 30 cm, 60 cm, 1 m, 2 m, 4 m; timeout behaviour; crosstalk with two sensors 1 m apart firing simultaneously vs sequentially.
3. Hysteresis + hold with a hand/board moved in and out; a person standing still in the beam for 60 s.
4. Outdoor: sensor in light rain, in direct sun, at midday heat — 30 min each, log readings (ADR-001 risk 1).
5. Matrix: measure current at 25 % cap for each state; at 40 %; full white 100 % for 5 s (with the 10 A PSU only). Record the numbers in this document.
6. Data integrity: 2 m data cable with and without the 74AHCT125; count glitches over 10 min.
7. Power injection: far-end colour with and without injection.
8. Full chain (ADR-007 HIL): boot, provision, TLS connect, publish, indicator < 2 s, pull Wi-Fi, "unknown" after 30 s, restore, buffer flush.
9. VL53L1X and LD2410 alongside JSN-SR04T on the same bay (ADR-001 sub-decision); LD2410 with a static car for 10 min.

## 11. Open items

| # | Item | Where |
|---|---|---|
| H-1 | Board variant (N8 / N8R8 / N16R8) and DevKitC revision (status LED pin) | Bandung bench |
| H-2 | Sensor mounting A vs B; thresholds per option | Bench test 2–4 |
| H-3 | Sensor lead extension beyond 2.5 m — max reliable length | Bench |
| H-4 | 74AHCT125 needed or not at our cable lengths | Bench test 6 |
| H-5 | Matrix brightness cap value (25 % proposed) and measured current | Bench test 5 |
| H-6 | Indicator alternative for the 20-bay product (§6.4) | Matthew's research; later ADR |
| H-7 | Motorcycle bays: does option A detect a motorcycle? | Bench (ADR-003) |
| O-1 | Are the two red patterns driver-visible? (requirements) | With H-5 |

## Sources
- ESP32-S3 strapping/reserved pins: https://esp32.co.uk/esp32-s3-devkitc-1-pinout/ ; https://docs.espressif.com/projects/esp-idf/en/v5.1.6/esp32s3/hw-reference/esp32s3/user-guide-devkitc-1.html ; https://www.stack-junkie.com/blog/validating-esp32s3-devkit-before-you-build
- JSN-SR04T electrical (5 V, 30 mA, 4.5 m, 25 cm blind zone, echo divider): https://www.rcscomponents.kiev.ua/datasheets/JSN-SR04T.pdf ; https://tinkered.ai/components/jsn-sr04t ; https://shillehtek.com/blogs/shillehtek-product-manuals/jsn-sr04t-waterproof-ultrasonic-distance-sensor-arduino-esp32-manual ; https://protosupplies.com/product/jsn-sr04t-v3-0-waterproof-ultrasonic-range-finder/
- WS2812B current (60 mA/LED), injection, capacitor, resistor, level shifting: Adafruit NeoPixel Überguide (standard reference; re-check at build)
- Prices: ADR-001 (Tokopedia, Nov 2026); others estimated [VERIFY]
