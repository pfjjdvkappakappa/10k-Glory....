"""Shared Homer loadout and active-skill wire helpers for the 10k Glory bot."""
from __future__ import annotations

import os
from typing import List, Optional

HOMER_CHARACTER_ID = 102000037
HOMER_ACTIVE_SKILL_ID = 5506
HOMER_PASSIVE_SKILL_IDS = (706, 4806, 4106)
CMD_USE_ACTIVE_SKILL = 248

try:
    SKILL_COOLDOWN_SEC = max(1.0, float(os.environ.get("CHARACTER_SKILL_COOLDOWN_SEC", "60")))
except (TypeError, ValueError):
    SKILL_COOLDOWN_SEC = 60.0


def encode_varint(value: int) -> bytes:
    value = int(value)
    if value < 0:
        value &= 0xFFFFFFFFFFFFFFFF
    out = bytearray()
    while value > 0x7F:
        out.append((value & 0x7F) | 0x80)
        value >>= 7
    out.append(value & 0x7F)
    return bytes(out)


def pb_varint(field_num: int, value: int) -> bytes:
    return encode_varint((int(field_num) << 3) | 0) + encode_varint(value)


def pb_length(field_num: int, value: bytes | str) -> bytes:
    raw = value.encode("utf-8") if isinstance(value, str) else bytes(value)
    return encode_varint((int(field_num) << 3) | 2) + encode_varint(len(raw)) + raw


def build_preset_wire(
    character_id: int = HOMER_CHARACTER_ID,
    active_skill_id: int = HOMER_ACTIVE_SKILL_ID,
    passive_skill_ids: Optional[List[int]] = None,
    preset_id: int = 1,
    preset_name: str = "HOMER PRESET",
) -> bytes:
    """Build the SelectPresetLoadout payload used by homer.py."""
    passives = [int(v) for v in (passive_skill_ids or HOMER_PASSIVE_SKILL_IDS) if int(v) > 0][:3]
    character_id = int(character_id)
    active_skill_id = int(active_skill_id)

    f1 = pb_varint(1, character_id)
    f2 = bytearray()
    f2.extend(pb_varint(1, character_id))
    f2.extend(pb_length(2, b"".join(encode_varint(i) for i in range(4))))
    skills = ([active_skill_id] if active_skill_id > 0 else [0]) + passives
    skills = (skills + [0, 0, 0, 0])[:4]
    f2.extend(pb_length(3, b"".join(encode_varint(i) for i in skills)))
    f2.extend(pb_length(4, b"".join(encode_varint(0) for _ in range(4))))

    entry = bytearray()
    entry.extend(pb_varint(1, int(preset_id)))
    entry.extend(pb_varint(2, character_id))
    active_slot = pb_varint(2, active_skill_id) if active_skill_id > 0 else b""
    entry.extend(pb_length(3, active_slot))
    for idx, skill_id in enumerate(passives, start=1):
        slot = pb_varint(1, idx) + pb_varint(2, skill_id)
        entry.extend(pb_length(3, slot))
    entry.extend(pb_length(6, preset_name))

    return (
        pb_length(1, f1)
        + pb_length(2, bytes(f2))
        + pb_length(6, pb_length(1, bytes(entry)))
        + pb_varint(11, 1)
    )


def _crc16(data: bytes) -> int:
    crc = 0xFFFF
    for byte in data:
        crc ^= byte << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) if crc & 0x8000 else (crc << 1)
            crc &= 0xFFFF
    return crc


def build_skill_payload(
    player_id: int,
    skill_id: int = HOMER_ACTIVE_SKILL_ID,
    x: int = 0,
    y: int = 0,
    z: int = 0,
    target_id: int = 0,
) -> bytes:
    """Build the skill body used by skilluse.py, with a trailing CRC16."""
    body = bytearray()
    for value in (player_id, skill_id, x, y, z):
        body.extend(encode_varint(int(value)))
    for _ in range(3):
        body.extend((0).to_bytes(2, "little", signed=True))
    body.extend(encode_varint(int(target_id)))
    body.extend(_crc16(bytes(body)).to_bytes(2, "big"))
    return bytes(body)


class HomorSkill:
    """Cooldown gate and payload builder for one configured Homer skill."""

    def __init__(self, skill_id: int = HOMER_ACTIVE_SKILL_ID,
                 cooldown: float = SKILL_COOLDOWN_SEC, first_delay: float = 1.0):
        self.skill_id = int(skill_id)
        self.cooldown = max(1.0, float(cooldown))
        self.first_delay = max(0.0, float(first_delay))
        self._last_cast = 0.0
        self._accepted_skill = None
        self.target_id = 0
        self._aim = {"x": 0, "y": 0, "z": 0}
        self.fire_count = 0
        self.skill_used = {}

    def rotate_skill_id(self):
        # A configured character owns one known active skill; never guess IDs.
        self.skill_id = HOMER_ACTIVE_SKILL_ID

    def mark_accepted(self, skill_id=None):
        self._accepted_skill = int(skill_id or self.skill_id)
        self.skill_id = self._accepted_skill

    def set_aim(self, x=None, y=None, z=None):
        for key, value in (("x", x), ("y", y), ("z", z)):
            if value is not None:
                self._aim[key] = int(value)

    def build_packet_body(self, player_id: int, tick: int = 0, target_id: int = 0) -> bytes:
        del tick  # The supplied game payload format does not carry tick here.
        return build_skill_payload(
            player_id=player_id,
            skill_id=self.skill_id,
            x=self._aim["x"], y=self._aim["y"], z=self._aim["z"],
            target_id=int(target_id or self.target_id or 0),
        )

    def should_cast(self, now: float, joined_at: Optional[float]) -> bool:
        if joined_at is None or now - joined_at < self.first_delay:
            return False
        return now - self._last_cast >= self.cooldown

    def mark_cast(self, now: float, skill_id=None):
        self._last_cast = float(now)
        self.fire_count += 1
        sid = int(skill_id or self.skill_id)
        self.skill_used[sid] = self.skill_used.get(sid, 0) + 1
