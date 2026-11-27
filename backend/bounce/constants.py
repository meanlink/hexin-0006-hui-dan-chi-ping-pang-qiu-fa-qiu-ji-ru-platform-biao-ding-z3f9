from enum import StrEnum


class Mount(StrEnum):
    LEFT = 'left'
    CENTER = 'center'
    RIGHT = 'right'


class Feed(StrEnum):
    FLAT = 'flat'
    TOPSPIN = 'topspin'


class ProfileState(StrEnum):
    DRAFT = 'draft'
    LOCKED = 'locked'
    HANDED = 'handed'
    RETIRED = 'retired'


TOLERANCE_CM = 14
REPEAT_COUNT = 3
