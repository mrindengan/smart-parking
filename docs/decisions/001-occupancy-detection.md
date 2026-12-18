# ADR-001 — Occupancy detection method

**Status:** ACCEPTED — 14 Nov 2026
**Date:** 14 Nov 2026
**Deciders:** Matthew (decision), Claude (options and recommendation)

## Context

v1 derived occupancy from reservation state and QR check-in. A car parked without a reservation showed green; a reserved-but-absent driver showed red. Matthew flagged this as the project's main weakness. v2 targets fixed-population buildings (residential, office, campus), any lot, deployed as a product. Budget per slot is not fixed; backend must run free-tier now and be portable later. Matthew's strengths are embedded/IoT; ML experience is coursework-level; the learning goal is system design.

## Options

### A. Per-slot distance sensing, shared controller
One sensor per bay (mounted on the indicator pole aimed into the bay, or overhead), 4–8 bays wired to one ESP32-S3 node. The node debounces readings and publishes occupancy events. Candidate sensors, to be bench-tested:
- **Ultrasonic JSN-SR04T** (waterproof probe, 25 cm–4.5 m) — ~Rp 60–80k on Tokopedia.
- **ToF laser VL53L1X** (up to 4 m, I²C) — ~Rp 130k with weather cover. 940 nm IR; range drops in direct sunlight — outdoor use needs testing.
- **24 GHz mmWave HLK-LD2410** — ~Rp 65–90k. Weather-tolerant, but it is designed to detect *humans* via micro-motion; whether it reliably reports a fully static car is **unverified** and must be bench-tested before it is a real option.

### B. Camera + computer vision
One or more fixed cameras looking down on the lot; a YOLO-class model on an edge box marks each bay occupied/free. Seeed's reference deployment recommends ≤30 bays per camera, mounting high and looking down, and ≥30 lux at night; it lists wide-angle distortion, straddling vehicles, puddle reflections and moving shadows as failure modes. Edge hardware: Jetson Orin Nano class (~Rp 4–6 M), Raspberry Pi 5 + AI HAT (~Rp 2–3 M), or an ESP32-S3 camera module running a tiny model for very small lots (a 2025 campus prototype reported ~97% accuracy under its own conditions). Camera ~Rp 0.5–1.5 M each.

### C. Keep trust-the-reservation, add attendant override
No detection hardware. Occupancy = reservation + QR, plus a staff screen to mark a bay occupied/free by hand. Cheapest, and honestly what many small lots do.

## Trade-offs

| Criterion | A. Per-slot sensor | B. Camera + CV | C. Reservation + override |
|---|---|---|---|
| **Cost per slot** (20-slot reference) | ~Rp 100–200k (sensor, cable, share of node + enclosure) | ~Rp 150–300k (one camera + edge box amortised over 20 bays); drops with more bays, rises sharply for small lots | ~Rp 0 |
| **Accuracy / reliability** | Distance is unambiguous; industry ultrasonic ~97% in controlled settings. Outdoor risks: temperature drift, rain on probe, a person standing in the bay. Needs hysteresis + debounce. | Industry benchmarks range from 77% (early image recognition) to vendor claims of 99%. Very sensitive to lighting, occlusion, mounting geometry and per-site calibration. | Measures intent, not presence. Known failure mode is the reason for this decision. |
| **Security / privacy** | Sensor data is a distance number. No personal data at the edge. | Captures people and plates. PDP Law implications, retention rules, "camera obscured" alarms. Processing on the edge mitigates but does not remove it. | Minimal. |
| **Complexity** | Firmware: read N sensors, filter, publish. Hardware: wiring per bay, weatherproofing. Well within Matthew's background. | A third codebase (Python/ML), dataset collection, model selection, per-site calibration, edge-box ops. Highest. | Lowest. |
| **Learning value for system design** | High: sensor fusion with reservation state yields a real state machine (free / reserved_empty / occupied-reserved / occupied-unreserved); debounce, offline behaviour, device identity, OTA — all first-class design problems. | High, but mostly *ML engineering*, which is not the stated goal and is Matthew's weakest area. | Low. |
| **Fit for target buildings** | Good: small–medium lots, fixed population, poles already in the design. | Good for large open lots; overkill and expensive below ~20 bays. | Acceptable only where staff are always present. |
| **Reuses v1 hardware** | Yes — same ESP32-S3 class node drives both the matrix and the sensors. | Partially (indicator only). | Yes. |

## Recommendation: **A**, with the occupancy *source* made pluggable

Reasons:
1. It fixes the actual weakness with technology Matthew can reason about, test on a bench, and debug with a multimeter — matching his strengths while the *new* learning (state machines, offline handling, device trust, server-owned rules) lands exactly on system design.
2. Per-slot sensing fits the chosen building types and the cost band without committing to a number yet.
3. No cameras means no personal data at the edge; the privacy problem stays confined to the backend where it already exists (plates).
4. Architecturally, the backend should accept an **occupancy event with a `source` field** (`sensor | camera | manual | reservation`). Option C's manual override then comes for free as a fallback, and Option B can be added later as another source without redesign. The decision is "sensor first", not "sensor forever".

Honest weak points of A: outdoor ultrasonic needs real testing (rain, heat, a motorcycle in a car bay); wiring N sensors per node is labour at install time; a pedestrian lingering in a bay reads as occupied until debounce clears. None of these is fatal; all of them are good test-plan material.

**Which specific sensor** (ultrasonic vs ToF vs mmWave) is a **low-stakes sub-decision**: propose "JSN-SR04T as default, bench-test VL53L1X and LD2410 alongside it when the kit is in hand", Matthew confirms.

## Decision

**Option A.** Per-slot distance sensing is the authoritative occupancy source for v2. Occupancy events carry a `source` field (`sensor | camera | manual | reservation`); when sources disagree, **sensor wins**. Manual override (Option C) is retained as a fallback source. Computer vision is **not** used for detection; it is scoped to *validation* in ADR-002.

Sub-decision (low-stakes, confirmed): JSN-SR04T ultrasonic is the default candidate; VL53L1X and LD2410 are bench-tested alongside it when the hardware is available in Bandung. The chosen sensor is recorded as an amendment here.

## Rejected options

- **B. Camera + CV for detection.** Rejected for detection because accuracy depends heavily on per-site calibration and lighting, it adds a third codebase and an ML data problem before the product works, and it puts personal data at the edge. Matthew's interest in CV is preserved by redirecting it to validation (ADR-002), where a camera's strengths (identity at a chokepoint) fit.
- **C. Reservation + override only.** Rejected as the primary source because it measures intent, not presence — the exact weakness this decision exists to fix. Kept as a fallback source.

## Open risks

1. **Outdoor ultrasonic behaviour** (rain on the probe, heat, humidity) is untested on our hardware. Mitigation: bench test in Bandung; hysteresis and debounce in firmware; ToF/mmWave as alternates.
2. **LD2410 may not detect a fully static car** (designed for human micro-motion). Mitigation: it is an alternate, not the default; test before relying on it.
3. **Pedestrians or motorcycles in a bay** read as occupied. Mitigation: debounce window; combine with reservation state; accept as a known limitation in the requirements doc.
4. **Install labour**: one sensor plus cable per bay. Mitigation: group bays per node; document wiring in the hardware spec.
5. **Hardware is 200 km away.** Mitigation: firmware developed against a simulated sensor first; bench test when Matthew is back in Bandung.

## Sources
- SFpark / industry accuracy benchmarks: https://arxiv.org/pdf/1902.07401
- Sensors vs camera overview: https://parklio.com/en/blog/parking-space-detection-sensors-vs-camera-comparison-review
- Ground-sensor technology comparison: https://bg.farnell.com/smart-parking-solutions-the-iot-sensors-space-race
- Ultrasonic ~97% indoor: https://blog.parkingboxx.com/technology/parking-occupancy-sensors-explained
- Camera deployment constraints (≤30 bays, ≥30 lux, failure modes): https://wiki.seeedstudio.com/solutions/edge-parking-occupancy/
- ESP32-CAM campus prototype (~97%): https://filkom.ub.ac.id/project/?p=660
- LD2410 characteristics: https://www.atomic14.com/esp32/sensors/hlk-ld2410/
- Prices (Tokopedia, Nov 2026): JSN-SR04T Rp 61–80k; VL53L1X with cover Rp 130k; LD2410 Rp 65–90k
