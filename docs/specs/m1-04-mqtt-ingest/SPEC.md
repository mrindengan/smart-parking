# SPEC: slice M1-04, Sensor messages in, the right sign out

**Status:** approved by Matthew on 2 Jan 2027; session 1 of 2 is built (§11). Two rounds of spec attack are worked in (21 and 12 findings, §13). Decisions D1 to D13: §12.
**Sources:** `docs/milestone-1.md` §4 row 4, ADR-007, ADR-008, ADR-014, ADR-015, `docs/interfaces.md` part A, `docs/architecture.md` §4 to §6, SPEC m1-03 (§4, §11 items 1, 2, 3 and 14), SPEC m1-02 (§11 items 1 and 8), `docs/edge-cases.md` (EC-12, EC-19, EC-22), O-9.
**Everything here is provisional (P-1).** §12 has a checkpoint and a signal for each decision.

## In plain words

Slice 3 can say which sign belongs to a list of facts. This slice brings it to life: a sensor reports a car, the server writes it down, works out the sign and sends it to the lot. And Matthew can click it himself.

```
 pretend sensor ──"car on channel 1"──► broker ──► server ──► 1. write it in the diary
 (later: the ESP32)                  (post office)            2. work out the sign (slice 3)
                                          │                   3. save the sign
 pretend sign  ◄──"B2 is red"─────────────┴───────────────────4. send it
```

**Ani parks in B2, step by step**

1. The sensor sees a car for 3 seconds and sends one message: "channel 1: car".
2. The broker keeps the message until the server confirms it.
3. The server writes the message in the diary, and only then confirms it.
4. It reads the diary of B2, asks `decide` for the sign, saves the sign and sends it.
5. The sign above B2 changes, less than 2 seconds after the car was seen.

**What can go wrong, and what people notice**

| What fails | What a driver or staff notice | Why it is not worse |
|---|---|---|
| a message arrives twice | nothing | it counts once |
| a message is lost | the sign is wrong for at most 30 seconds | every 15 seconds the sensor also says what it sees now |
| the sensor has the wrong time | nothing | the sensor also sends its stopwatch, and the server works out the right time |
| the sensor or its Wi-Fi is away | blue after 60 seconds | saved messages come later, with their real time |
| the server is away | all signs blue after 60 seconds, the booked ones too | the broker keeps the messages |
| the database is away | the same as "the server is away" | nothing is confirmed, so the broker sends it again |
| the broker restarts | nothing; blue when it takes longer than 30 seconds | everybody connects again without help. Messages that were waiting are gone; the sensor's next reports repair the colour |
| one bay cannot be worked out (loose wire, mistake in our code) | only that bay is blue | the other bays go on |

**The main idea: first write it down, then think.** Rules and numbers can change later. A day that we did not save is gone.

## 1. Goal

A message from a (pretend) sensor gives the right sign within 2 seconds. It still gives the right sign after a double, late or lost message, a wrong clock, and a restart of the sensor, the server, the broker (one limit: M33) or the database. Matthew can try all of this on a page with four bays.

## 2. Check command

From `backend/`, with Postgres **and now also Mosquitto** running (`docker compose up -d postgres mosquitto`):

```
uv run ruff check . && uv run ruff format --check . && uv run python -m pyright && uv run python -m coverage run -m pytest && uv run python -m coverage report
```

**The slice's own Verify** (`docs/milestone-1.md`): run the pretend sensor with "B2 car"; `mosquitto_sub -v -t 'lots/+/bays/+/state'` shows `occupied_unverified` with a higher `sv`; `/healthz` says `ok`.

**Matthew's own check:** `uv run python -m tools.pretend_lot`, open `http://127.0.0.1:8001`, click "car comes" at B2.

## 3. Rules and examples

**People:** Ani booked B2 from 09:00 to 11:00. Budi has the next booking there. Dewi has no booking. A stranger is a driver we know nothing about. In this slice a test writes bookings and scans straight into the database; making them through the API is slices 6 and 7. "Look" means: read the facts of a bay, ask `decide`, save the answer.

### 3.1 A normal day

| # | WHEN | THEN |
|---|---|---|
| M1 | nobody booked B2; 10:00 Dewi parks there | one new line in the diary; B2 is `occupied_unverified`, its `sv` is one higher; the message with the new sign is out within 2 s and stays at the broker (retained); B1, B3 and B4 are not touched; staff hear nothing |
| M2 | 10:40 Dewi leaves | `free`, `sv` one higher |
| M3 | Ani parks in B2 at 09:02 and does not scan | 09:02 `reserved_empty`; between 09:12 and 09:13 `occupied_unverified` and one saved alert `unverified`. She scans at 09:20: at the next look (at most one minute later) `occupied_verified`, and the alert has an end time |
| M4 | a sign is switched on later | the broker gives it the last sign of every bay at once; it shows them as soon as it has heard the server (M47, M49) |
| M5 | the sensor starts for the first time | its first heartbeat comes at once and says what every channel sees: all four signs go from blue to the right colour |
| M6 | the sensor says "car" twice in a row, as two different messages | two lines in the diary; the sign, `since` and `sv` stay the same; nothing is sent |

### 3.2 The diary

| # | WHEN | THEN |
|---|---|---|
| M7 | the same message arrives twice (same sensor, same start, same `seq`) | one line in the diary; the sign and `sv` do not change; both copies are confirmed |
| M8 | the sensor restarts and counts `seq` from 1 again | a new line: the start number (`boot_id`) is different, so it is not a double |
| M9 | a message that cannot be read: not JSON, a field missing, channel 9, a time before 1970. Or a message from a sensor we do not know, one that is `disabled`, one in another lot, or for a channel without a bay | nothing in the diary, no sign changes; one log line with the reason and how often this happened since the start; the message is confirmed; the next message works normally |
| M10 | a message has an extra field we do not know | accepted, the field is ignored (`interfaces.md` §1) |
| M11 | the database stops; Ani's car leaves at 10:00; the database is back at 10:03 | the message was not confirmed, so the broker sends it again; the line says 10:00; the sign is right within 25 s after the database is back |
| M12 | the line is saved, and then working out the sign fails | the line stays and the message is confirmed; the server tries again at the next look at all bays (at most one minute); a failure at B2 does not stop B1, B3 and B4. After two failed looks in a row B2 is sent as `unknown`: in doubt never green (D11). Right after a connect one failed look is enough, because the saved colour may be old (M47). The first look that works gives the right colour back |
| M13 | saving one message fails for a reason that will not go away (a mistake in our code) | the whole message goes to the log as an error, it is confirmed, and the server goes on. Otherwise the broker would send it for ever and the whole lot would stop |

**Known limit:** whoever can reach the broker and knows a sensor's name can send a false message. Today only programs on the laptop can reach it (D7).

### 3.3 Clocks

Times in the diary are always the **server's** time. The sensor sends two times with every message, just as it has them: its internet time (`ts`) and its stopwatch (`uptime_s`, the seconds since its start). Both are saved. The server works with the stopwatch, and uses the internet time to check it (§4.2 item 3, D4).

| # | WHEN | THEN |
|---|---|---|
| M14 | the clock is right; messages take 0.1 to 2 s | the time in the diary is at most 2 s off |
| M15 | the sensor's clock is 4 minutes ahead; a stranger leaves B2 at 08:58, Ani parks at 09:00 and scans at 09:01 | the diary says 08:58 and 09:00; `occupied_verified`; one log line: "the clock of nd-0001 is 240 s ahead" |
| M16 | only the sensor's Wi-Fi is away from 10:00 to 10:20; Ani (verified) leaves at 10:05, a stranger parks at 10:15 | 10:20 both lines with their real times; `reserved_empty`; 10:25 `occupied_unverified` and an alert (R39) |
| M17 | a power cut from 10:00 to 10:05; the sensor has no internet time until 10:21, but reaches the broker at 10:20; Ani leaves at 10:08, a stranger parks at 10:15 | the same real times, although the sensor's clock says 1970 |
| M18 | the sensor never gets the internet time | all times are right: the stopwatch needs no internet |
| M19 | the sensor's clock jumps while it runs: from 1970 to now, or 4 minutes back | the messages before and after the jump both have the right time |
| M20 | one heartbeat is 8 s late | nothing changes: the smallest result of the last five heartbeats counts |
| M21 | the calculation gives a time later than the arrival | the arrival time is used: nothing is reported before it happened |

Tried on 31 Dec with ten such stories: the largest mistake was 0.7 s. The way that was here before the spec attack (correct the internet time with the heartbeats) was up to 12 minutes off in M17.

**Compared (2 Jan 2027):**

| Who | How they find the real time | For us |
|---|---|---|
| Linux system log (systemd journal) | saves both times, and the number of the start | the same idea |
| `data-exporter` (open source, collects data from devices) | saves "time since the start"; once the real time is known: start moment = now minus uptime | the same calculation, done on the device |
| Segment, Airship (app statistics) | the message also says when it was *sent*; time = arrival minus (sent minus happened) | needs no heartbeat, but assumes that sending and arriving happen at the same moment. Wrong by the whole waiting time when the broker kept the message (M30) |
| Memfault (service for devices) | the device's own clock, not corrected; without one the arrival time | wrong in M15 and M16 |

Taking the sample that travelled fastest (M20) is also what internet time itself does (RFC 5905 §10: 8 samples, sorted by delay).

### 3.4 What a heartbeat tells us

| # | WHEN | THEN |
|---|---|---|
| M22 | one quiet hour | about 240 saved heartbeats, no new line in the diary, nothing sent to the signs |
| M23 | Ani is parked and verified; a power cut of 5 minutes; the first heartbeat says "car" | blue during the cut, then `occupied_verified` again (R13). The time of this reading is "not known" |
| M24 | **R46, new bay rule.** Dewi's car left at 08:40 and the sensor saw an empty bay until 10:05; power cut; Budi (booked 10:00) parks in the dark; 10:07 the sensor says "car"; 10:08 Budi scans | 10:07 `reserved_empty`, 10:08 `occupied_verified` for Budi. When the bay had been *seen* empty for only 10 s before the cut: 10:07 `occupied_unverified`, it may still be the old car |
| M25 | **R46, the other side.** Here Ani booked until 10:00. Her car left during a power cut; the first heartbeat at 10:07 says "empty"; Budi (booked 10:30) parks at 10:30 and scans at 10:31 | `occupied_verified` for Budi: the bay was seen empty for 23 minutes. When that heartbeat comes at 10:29:50 and his car at 10:30:00: `occupied_unverified`, also after his scan |
| M26 | Dewi parks, but the message is lost | the sign is red after at most 30 s: the first heartbeat that misses something does not count (M27), the second does; the diary line is marked `repair` and has the time of the first heartbeat that said so, and the log says how many messages are missing |
| M27 | a heartbeat overtakes a message: it says "my last message was number 8", and the server has only number 7 | this heartbeat does not count. Number 8 arrives: a normal line, no repair. If the next heartbeat also says that something is missing, it does count |
| M28 | the sensor is not heard for 60 s | `unknown` between 60 and 65 s; after the next heartbeat the right colour again; staff do not hear an old alert a second time |
| M29 | the sensor's Wi-Fi is away from 09:01 to 09:20; Ani parks at 09:03, drives out at 09:08 and is back at 09:15 | her booking is never `missed`; at 09:20 `reserved_empty`, and she has until 09:25 to scan |
| M46 | a power cut from 10:00 to 10:05, but the Wi-Fi is only back at 10:07; Ani (verified) left at 10:03; the sensor starts at 10:05 and sees an empty bay; a stranger parks at 10:06 | the server gets only "car at 10:06", and still knows that the bay was empty at 10:05: a change to "car" can only come after "empty". So it is not Ani's car: `reserved_empty`, and an alert at 10:16 |

**Known limit until slice 6 (D13):** the server restarts from 09:09:50 to 09:10:15 and Ani parks at 09:09:55. Her message arrives after her 10 minutes, so her booking counts as `missed`, and her scan at 09:11 does not help. M29 protects her only when the silence is 60 s or longer. Played on 2 Jan with the real rules: it also happens **without** a restart, when she parks at 09:09:59 and her message arrives at 09:10:01. Slice 6 solves it, where `missed` is saved for the first time (§14 item 5).

### 3.5 The server, the broker, the database

| # | WHEN | THEN |
|---|---|---|
| M30 | the server is stopped at 10:00; Dewi's car leaves at 10:02; the server starts at 10:05 | the line in the diary says 10:02; the signs were blue from 10:01; the right colours are back within 20 s after the start |
| M31 | the server restarts within 30 s, while Ani's alert is open | no sign turns blue, `sv` goes on counting, staff hear nothing new, there is no second alert line |
| M32 | the broker restarts | sensor, server and signs connect again without help (after 1, 2, 4 … at most 60 s); the server sends the sign of every bay again; `/healthz` says `broker: false` in between. Messages that were waiting for the server are gone: the broker keeps them only in memory (D12, M33) |
| M33 | the broker restarts or crashes and has forgotten everything, and Dewi parks before the server is connected again | the message is lost; a heartbeat repairs the sign (M26). When only "Ani left" is lost and "a stranger came" arrives, the server sees the swap: "car" after "car" with a number missing in between means that an "empty" was lost (§4.2 item 5). **Known limit:** when *both* messages are lost, the heartbeat says "car" as before, and nobody can see that it is another car. The log says that messages are missing |
| M34 | everything works | the server says "I'm alive" every 15 s. `/healthz`: `ok`, and `last_event_age_s` is the number of seconds since the last message of any sensor |
| M35 | the server runs, but cannot write to the database, or the database does not have the newest migration | no "I'm alive": 60 s after the last one, all signs are blue, the booked ones too |
| M36 | the server was away for 5 minutes | it is written down: the last sign of life before, and the new start. So the days with a gap longer than a minute can be counted |
| M47 | a sign is switched on, or its Wi-Fi was away, while the server is away | it stays blue until it hears "I'm alive". So a blue sign can never go back to an old green |
| M49 | a sign is switched on while the server works | it says `boot`, and the server answers at once with "I'm alive": the right colours within 2 s after connecting. Is that answer lost? Then the next regular one counts (at most 15 s) |
| M48 | a sensor with a loose wire says "car", "empty", "car" … all day | with more than 300 changes to read, only those since the bay was last empty for 30 s are read, also when that is less than a day ago and also during a booking. Still more than 300: that bay is `unknown`, with a line in the log. So the wire is repaired at 09:40 and the bay is empty: the colour is back between 09:40:30 and 09:41:30, although Ani has booked it from 09:00 to 11:00. (She may have to scan again: what the broken sensor said before is not read.) Only readings that differ from the one before count towards the 300. The other bays go on as normal. Without a limit, one look would take 2 s at 1,000 readings, and one bad sensor would hold up the whole lot (D11). **Known limit:** this protects the server, it does not detect a loose wire: until the limit is reached (15 minutes or more) the sign jumps between green and red |

### 3.6 How far back we read

| # | WHEN | THEN |
|---|---|---|
| M37 | an ordinary bay | read back to the last quiet moment that is at least one day ago |
| M38 | Dewi's car has been in B2 for three days without moving | still `occupied_unverified`: read back to before it came |
| M39 | Ani overstays for two days | still `occupied_verified` with `overstay`: her booking and her scan are still read |
| H5 | any made-up story of three days | reading back to the quiet moment gives the same sign as reading everything. Found while planning: in 4,923 looks 24 answers differed (0.5 %); 13 were an alert about a scan of days ago (R44), 10 only the list of old missed bookings, 1 was the mistake that R46 repairs. So H5 compares everything except these two. Any other difference becomes a row here |

**Quiet moment:** the bay has been empty for 30 s or more, nobody's booking or check-in window is running, no staff sign is set, and the sensor is heard.

### 3.7 The pretend parking lot (the page)

| # | WHEN | THEN |
|---|---|---|
| M40 | Matthew clicks "car comes" at B2 | within 2 s B2 is red with "whose car?"; "car leaves": green |
| M41 | he looks below the bays | the last ten things that happened, in plain words with the time, for example "10:00:03 the server says: B2 is red" |
| M42 | "power cut" and, 90 s later, "power back" | blue after 60 s, and the right colour within 2 s after "power back" |
| M43 | "sensor's Wi-Fi away", a car comes, "Wi-Fi back" after 30 s | the sign changes only after "Wi-Fi back"; it was not blue. The button takes away only the sensor, not the signs |
| M44 | "lose the next message", then "car comes" | the sign turns red after at most 30 s |
| M45 | he stops the server with Ctrl+C | all four signs blue after 60 s; right again within 20 s after the next start |

## 4. What gets built

### 4.1 One worker, everything in turn

The API process starts one worker thread. It does one thing at a time, so two messages can never change the same bay at the same moment.

```
not connected?  → connect; wait 1, 2, 4 … 60 s between tries
a message       → write it in the diary → confirm it → look at the bay → send the sign if it changed
every 5 s       → look at the bays whose sensor has just gone silent
every 60 s      → look at all bays
after every connect, in this order → look at all bays → send the sign of every bay → "I'm alive"
every 15 s, and when a device says "boot" or "reconnected" → write down "I'm alive" → send "I'm alive"
```

- **Waiting is a timer, not a sleep:** while it waits for the next try, looks, signs of life and stopping go on. Stopping takes at most 5 s. An unexpected error is logged, and the worker connects again.
- **One turn is one function that gets the time passed in,** so tests need no real minutes. Only M1, M7, M11 and M32 are tested with a real broker.
- **Signs are sent from the loop, never inside a callback of paho,** and nothing is given to paho while it is not connected. Otherwise paho sends an old sign after a new one.
- **A bay whose look fails right after a connect** becomes `unknown` at once, without waiting for a second failure. Otherwise the server would send its old saved colour and then "I'm alive": an old green above a car.
- **One clock:** the worker takes the arrival time once per message and writes it in every row of that message; `now` comes from the same clock.
- **At the start** the worker checks that the database has the newest migration. If not, it does not connect: `broker` is `false`, and the log says which command is missing. It checks again every 5 s, also when the database does not answer yet, and connects as soon as the check is fine (Postgres often starts later than the API). Otherwise every message would fail and be thrown away (M13).
- **`/healthz`:** `broker` is true only when the worker runs and is connected.
- **Two steps, two transactions.** Step 1 saves the message. Step 2 looks at the bay. When step 2 fails, step 1 stays (D1).
- **Database away:** the worker stays connected, does not confirm anything, and tries the database every 5 s. When it answers, the worker disconnects and connects again: only then does a broker send unconfirmed messages again (MQTT 3.1.1 §4.4).
- **The look locks the bay's row** (`SELECT … FOR UPDATE`), because slices 6 and 7 will also look at bays, from the API.
- **`since`** is the moment the saved sign changed. **`sv`** goes up only when `effects` returns "changed".
- **`missed` is not saved yet** (slice 6). `decide` finds the same answer again at every look.

### 4.2 Exact meanings (so nobody has to guess)

1. **Heartbeat that counts:** its `seq` is not higher than the highest `seq` known from this start, or the heartbeat before it (same start) did not count either. "Known" means: received in a change message (also one that we threw away, M9; kept in the worker's memory is enough), or named by an earlier heartbeat that counted. "The heartbeat before it" means: less than 60 s before. So one heartbeat can be skipped, never two in a row. Every heartbeat is saved; only one that counts is used for anything below, also for "last heard".
2. **Silence:** 60 s or more between two heartbeats that count. It starts 60 s after the first of them and ends when the second one arrives. Worked out from the saved heartbeats, not stored.
3. **Server time.** The start moment of a sensor is the smallest "arrival minus `uptime_s`" of the last five heartbeats of this start that count. The time of every message of this start is: start moment plus its `uptime_s`, and never later than its arrival. Has no heartbeat of this start counted yet? Then the arrival is used for now, and the first heartbeat that counts puts the earlier messages of this start right (only `occurred_at` changes). Until five have counted, every smaller result puts them right again: the first heartbeat may have been slow. A message is also never later than the start moment of the next start; this matters for a start of which no heartbeat ever arrived. When `ts` differs more than 5 s from the result, one log line per start, and again when the difference changes by more than 5 s.
4. **"The last reading of a bay"** means: the latest by `occurred_at`; at the same time, the one that arrived last. Heartbeats and change messages use the same formula (item 3), so they are on one time scale.
5. **What a heartbeat adds to the diary.** "Fresh" means: the heartbeat before it was of the same start and less than 60 s ago.

   | Heartbeat | Compared with the last reading of that bay | New line |
   |---|---|---|
   | fresh | the same | none |
   | fresh | different | `repair`, time known: its own, or that of the skipped heartbeat before it when that one already said the same |
   | not fresh, that last reading is from this start | the same | `heartbeat`, time known |
   | not fresh, that last reading is from this start | different | `repair`, time **not** known |
   | not fresh, that last reading is from an earlier start, or there is none | either | `heartbeat`, time **not** known |

   When it is not fresh, the last heartbeat **before** the gap also gets a line, with its own time and arrival: "still seen like this at 10:05" (needed for R46).
   **The first change of a start** for a bay that has no line of this start yet also shows what the sensor saw when it started: the opposite. That gets a line `heartbeat` with `uptime_s` 0 and "time not known" (M46). Only when no number before this message is missing.
   **The same reading twice with a number missing in between** ("car" after "car") shows that the opposite was lost. It gets a line `repair` just before the second one, "time not known" (M33). Without a missing number nothing is added (M6).
   Such an "opposite" line always comes before its change, also when both have the same time.
6. **R46, seen empty:** the bay counts as emptied when it was seen empty for 30 s or more: from the first "empty" to the last one, and on to the "car" when the time of the "car" is known. It does not matter whether the time of the first "empty" is known, because the bay was empty at that moment in any case. This replaces "both times are known" in SPEC m1-03 §4.2 item 2; item 18 keeps its meaning for a bay that was seen empty for less than 30 s. New word in the story language: `empty ?`.
7. **An alert line** starts at the look that first has the alert and ends at the look that no longer has it. One open line per bay, kind and booking. A bay that is blue because we cannot trust it (D11) is saved like any other sign: `unknown`, `sv` one higher, `since` now, no booking; the last reading stays. Its open alerts stay too, just as in a silence: nothing new was found out.
8. **Which facts are read.** Bookings: only those of this bay (`decide` takes every booking in the list as one of this bay), alive or with an `over_at`. Check-ins: only `kind` `in`; one whose booking is for another bay is read **without** that booking (`for_this_bay` false). `made_at` is `created_at`. Staff signs: none until slice 7.
   **From the quiet moment on** means: the last reading before it and all later ones; every booking that ends after it, whenever it was made, with all its check-ins; other check-ins and silences after it.
9. **The sign on the page** is a copy of what the real sign will do: it shows a colour only when it has heard "I'm alive" in the last 60 s; otherwise blue (D10). Once it has turned blue because it did not hear the server or the broker, only a **new** "I'm alive" brings the colour back. So also blue until the first one after it was switched on; because the server answers a `boot` at once, the 5 s of FR-IND-04 stay true. Also blue when the broker is away for 30 s (ADR-007), or when it does not know the state. A message with a lower `sv` is ignored.

### 4.3 The messages (goes into `interfaces.md` part A first)

No device exists yet, so `v` stays 1.

| Message | New | Example |
|---|---|---|
| occupancy | `boot_id`, `uptime_s` (the stopwatch at the change). `ts` stays what it is: the sensor's own clock at the change, right or wrong | `{"v":1,"boot_id":"3f9a1c07","seq":1042,"ch":2,"occupied":true,"dist_cm":48,"ts":1763197392,"uptime_s":86400}` |
| heartbeat | `boot_id`, `seq` (of the last change message, 0 if none), `occ` (one 0 or 1 per channel, starting at channel 0; empty for a device that is only a sign). Also sent at once after a start or a reconnect, **after** the saved messages | `{"v":1,"boot_id":"3f9a1c07","seq":1042,"occ":[0,1,0,0],"fw":"0.3.1","role":"both","uptime_s":86400,"rssi":-61,"heap":148000,"ip":"192.168.1.42","ts":1763197392}` |
| status | `boot_id`, `uptime_s`. The Last Will (`lwt`) carries `boot_id` but no `uptime_s`; it is saved and changes no sign | `{"v":1,"boot_id":"3f9a1c07","event":"boot","detail":"reset_reason=power_on","ts":1763197392,"uptime_s":2}` |
| **server** (new), topic `lots/{lot}/server`, QoS 0, not retained, every 15 s and as the answer to `boot` and `reconnected` | says "the server is alive and can write" | `{"v":1,"ts":1763197392}` |

- `boot_id`: text of 1 to 16 characters, never the same for two starts of one sensor. How the real board makes sure of that is decided in M3 (SL4-2).
- `seq` starts at 1 at every start and counts only change messages.
- **What a channel sees first after a start is not a change:** no message, only `occ`. The first heartbeat goes out when every channel has been measured. Otherwise a sensor that starts under Ani's parked car would say "car" as a change, and she would get an amber sign and staff an alert.
- `uptime_s` never goes back during one start (on the real board: the 64-bit timer; the usual `millis()` starts again after 49 days).
- A sign first subscribes to `lots/{lot}/server`, and only then says `boot` or `reconnected`. Otherwise it misses the answer.
- `{bay}` and `{lot}` in a topic are ids, not labels.
- Measured with the longest values: a status with 120 characters of `detail` is 229 bytes, a heartbeat with 8 channels 200. The limit is 256 for the message without its topic (`interfaces.md` A.3).
- Replaced: "falls back to `received_at` if `ts` is more than 5 min off" (§4.2 item 3). A sign may also listen to `lots/{lot}/server` (the ACL line in A.1).

### 4.4 Migration 002

| Table | Change |
|---|---|
| `occupancy_event` | `occurred_at` (server time of the reading; default `now()`; existing rows get `device_ts`, else `received_at`), `time_known` (default true), `boot_id`, `uptime_s`, `origin` (`change`, `heartbeat`, `repair`; may be empty, so the existing tests of the database rules stay as they are). A `change` row must have a device, a `boot_id`, a `device_seq` and a `device_ts`. **Unique for `change` rows: device + `boot_id` + `device_seq`.** The index on bay and time uses `occurred_at` |
| `device_message` (new) | every heartbeat and status message: device, kind (`heartbeat`, `status`), `boot_id`, `counts`, `device_seq`, `device_ts`, `uptime_s`, `received_at`, `payload` |
| `alert` (new) | bay, kind (the five of `decide`), booking, `began_at`, `ended_at`. Unique while open: bay + kind + booking. The end is not before the beginning |
| `server_run` (new) | `started_at`, `alive_at`. A start makes a new row; so does a sign of life more than 60 s after the last one (M36) |
| `reservation` | `over_at` (checked out, cancelled or saved as missed; filled from slice 6 on). Must be empty while the booking is `pending` or `active` |
| `device_bay` | at most one sensing channel per bay |

**Second look, in a fresh session** (ADR-015), by trying rows that must be refused: the same change message twice; the same `seq` with another `boot_id` (must be **accepted**); a `change` row without `boot_id`; two open alerts of one kind for one booking; an alert that ends before it began; a second sensing channel for B2; an active booking with `over_at`; an alert for a booking of another building; an unknown `kind` and an unknown `origin`. Also: upgrade a database that already has diary rows, one step down, and up again.

### 4.5 Files

| File | What | Risk |
|---|---|---|
| `backend/app/domain/state_machine.py` | R46, a few lines in `_car` | **high** |
| `backend/app/domain/sensor.py` | pure: server time of a message, does a heartbeat count, what a heartbeat adds (§4.2 items 1 to 5) | **high** |
| `backend/app/domain/window.py` | pure: the last quiet moment, and the facts from there on | **high** |
| `backend/app/mqtt/messages.py` | the shapes of the messages and the topics | medium |
| `backend/app/mqtt/ingest.py` | step 1: one message → diary | **high** |
| `backend/app/mqtt/worker.py` | the loop of §4.1; the only file in `app/` that imports `paho` | **high** |
| `backend/app/db/facts.py` | rows → `Facts` for one bay; reads from new to old, 2 days, then 8, then everything, until a quiet moment is found, and stops in any case at 301 changes (M48): a loose wire can give 28,800 lines a day | high |
| `backend/app/bays.py` | step 2: the look; saves the sign and the alerts | **high** |
| `backend/app/db/models.py`, `migrations/versions/0002_…py` | §4.4; the text at `OccupancyEvent` says "never updated", now: only `occurred_at` may be put right | **high**, asks first |
| `backend/tests/fixtures/bench.py` (also feeds `tools/seed.py`) | a second device `nd-0002`, role `indicator`, for the four bays. Without it the server does not know the sign on the page and does not answer its `boot` (M9, M49); and one device for both could not lose only the sensor's Wi-Fi (M43) | low |
| `backend/app/main.py`, `settings.py`, `obs/health.py` | start and stop the worker; `mqtt_host` (default `127.0.0.1`) and `mqtt_port` (default 1883); `broker` and `last_event_age_s` become real | medium |
| `backend/tools/sim_node.py` | the pretend sensor: exactly part A of `interfaces.md`, **no import from `app/`**. Own clock, 50 saved changes, Last Will. By hand: `uv run python -m tools.sim_node "+5 B2 car" "+90 B2 empty"` | medium |
| `backend/tools/pretend_lot.py`, `pretend_lot.html` | the page: a small FastAPI program on `127.0.0.1:8001`. It speaks only MQTT, as a sensor and as a sign, and asks nothing from our API | low |
| `backend/tests/…` | `unit/test_sensor.py`, `unit/test_window.py` (H5), `unit/test_sim_node.py`, `unit/test_pretend_lot.py`, `integration/test_ingest.py`, `contract/test_mqtt.py`, `contract/mqtt/*.json` (the examples of §4.3, word for word) | high |
| `backend/pyproject.toml`, `uv.lock` | `paho-mqtt` 2.2.0, a normal package (not `dev`: the server needs it) | high, asks first |
| `backend/docker-compose.yml` | `MQTT_HOST: mosquitto` for the `api` service | asks first |
| `backend/mosquitto.conf` | the comment: the login comes before anything outside the laptop connects | low |
| `.github/workflows/backend.yml` | start Mosquitto with the settings file of Compose | **high**, asks first |
| `.claude/hooks/test-guard.sh`, `test-test-guard.sh` | goes to the repo root by itself (S3-22) | asks first |

**Existing tests that change** (Matthew's yes is part of approving this SPEC; an expected answer changes only in `test_seed.py`):

| Test file | Change | Why |
|---|---|---|
| `contract/test_healthz.py` | the two fixtures also point the broker to a port where nothing listens | otherwise the answer depends on whether Mosquitto happens to run |
| `integration/test_migrations.py` | M2 goes down to `base` instead of `-1`; the list of columns gets the new ones; one new test for a single step down | with two migrations, one step down no longer gives an empty database |
| `unit/test_code_rules.py` | U3 also finds `.begin(` in `app/` and `tools/`, outside `session.py` (SPEC m1-02 §11 item 8) | it commits too |
| `unit/test_any_story.py`, `fixtures/stories.py` | the word `empty ?` | R46 |
| `integration/test_seed.py` | S1 expects two devices (`nd-0001`, `nd-0002`) instead of one, and 8 rows in `device_bay` instead of 4 | the pretend sign is a device too |

**Tests and a running server share one broker:** broker tests use their own lot id, sensor id and client name, and clean up their session and retained messages. Otherwise they push Matthew's running server out and change his signs.

**New small tests as guards:** port 1883 in `docker-compose.yml` must start with `127.0.0.1:` as long as `mosquitto.conf` says `allow_anonymous true` (D7); every example message is shorter than 256 bytes.

**Documents to change in the build pull request**

| Document | Change |
|---|---|
| `interfaces.md` part A | §4.3; **before the code** |
| `requirements.md` | FR-IND-04 (the 5 s stay, but only while the server is alive; otherwise blue, M47, M49); FR-OCC-02 and FR-DEV-06 (new fields), FR-OCC-06 (only heartbeats that count), FR-OCC-08 (heartbeats), a new FR-IND rule and NFR-OFF-01 (server away: blue after 60 s), FR-DEV-02 (a sign also listens to `server`), §3 (the numbers 15 s and 60 s of "I'm alive"), §5.3 (heartbeats 30 days) |
| `architecture.md` | §4 (files), §5.1, §6 F2, F3, F4, F5 and F9, §7.4 (measured sizes), O-9 closed |
| `decisions.md` | O-9 closed |
| `test-plan.md` §2, §4, §5 | Mosquitto in CI from this slice on; `sim_node` takes lines instead of `scenario.yaml` (that would need another package); two devices in the fixtures |
| `milestone-1.md` | §2 item 2 (no `scenario.yaml`); row 4 done; row 6 (the look at all bays every minute exists; slice 6 makes the moment exact); row 10 (Mosquitto moved here) |
| SPEC m1-03 | a line at the top: R46 changes §4.2 items 2 and 18 |
| `edge-cases.md` | EC-12 and EC-22 answered; new: two clocks; a message that is lost, late or double; the server stops and the signs freeze |
| `glossary.md` | start number, repair, quiet moment, sign of life of the server |
| `README.md`, `CLAUDE.md`, `.claude/rules/backend.md` | Mosquitto must run for the tests; the page |

**ADR-016, "Sensor messages",** is written at the end of the build, after Matthew has clicked through it. He accepts it.

## 5. Package

`paho-mqtt` 2.2.0. Matthew, 30 Dec: "just use whatever the industry standard, and safe".

| Question | Answer (30 Dec, nothing installed) |
|---|---|
| Origin | Eclipse Foundation, since 2013. No proof on PyPI of where the file was built |
| Age | 4 Nov 2026: 56 days old. The version before it is of April 2024 |
| Used by | 13.2 million downloads last month |
| Known problems | none in any version (OSV) |
| Compiled files, helpers | none, none |
| Licence | EPL-2.0 or BSD-3 |
| What changed in 2.2.0 | repairs, among them against damaged packets; nothing that touches what we use |

Install exactly this: `uv add "paho-mqtt==2.2.0"`. Afterwards look at the change in `uv.lock`: exactly one new package, no other version changed.

**Compared:** `aiomqtt` (a layer on paho, for async code), `gmqtt` (own implementation, below version 1.0, three versions in three days in November), `fastapi-mqtt` (a layer on gmqtt).

## 6. Pattern files (later slices copy these)

| File | Pattern for |
|---|---|
| `app/bays.py` | every change of a bay: lock, load, decide, save, then tell others |
| `app/db/facts.py` | reading rows into the plain facts of a rule |
| `app/mqtt/messages.py` | the shape of a message, with limits, checked at the door |
| `tests/integration/test_ingest.py` | a whole story through the database with made-up times, without waiting |

**Standard libraries used:** `paho-mqtt` for MQTT, Pydantic for checking messages, Python's `secrets` for the start number, FastAPI for the page. Nothing written by hand that these already do.

## 7. Out of scope

| Not now | When |
|---|---|
| Login and one password per sensor on the broker | before anything outside the laptop connects: M3 or the hosting |
| Making bookings, saving `missed`, the exact moment of a booking limit | slice 6 |
| Scans and staff signs through the API; a table for staff signs | slice 7 |
| Sending alerts; "sent at"; "sensor is silent" as an alert (FR-NTF-03) | slice 8, M4 |
| A reminder for staff (SL4-3); deleting old heartbeats and diary lines | M4 |
| The real sensor and the real sign; Matthew's final yes for D3, D4 and D6 on real hardware | M3 (SL4-2) |
| Flutter, or a nice design of the page | M2 |
| `cmd` messages, over-the-air updates | M3 |
| Moving a bay to another sensor | M4 |
| Saved interim results ("snapshots") | when one look takes more than 1 s |

## 8. Risk level

**High.** Everything later stands on this diary, and mistakes with time are hard to see. All steps of `workflow.md` §2c. **Manual mode, strongest model** (start with `/model`: the repo starts on Sonnet).

## 9. What this slice must also prove

| # | Proof |
|---|---|
| P1 | **First, before any other code,** with a throw-away script: (a) Smart App Control lets `paho-mqtt` run; (b) a message is confirmed only when we say so; (c) an unconfirmed message comes again after disconnect and connect; (d) messages sent while the server was away arrive when it is back; (e) one thread with paho's `loop()` can receive, confirm and send. If one fails: stop and ask |
| P2 | **Planted mistakes** for clocks, late and double messages (list below), each caught by a test. One planted by Matthew if he likes |
| P3 | **Made-up stories:** H5 with 500 stories in the check command and 5,000 once by hand; H1 to H4 again after R46; Claude reads ten stories in which `empty ?` or `car ?` appears |
| P4 | **Speed:** a look at 20 bays with 40 readings and 4 bookings each takes less than 1 s, database included, with two days of heartbeats saved (0.33 s for the rules alone, measured 30 Dec). One bay with 300 readings and 100 silences: less than 1 s (rules alone 0.68 s, measured 2 Jan) |
| P5 | **By hand in the terminal, real output shown:** M1; M7 (the same message twice with `mosquitto_pub`); M9 (rubbish and an unknown sensor); M11 (`docker compose stop postgres`); M30 (Ctrl+C); M32 (`docker compose restart mosquitto`); a phone on the same Wi-Fi cannot reach port 1883 |
| P6 | **Matthew clicks** M40 to M45 on the page, and answers three situations before he sees the answer (somebody forgets something, somebody presses the wrong thing, somebody nobody expected) |
| P7 | The second look at migration 002 (§4.4) |
| P8 | The trial with two reviewers (§10) |

**Planted mistakes for P2**

| About | Mistakes |
|---|---|
| double messages | the start number is left out of the key; a double is counted again; a message is confirmed before it is saved |
| clocks | the arrival time is used; `ts` is used; the largest result instead of the smallest; heartbeats of an earlier start are used; the first heartbeat does not put the saved messages right; a time later than the arrival is accepted |
| late and lost messages | an overtaking heartbeat counts at once; a heartbeat with something missing never counts; the first reading after a restart is "time known"; the last heartbeat before the gap gets no line; the first change of a start gives no "opposite" line; "car" after "car" with a number missing gives none either; a repair gets the time of the second heartbeat instead of the first; a lost message is not counted as a repair |
| reading back | exactly one day, without the quiet moment; the last reading before it is left out; the scan of a kept booking is left out; a booking of another bay is read as ours |
| signs | "I'm alive" is sent while the database is away; a restart sends an old alert again; `sv` goes up without a change; a sign that was just switched on shows the old colour before it heard the server; the server does not answer a `boot`; a bay whose look failed twice keeps its old colour; after a connect a bay whose look failed once is sent with its old colour; one bay with too many readings holds up the others |
| R46 | seen empty for 29 s counts; an "empty" with an unknown time is ignored |

## 10. The trial with two reviewers (S3-23, ADR-015). The limit, written before it starts

1. **When:** once, at the end of session 2, both on the same code.
2. **Who:** (a) our `reviewer` with this SPEC. (b) the built-in `/code-review` at level `high`, told not to open the SPEC and to answer one question: "What goes wrong here in real life?" If the settings block it: our `reviewer` a second time, with only that question.
3. **Limit:** one round for (b), at most 10 findings, no second round. If it uses more than 15 % of the five-hour window, it is stopped. The second round after the fixes is done only by (a).
4. **What counts:** a real mistake, shown by a failing test or live, that only (b) found.
5. **Result:** one or more → again in the next high-risk slice. None → it goes.
6. Matthew gets **one** list, with a note at each finding of who found it. No other new way of working in this slice.

## 11. The build, cut into two sessions

**Session 1: "a car turns the sign red, and you can click it"**

| Step | What | Verify |
|---|---|---|
| 1 | P1, the package | five short proofs with their output |
| 2 | R46, test first | the stories of M24 and M25 were red, are green; 500 stories |
| 3 | the contract (§4.3) in `interfaces.md` | the examples are the test files |
| 4 | migration 002 | up, one step down, up; M7, M8 at the database |
| 5 | step 1 and step 2: diary, look, alerts | M1 to M10, M12, M13 with made-up times |
| 6 | the worker, `/healthz` | Verify of §2; M34 |
| 7 | the pretend sensor and the page, simple path | **Matthew clicks M40 and M41** |

Session 1 ends with a "wip" commit and a line here that says where we stopped.

**Stopped on 2 Jan 2027 after step 7:** steps 1 to 7 are done and Matthew clicked M40 and M41; until session 2 the time of a reading is its arrival (step 9), every heartbeat counts and repairs nothing (step 10), a stopped server or database turns no sign blue and a `boot` gets no answer (step 11), and a look reads the whole diary of the bay (step 12).

**In between, a short fresh session:** the second look at migration 002 (P7).

**Session 2: "and when something fails"**

| Step | What | Verify |
|---|---|---|
| 8 | the repair of the test guard (S3-22), its test first | the guard test "started from another folder" was red, is green |
| 9 | clocks | M14 to M21 |
| 10 | heartbeats, silences, late messages | M22 to M29, M46 |
| 11 | server, broker, database away; "I'm alive" | M11, M12, M30 to M36, M47 to M49 |
| 12 | how far back | M37 to M39, H5, P4 |
| 13 | the buttons for the hard cases | M42 to M45 |
| 14 | CI with Mosquitto, documents, P2, P3, P5 | check command green |
| 15 | Matthew clicks (P6), then the review (P8), fixes, second round | §15 |

## 12. Decisions (all provisional, P-1)

| # | Decision (Matthew, 30 Dec) | Downside | What limits it | Checkpoint | Signal that it was wrong |
|---|---|---|---|---|---|
| D1 | Diary first, sign second. Every reading as it came, 90 days; every heartbeat and status message, 30 days, then only the silences | space: 60 MB per sensor for 30 days (measured) | deleting old lines in M4 | the 14-day run | nobody used the heartbeats; a sign differs from the diary for more than a few seconds |
| D2 | Alerts are saved; after a restart staff hear nothing new | the server stops between saving and sending: staff hear nothing | "sent at" in slice 8 | slice 8 | staff missed something; open lines of cars that left long ago |
| D3 | Every heartbeat also says what each channel sees. Pretend sensor only; the final yes for the real firmware in M3 | it can hide lost messages | repairs are marked and can be counted | plan of M3 | the number of repairs is not close to zero |
| D4 | The sensor sends its internet time and its stopwatch as they are, with a start number; the server works with the stopwatch and checks it with the internet time. Final yes for the real board in M3. (Changed on 2 Jan 2027 after the spec attack; on 30 Dec it was: internet time, corrected by the server) | the server needs one heartbeat of each start; the board may not go into deep sleep, because that sets the stopwatch to zero | it comes at once after a start; the two clocks check each other; our boards run on mains power and need no sleep | plan of M3 | the log often says that the two clocks disagree while the internet time was right; a sensor on a battery |
| D5 | Read back to the last quiet moment, at least one day | an old open question (R44) is forgotten after a day | H5 | the 14-day run | one look takes more than 1 s: then snapshots |
| D6 | Server away for 60 s: all signs blue, the booked ones too. Real signs in M3 | a stranger may take Ani's bay | only after 60 s; a normal restart is shorter | the 14-day run | away for more than a minute more than once; a booked bay taken while blue. Then: only green turns blue |
| D7 | No login on the broker in this slice | we forget it | the guard test of §4.5; an open item for M3 | plan of M3 | something outside the laptop has to connect first |
| D8 | R46: a bay that was *seen* empty for 30 s is emptied, also around a restart | trusts the last heartbeat before the cut | in doubt "whose car?" | the test with a real sensor (M3) | after a restart a scan counts for somebody else's car |
| D9 | The page: laptop only, MQTT only, ready at the end of session 1 | a tool we also have to look after | no design, no own rules, no extra package | after slice 6 | clicking shows nothing new after two slices; it needs more repair than the system |
| D10 | (2 Jan 2027) A sign shows a colour only when it heard "I'm alive" in the last 60 s. The broker keeps an old colour without saying that it is old. Compared: the time in the message (a car that stands there for hours also gives an old message), only the last will of the server (nobody says it when server and broker stop together). Real signs in M3 | blue for up to 15 s after switching on | the server answers a starting sign at once (M49), so normally within 2 s. Home Assistant works the same way round: it says "online" at its start, and the devices answer at once | plan of M3 | signs often turn blue for a moment while the server works |
| D11 | (2 Jan 2027) A bay we cannot trust turns blue, the other bays go on: after two failed looks in a row (right after a connect: one), or with more than 300 changes to read (M12, M48). Compared: keep the last colour (may be green above a car); keep it and mark the sensor as unstable (Nagios: a driver sees only the colour) | a good bay may be out of use and staff do not know why; a loose wire first makes the sign jump | the reason is in the log now, a message to staff in slice 8 (§14 item 4); real detection with a real sensor in M3 (§14 item 8); the colour comes back by itself | the test with a real sensor (M3) | a bay turns blue while its sensor works fine |
| D12 | (2 Jan 2027) The broker keeps waiting messages only in memory, as now; saving them is decided in milestone 5, together with where the broker runs. On the laptop there are only pretend cars, and EMQX in the cloud manages its own memory | the broker restarts while the server is away: waiting messages are gone, and a car swap in that time goes unnoticed (M33) | heartbeats repair the colour (M26); the log counts missing messages | hosting decision (M5) | with a real sensor (M3) the log reports missing messages after a restart |
| D13 | (2 Jan 2027) A booking is called missed only after the sensor's next heartbeat that counts, and what counts is when the car really came. Built in slice 6. Compared: Apache Flink closes a time window only after the signal "everything up to this time has arrived" | a bay that stays empty turns green up to 15 s later (30 s when a message is missing); until slice 6 the mistake stays | a silent sensor makes the bay blue after 60 s anyway; before slice 6 there are only test bookings | slice 6 | drivers complain that a bay stays amber although nobody comes |

**Settled by Claude, technical** (each can change without asking anybody): one worker thread; the look at all bays every 60 s; one heartbeat may be skipped; `server_run` (without it the signal of D6 could not be counted); 2, 8, then all days when reading back; a message we cannot save for a reason that stays goes to the log.

## 13. Spec attack

The Plan agent read this SPEC on 30 and 31 Dec, played the examples with the real `decide`, and reported 21 findings. Claude checked the serious ones again.

**Questions for Matthew**

| # | Finding | Proposed | Decision |
|---|---|---|---|
| 1 | Saved messages of a sensor that restarted get a wrong time: up to 12 minutes off (M17) | work with the stopwatch (§4.2 item 3). The repair the attack proposed was years off when the sensor's clock jumps (M19) | yes, after a second research (2 Jan 2027, D4) |
| 2 | A lost message is repaired after 30 s, not 15 (M26) | accept 30 s: late is normal in MQTT (a QoS 0 heartbeat may overtake a QoS 1 message), and TCP also waits for three signs before it calls a packet lost (RFC 5827). Signal that it was wrong: lost messages in the log every week, or staff see a green sign above a parked car | yes (2 Jan 2027) |
| 14 | A blue sign could go back to an old green (M47) | blue until "I'm alive" is heard | yes, and the server answers a starting sign at once (2 Jan 2027, D10, M49) |
| 15, 18 | A bay whose look keeps failing keeps its old colour; one flickering sensor holds up the lot (M12, M48) | that bay turns blue, the others go on | yes (2 Jan 2027, D11) |
| 9 | After a broker restart all waiting messages are lost (M32, M33) | first: the broker keeps its memory on disk. After two rounds of research: later, because the 14-day run uses a broker in the cloud | decide in milestone 5 (2 Jan 2027, D12) |
| 8 | A short restart around minute 10 costs Ani her booking (§3.4, known limit) | solve it in slice 6 | yes (2 Jan 2027, D13) |

**Worked in, technical:** 3 (the last reading before the quiet moment, item 8), 4 (bookings of other bays, item 8), 5 (M3, M24, M25), 6 (M46), 7 (item 4), 10 (tests on the shared broker), 11 (the newest migration), 12 (defaults in migration 002), 13, 16 and 17 (§4.1), 18 (one turn is one function; P4), 19 (Last Will, `occ` of a sign), 20 (M11), 21 (M43).

**Second round, 2 Jan 2027, only about the changes:** 12 findings, 2 serious. Claude played the four that change a sign once more (numbers 3 to 6), then worked in all twelve; no decision of Matthew changed.

| # | Finding | Worked in |
|---|---|---|
| 1 | After a server start one failed look sent an old green, then "I'm alive" (serious) | §4.1, M12, §4.2 item 7 |
| 2 | The sign on the page was a device the server does not know (serious) | `bench.py`, `test_seed.py` (§4.5) |
| 3 | After a power cut under a parked car, the first "car" looked like a new car | §4.3: what is seen first is not a change |
| 4 | After a loose wire the bay stayed blue as long as bookings follow each other | M48: read since the bay was last empty for 30 s, also during a booking |
| 5 | A repaired reading had a time up to 30 s too late | §4.2 item 5, M26 |
| 6 | One kind of car swap that we called invisible can be seen | §4.2 item 5, M33 |
| 7, 8 | The check at the start had no second try; reading back had no limit for a loose wire | §4.1; `facts.py`, P4 |
| 9, 10 | Wrong times when heartbeats are missing; two holes in "heartbeat that counts" | §4.2 items 1 and 3 |
| 11, 12 | A sign could show an old green again after a short Wi-Fi gap; missing documents, a wrong size | §4.2 item 9; §4.3, §4.5 |

## 14. Open items raised by this slice (to the handover)

1. M5: after restoring a backup, `sv` can be lower than what the signs have seen, and they would ignore the new sign. Raise `sv` after a restore.
2. M3: a sensor whose measurement fails (`dist_cm` -1): what does it say in `occ`? Today only 0 or 1.
3. M3: how the board makes a start number that is never the same twice (a counter in its memory).
4. Slice 8: the message to staff when a sensor is silent or when a bay is blue because we cannot trust it (D11), and the state "offline" of a sensor (worked out from the heartbeats, not stored a second time).
5. Slice 6 (D13, finding 8): save `missed` only after a heartbeat that counts and came after the 10 minutes, and accept a car whose real time was before their end. This changes the exact times of SPEC m1-03 R5 and §4.2 item 16. First tests, each with a scan at 09:11: parked 09:09:55, arrives 09:10:15 → `occupied_verified`; parked 09:09:59, arrives 09:10:01 → `occupied_verified`; parked 09:10:05, arrives 09:10:06 → `missed`, as today (R41).
6. M3: the board's stopwatch must be the 64-bit timer (`millis()` starts again after 49 days), and the board may not use deep sleep: after it the timer starts from zero (ESP-IDF, ESP Timer).
7. Two servers at the same time (Docker and the laptop) push each other out at the broker, because they have the same name. It shows in the log and in `/healthz`. Fine for one lot.
8. M3: detect a sensor that jumps between "car" and "empty" (loose wire), with numbers from a real sensor. Example to look at: Nagios counts the changes in the last 21 results.
9. M5, hosting decision (D12): must waiting messages survive a restart of the broker?
   - **If Mosquitto:** the SQLite plugin, not `persistence true`. Mosquitto calls the built-in way deprecated, and after a power cut its file was damaged and the broker did not start (issue 3159). The plugin is in the official image since 2.1 (`/usr/lib/mosquitto_persist_sqlite.so`) and writes every 5 s. Needs `persistence_location`, `global_plugin`, a volume and a fixed version of the image. Try a restart and a crash.
   - **If EMQX Serverless:** by default it keeps a session for 2 hours (MQTT 3) and 1,000 messages. Whether they survive a restart is not documented: ask or try. Also check: EMQX can keep QoS 0 messages for a client that is away (Mosquitto does not); old heartbeats and an old "I'm alive" would then arrive as if they were new.
   - Not Postgres: this memory is needed exactly when the server or the database is away.

## 15. Done when

1. The check command is green on the laptop and in CI, with Mosquitto.
2. Every row of §3 has a test or, for M40 to M45, was clicked by Matthew.
3. P1 to P8 are done, or written down as open.
4. The documents of §4.5 are changed, and Matthew accepted ADR-016.
5. The lessons lines and the planted mistakes that no test caught are in `docs/process/lessons.md`, with the result of the trial.

## 16. Learn note

- **Publish and subscribe:** the sensor does not know the server and the server does not know the signs. They only know the post office. So a page can play sensor and sign, and nobody notices.
- **At least once:** the broker promises that a message arrives, not that it arrives once. So the receiver must recognise a double (idempotency).
- **Retained message:** the broker keeps the last sign of each bay for whoever comes later.
- **Whole picture and change:** a change message is fast, the heartbeat is complete. Together: quickly right, and right again after a loss.
- **Say that you are alive:** "no news" looks the same as "nobody there". Only a regular sign of life shows the difference.
