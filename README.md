# Smart Parking v2

An IoT smart-parking system for one real lot of about 20 bays. ESP32-S3 sensor and indicator nodes send bay states over MQTT to a FastAPI + Postgres backend, which feeds a Flutter driver app (Android) and an operator console (Flutter Web).

> **Status (December 2026): planning is done, building has not started.**
> The requirements, architecture, interface contracts and 13 decision records are written, and milestone 1 (one bay, end to end, no hardware) is planned in 11 slices. There is no v2 code yet. The first v2 commit, slice 1 of milestone 1, will replace the Flutter files that are still in this folder.
>
> **The Flutter app in this folder is v1**, my 2025 capstone, kept here until that commit. It is archived on branch [`v1`](https://github.com/mrindengan/smart-parking/tree/v1) and tag `v1.0-capstone`, with its own README.

## Where to look

| What | Where |
|---|---|
| Index of all documentation | [`docs/README.md`](docs/README.md) |
| Why each choice was made (ADRs) | [`docs/decisions.md`](docs/decisions.md) |
| What gets built first | [`docs/milestone-1.md`](docs/milestone-1.md) |
| How it is built with Claude Code, and the Git rules | [`docs/process/`](docs/process/), [`CLAUDE.md`](CLAUDE.md) |

## History

v1 (2025) was my capstone, with code written with ChatGPT. v2 is a redesign where I make and document the decisions.

## Built with

Built with Claude Code as pair-programmer; architecture and decisions are documented in `docs/decisions` and are mine.

## Licence

Decided in [ADR-010](docs/decisions/010-repository-and-licence.md): MIT for the code, CC-BY-4.0 for the documents and drawings. The licence files are not added yet; they arrive with the first v2 commit.
