from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class FormationSlot:
    slot_id: str
    position: str


@dataclass(frozen=True, slots=True)
class Formation:
    code: str
    name: str
    slots: tuple[FormationSlot, ...]


FORMATIONS: dict[str, Formation] = {
    "4-3-3": Formation(
        code="4-3-3",
        name="4-3-3",
        slots=(
            FormationSlot("GK", "GK"),
            FormationSlot("LB", "LB"),
            FormationSlot("CB1", "CB"),
            FormationSlot("CB2", "CB"),
            FormationSlot("RB", "RB"),
            FormationSlot("CM1", "CM"),
            FormationSlot("CM2", "CM"),
            FormationSlot("CM3", "CM"),
            FormationSlot("LW", "LW"),
            FormationSlot("ST", "ST"),
            FormationSlot("RW", "RW"),
        ),
    ),
    "4-2-3-1": Formation(
        code="4-2-3-1",
        name="4-2-3-1",
        slots=(
            FormationSlot("GK", "GK"),
            FormationSlot("LB", "LB"),
            FormationSlot("CB1", "CB"),
            FormationSlot("CB2", "CB"),
            FormationSlot("RB", "RB"),
            FormationSlot("CDM1", "CDM"),
            FormationSlot("CDM2", "CDM"),
            FormationSlot("LW", "LW"),
            FormationSlot("CAM", "CAM"),
            FormationSlot("RW", "RW"),
            FormationSlot("ST", "ST"),
        ),
    ),
    "4-4-2": Formation(
        code="4-4-2",
        name="4-4-2",
        slots=(
            FormationSlot("GK", "GK"),
            FormationSlot("LB", "LB"),
            FormationSlot("CB1", "CB"),
            FormationSlot("CB2", "CB"),
            FormationSlot("RB", "RB"),
            FormationSlot("LM", "LM"),
            FormationSlot("CM1", "CM"),
            FormationSlot("CM2", "CM"),
            FormationSlot("RM", "RM"),
            FormationSlot("ST1", "ST"),
            FormationSlot("ST2", "ST"),
        ),
    ),
    "3-5-2": Formation(
        code="3-5-2",
        name="3-5-2",
        slots=(
            FormationSlot("GK", "GK"),
            FormationSlot("CB1", "CB"),
            FormationSlot("CB2", "CB"),
            FormationSlot("CB3", "CB"),
            FormationSlot("LWB", "LWB"),
            FormationSlot("CM1", "CM"),
            FormationSlot("CM2", "CM"),
            FormationSlot("CAM", "CAM"),
            FormationSlot("RWB", "RWB"),
            FormationSlot("ST1", "ST"),
            FormationSlot("ST2", "ST"),
        ),
    ),
    "4-1-2-1-2": Formation(
        code="4-1-2-1-2",
        name="4-1-2-1-2",
        slots=(
            FormationSlot("GK", "GK"),
            FormationSlot("LB", "LB"),
            FormationSlot("CB1", "CB"),
            FormationSlot("CB2", "CB"),
            FormationSlot("RB", "RB"),
            FormationSlot("CDM", "CDM"),
            FormationSlot("CM1", "CM"),
            FormationSlot("CM2", "CM"),
            FormationSlot("CAM", "CAM"),
            FormationSlot("ST1", "ST"),
            FormationSlot("ST2", "ST"),
        ),
    ),
    "3-4-3": Formation(
        code="3-4-3",
        name="3-4-3",
        slots=(
            FormationSlot("GK", "GK"),
            FormationSlot("CB1", "CB"),
            FormationSlot("CB2", "CB"),
            FormationSlot("CB3", "CB"),
            FormationSlot("LM", "LM"),
            FormationSlot("CM1", "CM"),
            FormationSlot("CM2", "CM"),
            FormationSlot("RM", "RM"),
            FormationSlot("LW", "LW"),
            FormationSlot("ST", "ST"),
            FormationSlot("RW", "RW"),
        ),
    ),
    "5-3-2": Formation(
        code="5-3-2",
        name="5-3-2",
        slots=(
            FormationSlot("GK", "GK"),
            FormationSlot("LWB", "LWB"),
            FormationSlot("CB1", "CB"),
            FormationSlot("CB2", "CB"),
            FormationSlot("CB3", "CB"),
            FormationSlot("RWB", "RWB"),
            FormationSlot("CM1", "CM"),
            FormationSlot("CM2", "CM"),
            FormationSlot("CM3", "CM"),
            FormationSlot("ST1", "ST"),
            FormationSlot("ST2", "ST"),
        ),
    ),
}

FORMATION_CODES: tuple[str, ...] = tuple(FORMATIONS.keys())
FORMATION_CODES_SQL = ", ".join(f"'{code}'" for code in FORMATION_CODES)
