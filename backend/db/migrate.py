"""Apply SQL migrations in order using psycopg if installed (Task 2). Not run in CI without a database."""
from pathlib import Path

MIGRATIONS = Path(__file__).parent / "migrations"


def list_migrations() -> list[Path]:
    return sorted(MIGRATIONS.glob("*.sql"))


def apply(dsn: str) -> list[str]:
    try:
        import psycopg
    except ImportError as exc:
        raise RuntimeError("install psycopg[binary] to run migrations") from exc
    applied = []
    with psycopg.connect(dsn) as conn:
        for path in list_migrations():
            conn.execute(path.read_text(encoding="utf-8"))
            applied.append(path.name)
    return applied
