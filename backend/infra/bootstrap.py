from pathlib import Path

from infra.config import DEMO_PASSWORD
from infra.db import tx
from infra.roles import Role
from infra.security import password_hash

MIGRATIONS = Path(__file__).resolve().parent.parent / "migrations"

STATE_ENUM_SQL = "state IN ('draft','locked','handed','retired','stale','invalid')"


def ensure_state_enum(db):
    """Best-effort: replace the original 4-value state CHECK so 'stale' can be stored.

    全新库的 10_bounce.sql 已包含扩展枚举；这里只处理旧库。任何失败都不阻断启动——
    业务层会退化为仅写 stale 标记位，API 序列化出的状态保持一致。
    """
    try:
        row = db.one(
            """SELECT cc.constraint_name AS name, cc.check_clause AS clause
               FROM information_schema.check_constraints cc
               JOIN information_schema.table_constraints tc
                 ON tc.constraint_schema = cc.constraint_schema
                AND tc.constraint_name = cc.constraint_name
               WHERE cc.constraint_schema = DATABASE()
                 AND tc.table_name = 'dial_profiles'
                 AND cc.check_clause LIKE '%%retired%%'
                 AND cc.check_clause NOT LIKE '%%stale%%'
               LIMIT 1""",
        )
        if not row:
            return
        name = row["name"]
        version = (db.one("SELECT VERSION() AS v") or {}).get("v", "")
        statements = [f"ALTER TABLE dial_profiles DROP CHECK `{name}`"]
        if "mariadb" in version.lower():
            statements = [
                f"ALTER TABLE dial_profiles DROP CONSTRAINT `{name}`",
                f"ALTER TABLE dial_profiles DROP CHECK `{name}`",
            ]
        for statement in statements:
            try:
                db.execute(statement)
                break
            except Exception:
                if statement is statements[-1]:
                    raise
        db.execute(
            f"ALTER TABLE dial_profiles ADD CONSTRAINT chk_profile_state_v2 CHECK ({STATE_ENUM_SQL})",
        )
    except Exception:
        import logging
        logging.getLogger("hexin.bootstrap").info(
            "state CHECK 扩展未执行，将使用 stale 标记位表达失效状态", exc_info=True,
        )


def migrate():
    with tx() as db:
        db.execute("""CREATE TABLE IF NOT EXISTS schema_migrations (
                       migration VARCHAR(120) PRIMARY KEY)""")
        db.execute("""CREATE TABLE IF NOT EXISTS users (
                       email VARCHAR(150) PRIMARY KEY,
                       password_hash VARCHAR(200) NOT NULL,
                       role VARCHAR(20) NOT NULL CHECK (role IN ('viewer','operator','admin')))""")
        db.execute("""CREATE TABLE IF NOT EXISTS audit_events (
                       request_id VARCHAR(40) PRIMARY KEY, actor VARCHAR(150) NOT NULL,
                       verb VARCHAR(20) NOT NULL, path VARCHAR(500) NOT NULL,
                       status_code INTEGER NOT NULL, occurred_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
        for source in sorted(MIGRATIONS.glob("*.sql")):
            if db.one("SELECT migration FROM schema_migrations WHERE migration=%s", (source.name,)):
                continue
            for statement in source.read_text(encoding="utf-8").split(";"):
                if statement.strip():
                    db.execute(statement)
            db.execute("INSERT INTO schema_migrations(migration) VALUES (%s)", (source.name,))
        ensure_state_enum(db)


def seed_demo():
    from domain import seed
    with tx() as db:
        for role in Role:
            email = f"{role.value}@demo.test"
            if not db.one("SELECT email FROM users WHERE email=%s", (email,)):
                db.execute("INSERT INTO users(email,password_hash,role) VALUES (%s,%s,%s)",
                           (email, password_hash(DEMO_PASSWORD), role.value))
        result = seed(db)
        return {"accounts": db.one("SELECT COUNT(*) AS n FROM users")["n"],
                "domain": result}
