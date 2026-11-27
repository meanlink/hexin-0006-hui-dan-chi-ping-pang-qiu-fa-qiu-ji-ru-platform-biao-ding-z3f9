"""Group-aware two-axis random forest for the landing center."""

from itertools import product
from math import dist

from sklearn.ensemble import RandomForestRegressor
from sklearn.metrics import mean_absolute_error
from sklearn.model_selection import GroupShuffleSplit

from .constants import MIN_SWEEP_GROUPS, Feed, Mount
from .court import clear_for_machine, in_zone

FIT_SEED = 25


class InsufficientSamples(ValueError):
    """有效校准扫档组不足 MIN_SWEEP_GROUPS（业务语义：缺样）。"""

    code = 'insufficient_samples'

    def __init__(self, count, minimum=MIN_SWEEP_GROUPS):
        self.count = count
        self.minimum = minimum
        super().__init__(
            f'缺样：至少需要 {minimum} 组校准档位，撤出后当前仅剩 {count} 组可用扫档。'
        )


def features(rpm, tilt, mount, feed):
    return [rpm, tilt, int(mount == Mount.LEFT), int(mount == Mount.RIGHT), int(feed == Feed.TOPSPIN)]


def fit(rows):
    groups = [row['sweep_code'] for row in rows]
    count = len(set(groups))
    if count < MIN_SWEEP_GROUPS:
        raise InsufficientSamples(count)
    x = [features(row['rpm'], row['tilt'], row['mount_point'], row['feed']) for row in rows]
    y = [[row['observed_x'], row['observed_y']] for row in rows]
    split = GroupShuffleSplit(n_splits=1, test_size=.25, random_state=FIT_SEED)
    i_fit, i_test = next(split.split(x, y, groups))
    model = RandomForestRegressor(
        n_estimators=36, random_state=FIT_SEED, max_depth=8, min_samples_leaf=2, n_jobs=1,
    )
    model.fit([x[i] for i in i_fit], [y[i] for i in i_fit])
    mae = mean_absolute_error([y[i] for i in i_test], model.predict([x[i] for i in i_test]), multioutput='raw_values')
    model.fit(x, y)
    return model, [round(float(value), 2) for value in mae], count


def suggest(model, zone, mount, feed):
    controls = [(rpm, tilt) for rpm, tilt in product(range(900, 2001, 100), range(9, 31, 2))
                if clear_for_machine(rpm, tilt, mount)]
    outcomes = model.predict([features(rpm, tilt, mount, feed) for rpm, tilt in controls])
    center = ((zone['x_min'] + zone['x_max']) / 2, (zone['y_min'] + zone['y_max']) / 2)
    choices = [
        (dist(point, center), rpm, tilt, round(float(point[0]), 2), round(float(point[1]), 2))
        for (rpm, tilt), point in zip(controls, outcomes, strict=True) if in_zone(zone, *point)
    ]
    if not choices:
        return None
    _, rpm, tilt, x, y = min(choices)
    return rpm, tilt, x, y
