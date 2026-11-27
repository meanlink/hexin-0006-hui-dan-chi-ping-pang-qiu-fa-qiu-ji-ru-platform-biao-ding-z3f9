from .reference import ZONES, reference_feeds


def seed(db):
    for row in ZONES:
        db.execute(
            '''INSERT IGNORE INTO court_zones (code,label,x_min,x_max,y_min,y_max)
               VALUES (%s,%s,%s,%s,%s,%s)''', row,
        )
    if not db.one('SELECT code FROM feed_observations WHERE profile_code IS NULL LIMIT 1'):
        for row in reference_feeds():
            db.execute(
                '''INSERT IGNORE INTO feed_observations
                   (code,sweep_code,rpm,tilt,mount_point,feed,observed_x,observed_y,recorded_at)
                   VALUES (%s,%s,%s,%s,%s,%s,%s,%s,'2026-11-24 03:00:00')''', row,
            )
    db.execute(
        '''INSERT IGNORE INTO dial_profiles
           (code,zone_code,training_group,rpm,tilt,mount_point,feed,predicted_x,predicted_y,mae_x,
            mae_y,sweep_count,state,proposed_by,proposed_at,locked_by,locked_at,received_by,received_at)
           VALUES ('DP-CLUB-WED','BS-NEAR','周三基础班',1450,20,'center','flat',69.1,0.2,3.8,2.7,
                  150,'handed','operator@demo.test','2026-11-24 06:10:00',
                  'admin@demo.test','2026-11-24 06:23:00','球馆 李教练','2026-11-24 06:27:00')''',
    )
    for index, (x, y) in enumerate(((69.1, -1), (71.8, 1.9), (70, 2.8)), 1):
        db.execute(
            '''INSERT IGNORE INTO feed_observations
               (code,profile_code,sweep_code,rpm,tilt,mount_point,feed,observed_x,observed_y,recorded_at)
               VALUES (%s,'DP-CLUB-WED','DP-CLUB-WED',1450,20,'center','flat',%s,%s,'2026-11-24 06:18:00')''',
            (f'FT-CLUB-{index}', x, y),
        )
    # 已交付的种子档保留其“实际用过全部 150 组扫档”的追溯快照。
    for row in db.all(
        'SELECT DISTINCT sweep_code FROM feed_observations WHERE profile_code IS NULL ORDER BY sweep_code',
    ):
        db.execute(
            'INSERT IGNORE INTO profile_sweeps (profile_code, sweep_code) VALUES (%s, %s)',
            ('DP-CLUB-WED', row['sweep_code']),
        )
    return {table: db.one(f'SELECT COUNT(*) AS n FROM {table}')['n']
            for table in ('court_zones','dial_profiles','feed_observations')}
