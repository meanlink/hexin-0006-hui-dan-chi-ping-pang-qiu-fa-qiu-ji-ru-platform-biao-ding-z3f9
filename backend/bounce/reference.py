"""Synthetic reference sweep with two throws at every combination."""

from itertools import product
from random import Random

ZONES = (
    ('BS-NEAR', '中路控短', 48, 89, -30, 30),
    ('BS-LINE', '右角送长', 70, 119, 26, 59),
    ('BS-CROSS', '左线训练', 69, 116, -60, -24),
)


def reference_feeds():
    rng = Random(20261125)
    settings = product((950, 1200, 1450, 1700, 1900), (10, 15, 20, 25, 30),
                       ('left', 'center', 'right'), ('flat', 'topspin'))
    for index, (rpm, tilt, mount, feed) in enumerate(settings, 1):
        sweep = f'SV-{index:03}'
        mount_y = {'left': -43, 'center': 0, 'right': 43}[mount]
        for trial in range(2):
            x = 25 + .037*(rpm - 850) + 1.75*(tilt - 8) + (5 if feed == 'topspin' else 0)
            y = mount_y + (.07*(tilt - 17)) + (4.5 if feed == 'topspin' else 0)
            yield (f'{sweep}-{trial + 1}', sweep, rpm, tilt, mount, feed,
                   round(x + rng.gauss(0, 2.0), 2), round(y + rng.gauss(0, 1.5), 2))
