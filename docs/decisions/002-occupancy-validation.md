# ADR-002 — Occupancy validation (is the *right* vehicle in the bay?)

**Status:** ACCEPTED — 14 Nov 2026
**Date:** 14 Nov 2026
**Deciders:** Matthew (decision), Claude (options and recommendation)
**Related:** ADR-001 (detection)

## Context

ADR-001 makes per-slot sensors the source of truth for *presence*. Sensors cannot tell whether the vehicle in a bay is the one that reserved it. "Someone is in my reserved spot" is the everyday complaint in residential and office lots. Matthew wants computer vision in the project for learning reasons, and proposed using it for exactly this: validating that the correct car (plate, colour) occupies the reserved bay.

## Options considered

### 1. Plate reading from the bay/overhead camera
A lot-wide camera reads the plate of the car in each bay.
**Rejected.** ALPR works head-on, close, and ideally with IR illumination. From a pole covering many bays the plate is at a steep angle, 15–30 m away, and often hidden by the neighbouring car. Per-bay plate cameras fix the geometry and destroy the budget.

### 2. Colour matching from the bay camera
Compare detected car colour to the registered vehicle colour.
**Rejected as a standalone signal.** Lighting, shadows and wet paint shift colour, and a large share of the fleet is white, black or silver. Kept only as a weak tie-breaker inside option 3.

### 3. Validation ladder (chosen)
Cheapest rung first; each rung adds confidence, none is required for the system to work.

| Rung | Mechanism | CV? | When |
|---|---|---|---|
| **1. Check-in correlation** | Sensor reports bay occupied. If no QR/app check-in for that bay arrives within *N* minutes, state → `occupied_unverified`; operator is flagged. If a check-in arrives from a driver whose reservation is for *another* bay, state → `wrong_bay`. | No | v2.0 |
| **2. Entrance ALPR** | One head-on camera per entrance reads plates where ALPR actually works. Plate is matched against registered vehicles. Backend correlates "registered vehicle entered at *t*" with "bay became occupied at *t + δ*"; check-in confirms, mismatch flags. Unregistered plates → `visitor` event. | Yes | CV track, after v2.0 |
| **3. Colour tie-breaker** | Only inside rung 2, when two candidate vehicles entered within the same window. | Yes | With rung 2 |

The entrance camera emits the **access-control event** (`vehicle X seen at entry Y at t`) already planned as the extension point for a possible barrier (see discovery notes §4). One camera, two future uses.

## Why the ladder

- Puts each sensor where its physics is strongest: distance sensors for *presence per bay*, cameras for *identity at a chokepoint*.
- Rung 1 delivers most of the product value with zero new hardware and no ML. It is the state machine from ADR-001 (free / reserved_empty / occupied_verified / occupied_unverified / wrong_bay) made useful.
- Rung 2 is a well-bounded CV problem: fixed camera, fixed angle, one object class (plates), a clean metric (read accuracy against registrations), and a real local dataset to build. That is better ML-engineering learning than running a generic detector.
- Indonesian ALPR is an active research area with usable starting points: YOLO-family detectors dominate plate localisation here; recent work reports ~97% plate-detection mAP@50 with a data-centric pipeline and TrOCR for characters; UGM work shows YOLOv5n + TRBA trained on campus CCTV across sunny, overcast and moderate-rain conditions; a public Kaggle "Indonesian Plate Number" dataset exists for a first baseline.

## Consequences

- The data model must carry: `vehicle.plate`, `vehicle.colour` (optional), occupancy states beyond occupied/free, and an `access_event` table with `source = camera | manual | gate`.
- Privacy load increases at rung 2: plates of *non-registered* visitors are captured. Requirements doc must define: lawful basis (registration consent for members; signage and short retention for visitors), retention for raw frames (default: do not store frames, store plate string + timestamp only), and operator access rules.
- The CV track can start offline in Cilegon with public datasets; it needs one camera and one entrance only when it goes to shadow mode.
- Rung 2 is promoted to a trusted signal only after a shadow period against rung-1 check-ins meets a threshold Matthew sets (proposed: ≥95% correct matches over two weeks).

## Open risks

1. **Indonesian plate variety**: black/white, white/black, red (government), green (free-trade zone), two-line motorcycle plates, custom fonts. Dataset must cover the building's actual fleet.
2. **Entrance geometry at a real site** (angle, lighting at night, two-way traffic) may force a second camera or IR illuminator. Budget per entrance TBD in the hardware spec.
3. **Timing correlation is probabilistic**: two cars entering 30 s apart and parking simultaneously is ambiguous. Rung 1 (check-in) resolves it; rung 3 (colour) helps; the system must be comfortable saying "unverified".
4. **Scope creep**: ALPR can grow into billing, blacklists, visitor management. Out of v2 unless a later ADR says otherwise.

## Sources
- Indonesian ALPR, data-centric pipeline, YOLOv11m + TrOCR: https://sistemasi.ftik.unisi.ac.id/index.php/stmsi/article/download/6697/1353
- UGM ANPR under sunny/overcast/rain, YOLOv5n + TRBA on campus CCTV: https://journal.ugm.ac.id/ijeis/article/download/91555/39101
- Indonesian plate detection with Gaussian YOLOv7, plate-format post-processing: https://jiki.cs.ui.ac.id/index.php/jiki/article/view/1320/537
- Kaggle "Indonesian Plate Number" dataset (cited via UGM thesis): https://www.kaggle.com/datasets/imamdigmi/indonesian-plate-number
- Camera deployment constraints and failure modes (Seeed reference): https://wiki.seeedstudio.com/solutions/edge-parking-occupancy/
