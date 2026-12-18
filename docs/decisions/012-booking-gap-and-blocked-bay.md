# ADR-012 — Booking blocks, the gap between bookings, and what happens when a bay is blocked

**Status:** ACCEPTED — 10 Dec 2026
**Date:** 10 Dec 2026
**Deciders:** Matthew (decision), Claude (options and recommendation)
**Amends:** ADR-006 (push notifications), ADR-008 (state machine, `bay`, `reservation` and `app_user` fields), `requirements.md` FR-RES-02/03/06/08, FR-CHK-02/03/04, FR-NTF-01/02 and the out-of-scope list

## The problem, as a story

Ani has B2 until 10:45. Budi has B2 from 11:00. Ani is still parked. Today's rules would accept Budi's scan and record him as parked, because the sensor only knows that *a* car is there, not whose.

## Decisions

### 1. What a booking promises
A place in the lot, normally the bay you chose.

### 2. Time blocks of 15 minutes (Matthew's idea)
- Bookings start and end on :00, :15, :30 or :45. Length, gap and extensions are whole blocks. Minimum 2 blocks (30 min).
- The database stores normal start and end times, not a row per block. The block size is the same for every lot in v2.0.
- **Only bookings use blocks.** Reminders, flags and timers run on exact minutes.
- **Park now:** a booking made at 10:52 starts at 10:45, but the 10-minute check-in clock starts at 10:52. Counted from 10:45, a driver could have less than no time left.

### 3. One shared gap between two bookings on the same bay (Matthew's idea)
- Default 15 minutes. A building can choose 15, 30, 45 or 60. Never 0: early check-in opens 15 minutes before the start, so two drivers could both have a right to the bay.
- The gap is saved with each booking, so a changed setting affects new bookings only.
- It ends at once if the driver checks out early or the booking is missed.
- A driver can extend until the gap before the next booking.

### 4. Timeline
| When | What happens |
|---|---|
| 10 min before the end | Reminder on the current driver's phone |
| End (10:45) | The next driver may check in if the bay is empty; the sign turns amber |
| End + 10 min (10:55) | Car still there: `overstay` flag, operator alerted, driver notified. The bay stays `occupied_verified` |
| Next start − 5 min (10:55) | Bay still blocked: the next driver is moved. Sooner if he scans at the blocked bay |

### 5. Check-in
A check-in counts only after the sensor has seen the bay empty since the last booking. A refused scan does not change the bay's state.

### 6. Moving a driver
- Automatic, **once** per booking, and he is told at once. He keeps the new bay even if the old one becomes free.
- The new bay must be: the same kind (disabled stays disabled), empty, its sensor online, and free for the whole booking plus the gap. It is held for him.
- Sorted by the driver's own setting, "If we have to move you, what matters most?": near the same lift, stairs or entrance (default) / same floor / closest to my bay.
- It does not matter whose car blocks the bay.

| If | Then |
|---|---|
| The sensor saw the bay empty, then a new car | Ask the driver "is this you?" first |
| The sensor is offline | No automatic move; he can tap "my bay is taken" |
| No suitable bay, or the new bay is blocked too | Alert the operator; he waits or cancels without a no-show |

### 7. Long overstays
The gap does not solve these; moving the next driver does. For the overstaying driver v2.0 reminds, flags and records. The operator handles the rest. No fines (payments are out of scope, ADR-003).

While an overstaying or unbooked car is in a bay, that bay cannot be booked for a start within the next hour [TUNE].

### 8. Push notifications
In v2.0, through Google FCM, used only to deliver messages. Rules and data stay in our backend. It uses a new Firebase project, not the v1 one. Android 13+ turns notifications off until the user allows them, so the app also shows "your bay changed" on its main screen.

## New fields
`bay.floor`, `bay.access_point` (nearest lift, stairs or entrance), `reservation.blocked_until`, `reservation.moved_from_bay_id`, `bay_state.overstay`, `app_user.move_preference`, and a push token per device.

## Rejected options
- **Switch an overstaying bay to `occupied_unverified`** (the earlier proposal): we know whose car it is.
- **15 minutes before and 15 after each booking:** 30 minutes lost between bookings; one shared gap does both jobs.
- **Free start and end times (as v1):** more odd leftovers between bookings, and gaps under 15 minutes become possible.
- **One fixed sorting order:** drivers differ (Matthew).
- **General dynamic reallocation:** still out of scope; only a blocked bay triggers a move.

## Checked
A small script (10 Dec) tried gaps of 0 to 60 minutes with and without blocks. With blocks, only a gap of 0 gives two drivers a right to the same bay or moves someone before the first driver is flagged.

## Open risks
1. Cost: with 2-hour bookings about 11 % of a full bay's day goes to gaps, with 1-hour bookings 20 %.
2. Five minutes' warning and the one-hour rule are guesses until the bench run.
3. Push can arrive late or be switched off; the in-app message is the fallback.
4. In a full lot, the operator is the only fallback.
