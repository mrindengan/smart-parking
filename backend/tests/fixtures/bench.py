"""The test lot (docs/test-plan.md section 4), loaded by tools/seed.py. All names are made up.

The ids are fixed, so a second run of the seed finds the same rows.
"""

import uuid


def _id(number: int) -> uuid.UUID:
    return uuid.UUID(f"00000000-0000-7000-8000-{number:012d}")


TENANT_ID, LOT_ID = _id(1), _id(2)
BAY_IDS = [_id(11), _id(12), _id(13), _id(14)]
DEVICE_ID = "nd-0001"

# A second seed puts these values back, so "switched off" and "deleted" are written out too.
TENANTS = [{"id": TENANT_ID, "name": "Bench building", "settings": {}}]
LOTS = [
    {
        "id": LOT_ID,
        "tenant_id": TENANT_ID,
        "name": "Bench",
        "timezone": "Asia/Jakarta",
    }
]
BAYS = [
    {
        "id": bay_id,
        "tenant_id": TENANT_ID,
        "lot_id": LOT_ID,
        "label": f"B{number}",
        "kind": "car",
        "is_active": True,
    }
    for number, bay_id in enumerate(BAY_IDS, start=1)
]
DEVICES = [
    {
        "id": DEVICE_ID,
        "tenant_id": TENANT_ID,
        "lot_id": LOT_ID,
        "role": "sensor",
        "status": "provisioned",
    }
]
# Sensor channel 0 watches B1, channel 1 watches B2, and so on.
DEVICE_BAYS = [
    {
        "device_id": DEVICE_ID,
        "channel": channel,
        "function": "sense",
        "bay_id": bay_id,
        "tenant_id": TENANT_ID,
    }
    for channel, bay_id in enumerate(BAY_IDS)
]
USERS = [
    {
        "id": f"seed-{key}",
        "email": f"{key}@example.test",
        "display_name": name,
        "is_platform_admin": False,
        "deleted_at": None,
    }
    for key, name in [
        ("driver1", "Driver One"),
        ("driver2", "Driver Two"),
        ("owner", "Owner"),
        ("staff", "Staff"),
    ]
]
OPERATORS = [
    {"user_id": "seed-owner", "tenant_id": TENANT_ID, "role": "owner"},
    {"user_id": "seed-staff", "tenant_id": TENANT_ID, "role": "staff"},
]
VEHICLES = [
    {
        "id": _id(20 + number),
        "owner_user_id": f"seed-driver{number}",
        "plate": f"D100{number}TST",
        "plate_display": f"D 100{number} TST",
        "kind": "car",
        "deleted_at": None,
    }
    for number in (1, 2)
]
