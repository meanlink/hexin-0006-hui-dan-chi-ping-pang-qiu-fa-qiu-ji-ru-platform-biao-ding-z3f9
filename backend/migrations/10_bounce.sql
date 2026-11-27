CREATE TABLE IF NOT EXISTS court_zones (
    code VARCHAR(15) PRIMARY KEY,
    label VARCHAR(60) NOT NULL,
    x_min DOUBLE NOT NULL,
    x_max DOUBLE NOT NULL,
    y_min DOUBLE NOT NULL,
    y_max DOUBLE NOT NULL,
    CHECK (0 < x_min AND x_min < x_max AND x_max <= 137),
    CHECK (-76 <= y_min AND y_min < y_max AND y_max <= 76)
);

CREATE TABLE IF NOT EXISTS dial_profiles (
    code VARCHAR(40) PRIMARY KEY,
    zone_code VARCHAR(15) NOT NULL,
    training_group VARCHAR(50) NOT NULL,
    rpm INT NOT NULL CHECK (rpm BETWEEN 850 AND 2000),
    tilt DOUBLE NOT NULL CHECK (tilt BETWEEN 8 AND 32),
    mount_point VARCHAR(10) NOT NULL CHECK (mount_point IN ('left','center','right')),
    feed VARCHAR(12) NOT NULL CHECK (feed IN ('flat','topspin')),
    predicted_x DOUBLE NOT NULL,
    predicted_y DOUBLE NOT NULL,
    mae_x DOUBLE NOT NULL,
    mae_y DOUBLE NOT NULL,
    sweep_count INT NOT NULL CHECK (sweep_count >= 20),
    state VARCHAR(12) NOT NULL CHECK (state IN ('draft','locked','handed','retired','stale','invalid')),
    proposed_by VARCHAR(150) NOT NULL,
    proposed_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    locked_by VARCHAR(150),
    locked_at TIMESTAMP NULL,
    received_by VARCHAR(80),
    received_at TIMESTAMP NULL,
    stale TINYINT(1) NOT NULL DEFAULT 0,
    stale_reason VARCHAR(300),
    invalidated_at TIMESTAMP NULL,
    request_key VARCHAR(80),
    UNIQUE KEY uq_profile_request_key (request_key),
    FOREIGN KEY (zone_code) REFERENCES court_zones(code)
);

CREATE TABLE IF NOT EXISTS feed_observations (
    code VARCHAR(24) PRIMARY KEY,
    profile_code VARCHAR(40),
    sweep_code VARCHAR(18) NOT NULL,
    rpm INT NOT NULL CHECK (rpm BETWEEN 850 AND 2000),
    tilt DOUBLE NOT NULL CHECK (tilt BETWEEN 8 AND 32),
    mount_point VARCHAR(10) NOT NULL CHECK (mount_point IN ('left','center','right')),
    feed VARCHAR(12) NOT NULL CHECK (feed IN ('flat','topspin')),
    observed_x DOUBLE NOT NULL CHECK (observed_x BETWEEN -20 AND 170),
    observed_y DOUBLE NOT NULL CHECK (observed_y BETWEEN -100 AND 100),
    recorded_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (profile_code) REFERENCES dial_profiles(code)
);

-- 整组参考扫档撤出训练：只做软标记，feed_observations 中的原始落点保留可查。
CREATE TABLE IF NOT EXISTS sweep_withdrawals (
    sweep_code VARCHAR(18) PRIMARY KEY,
    reason VARCHAR(300),
    withdrawn_by VARCHAR(150) NOT NULL,
    withdrawn_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 每份荐档实际入模的扫档组快照，交付后仍可追溯。
CREATE TABLE IF NOT EXISTS profile_sweeps (
    profile_code VARCHAR(40) NOT NULL,
    sweep_code VARCHAR(18) NOT NULL,
    PRIMARY KEY (profile_code, sweep_code),
    FOREIGN KEY (profile_code) REFERENCES dial_profiles(code) ON DELETE CASCADE
);
