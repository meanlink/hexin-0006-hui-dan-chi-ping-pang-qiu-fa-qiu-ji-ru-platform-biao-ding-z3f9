-- 增量：参考扫档整组撤出训练 + 荐档失效/幂等/用档追溯。
-- 对已执行过 10_bounce.sql 的库补列补表；全新库上所有守卫均为空操作。
-- state 枚举的扩展由 infra.bootstrap.ensure_state_enum 按数据库方言尽力处理，
-- 即使旧约束无法替换，失效仍会通过 stale 标记位生效（API 状态一致）。

CREATE TABLE IF NOT EXISTS sweep_withdrawals (
    sweep_code VARCHAR(18) PRIMARY KEY,
    reason VARCHAR(300),
    withdrawn_by VARCHAR(150) NOT NULL,
    withdrawn_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS profile_sweeps (
    profile_code VARCHAR(40) NOT NULL,
    sweep_code VARCHAR(18) NOT NULL,
    PRIMARY KEY (profile_code, sweep_code),
    FOREIGN KEY (profile_code) REFERENCES dial_profiles(code) ON DELETE CASCADE
);

SET @ddl = (SELECT IF(COUNT(*) = 0,
    'ALTER TABLE dial_profiles ADD COLUMN stale TINYINT(1) NOT NULL DEFAULT 0',
    'SELECT 1')
    FROM information_schema.columns
    WHERE table_schema = DATABASE() AND table_name = 'dial_profiles' AND column_name = 'stale');
PREPARE hexin_stmt FROM @ddl; EXECUTE hexin_stmt; DEALLOCATE PREPARE hexin_stmt;

SET @ddl = (SELECT IF(COUNT(*) = 0,
    'ALTER TABLE dial_profiles ADD COLUMN stale_reason VARCHAR(300) NULL',
    'SELECT 1')
    FROM information_schema.columns
    WHERE table_schema = DATABASE() AND table_name = 'dial_profiles' AND column_name = 'stale_reason');
PREPARE hexin_stmt FROM @ddl; EXECUTE hexin_stmt; DEALLOCATE PREPARE hexin_stmt;

SET @ddl = (SELECT IF(COUNT(*) = 0,
    'ALTER TABLE dial_profiles ADD COLUMN invalidated_at TIMESTAMP NULL',
    'SELECT 1')
    FROM information_schema.columns
    WHERE table_schema = DATABASE() AND table_name = 'dial_profiles' AND column_name = 'invalidated_at');
PREPARE hexin_stmt FROM @ddl; EXECUTE hexin_stmt; DEALLOCATE PREPARE hexin_stmt;

SET @ddl = (SELECT IF(COUNT(*) = 0,
    'ALTER TABLE dial_profiles ADD COLUMN request_key VARCHAR(80) NULL',
    'SELECT 1')
    FROM information_schema.columns
    WHERE table_schema = DATABASE() AND table_name = 'dial_profiles' AND column_name = 'request_key');
PREPARE hexin_stmt FROM @ddl; EXECUTE hexin_stmt; DEALLOCATE PREPARE hexin_stmt;

SET @ddl = (SELECT IF(COUNT(*) = 0,
    'ALTER TABLE dial_profiles ADD UNIQUE KEY uq_profile_request_key (request_key)',
    'SELECT 1')
    FROM information_schema.statistics
    WHERE table_schema = DATABASE() AND table_name = 'dial_profiles'
      AND index_name = 'uq_profile_request_key');
PREPARE hexin_stmt FROM @ddl; EXECUTE hexin_stmt; DEALLOCATE PREPARE hexin_stmt;

-- 注：全新库的 10_bounce.sql 已把 code 建为 VARCHAR(40)；旧库维持 VARCHAR(20)，
-- 服务端幂等草稿码（DP- + 14 位）始终兼容，调用方自带超长码会在参数校验处被拒绝。
