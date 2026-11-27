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
    code VARCHAR(20) PRIMARY KEY,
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
    state VARCHAR(12) NOT NULL CHECK (state IN ('draft','locked','handed','retired')),
    proposed_by VARCHAR(150) NOT NULL,
    proposed_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    locked_by VARCHAR(150),
    locked_at TIMESTAMP NULL,
    received_by VARCHAR(80),
    received_at TIMESTAMP NULL,
    FOREIGN KEY (zone_code) REFERENCES court_zones(code)
);

CREATE TABLE IF NOT EXISTS feed_observations (
    code VARCHAR(24) PRIMARY KEY,
    profile_code VARCHAR(20),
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
