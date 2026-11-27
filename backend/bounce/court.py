from math import dist

from fastapi import HTTPException

from .constants import Mount, REPEAT_COUNT, TOLERANCE_CM


def in_zone(zone, x, y):
    return zone['x_min'] <= x <= zone['x_max'] and zone['y_min'] <= y <= zone['y_max']


def clear_for_machine(rpm, tilt, mount):
    # Below 14 degrees the sideline rail leaves less room for the launching head.
    if mount != Mount.CENTER and tilt < 14:
        return False
    return not (rpm > 1800 and tilt < 12)


def validate_repeats(repeats, zone):
    if len(repeats) < REPEAT_COUNT:
        raise HTTPException(409, '锁定前需要 30 分钟内三次实际落点。')
    if any(not in_zone(zone, row['observed_x'], row['observed_y']) for row in repeats):
        raise HTTPException(409, '有重复球落在目标区外，须调整参数并重新标定。')
    points = [(row['observed_x'], row['observed_y']) for row in repeats]
    if max(dist(left, right) for left in points for right in points) > TOLERANCE_CM:
        raise HTTPException(409, f'重复球最大离散超过 {TOLERANCE_CM} cm。')
