from sqlalchemy.orm import Session

from app.models.system_setting import SystemSetting

REGISTRATION_ENABLED = "registration_enabled"
DEFAULTS = {REGISTRATION_ENABLED: "1"}


def get_value(db: Session, key: str) -> str:
    row = db.query(SystemSetting).filter(SystemSetting.key == key).first()
    if not row:
        value = DEFAULTS.get(key, "")
        db.add(SystemSetting(key=key, value=value))
        db.commit()
        return value
    return row.value


def set_value(db: Session, key: str, value: str) -> str:
    row = db.query(SystemSetting).filter(SystemSetting.key == key).first()
    if row:
        row.value = value
    else:
        db.add(SystemSetting(key=key, value=value))
    db.commit()
    return value


def is_registration_enabled(db: Session) -> bool:
    return get_value(db, REGISTRATION_ENABLED) == "1"


def set_registration_enabled(db: Session, enabled: bool) -> bool:
    set_value(db, REGISTRATION_ENABLED, "1" if enabled else "0")
    return enabled
