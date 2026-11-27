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
    STALE = 'stale'
    INVALID = 'invalid'


# 撤出扫档后，未交付（未交接给教练）的草稿/锁定档统一标记为失效。
INVALIDATED_STATES = (ProfileState.DRAFT, ProfileState.LOCKED)

MIN_SWEEP_GROUPS = 20
TOLERANCE_CM = 14
REPEAT_COUNT = 3
