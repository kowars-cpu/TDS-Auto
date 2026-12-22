import json
import sqlite3
from pathlib import Path


class Database:
    """Small SQLite repository for TDS Auto Player."""

    TABLES = {"strategies", "loadouts", "maps", "tests"}

    def __init__(self, path, builtin_maps=None):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as connection:
            connection.executescript("""
                CREATE TABLE IF NOT EXISTS strategies(
                    id INTEGER PRIMARY KEY,
                    name TEXT UNIQUE NOT NULL,
                    payload TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS loadouts(
                    id INTEGER PRIMARY KEY,
                    name TEXT UNIQUE NOT NULL,
                    towers TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS maps(
                    id INTEGER PRIMARY KEY,
                    name TEXT UNIQUE NOT NULL,
                    difficulty TEXT,
                    modes TEXT,
                    notes TEXT DEFAULT ''
                );
                CREATE TABLE IF NOT EXISTS tests(
                    id INTEGER PRIMARY KEY,
                    strategy TEXT NOT NULL,
                    ok INTEGER NOT NULL,
                    warnings INTEGER NOT NULL,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                );
                CREATE TABLE IF NOT EXISTS notifications(
                    id INTEGER PRIMARY KEY,
                    message TEXT NOT NULL,
                    created_at TEXT DEFAULT CURRENT_TIMESTAMP
                );
            """)
        if builtin_maps:
            self.seed_maps(builtin_maps)

    def connect(self):
        connection = sqlite3.connect(self.path, timeout=10)
        connection.execute("PRAGMA foreign_keys = ON")
        return connection

    def notify(self, message):
        with self.connect() as connection:
            connection.execute(
                "INSERT INTO notifications(message) VALUES(?)", (str(message),)
            )

    def count(self, table):
        if table not in self.TABLES:
            raise ValueError(f"Unknown table: {table}")
        with self.connect() as connection:
            return connection.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]

    def save_strategy(self, name, payload):
        if not name or not isinstance(payload, dict):
            raise ValueError("A strategy needs a name and a valid data object.")
        encoded = json.dumps(payload, ensure_ascii=False)
        with self.connect() as connection:
            connection.execute(
                """INSERT INTO strategies(name, payload) VALUES(?, ?)
                   ON CONFLICT(name) DO UPDATE SET payload=excluded.payload""",
                (name.strip(), encoded),
            )
        self.notify(f"Стратегия «{name.strip()}» сохранена.")

    def get_strategy(self, name):
        if not name:
            return None
        with self.connect() as connection:
            row = connection.execute(
                "SELECT payload FROM strategies WHERE name=?", (name.strip(),)
            ).fetchone()
        if not row:
            return None
        try:
            return json.loads(row[0])
        except (TypeError, json.JSONDecodeError):
            return None

    def save_loadout(self, name, towers):
        if not name or not isinstance(towers, list):
            raise ValueError("A loadout needs a name and a list of towers.")
        with self.connect() as connection:
            connection.execute(
                """INSERT INTO loadouts(name, towers) VALUES(?, ?)
                   ON CONFLICT(name) DO UPDATE SET towers=excluded.towers""",
                (name.strip(), json.dumps(towers, ensure_ascii=False)),
            )
        self.notify(f"Набор «{name.strip()}» сохранён.")

    def seed_maps(self, maps):
        with self.connect() as connection:
            for item in maps:
                connection.execute(
                    """INSERT INTO maps(name, difficulty, modes, notes)
                       VALUES(?, ?, ?, ?)
                       ON CONFLICT(name) DO UPDATE SET
                         difficulty=excluded.difficulty,
                         modes=excluded.modes,
                         notes=excluded.notes""",
                    (
                        item["name"],
                        item.get("difficulty", "Unknown"),
                        item.get("modes", ""),
                        item.get("notes", ""),
                    ),
                )

    def get_maps(self):
        with self.connect() as connection:
            rows = connection.execute(
                "SELECT name, difficulty, modes, notes FROM maps ORDER BY name"
            ).fetchall()
        return [
            {"name": name, "difficulty": difficulty, "modes": modes, "notes": notes}
            for name, difficulty, modes, notes in rows
        ]

    def add_test(self, name, ok, warnings):
        with self.connect() as connection:
            connection.execute(
                "INSERT INTO tests(strategy, ok, warnings) VALUES(?, ?, ?)",
                (name, int(bool(ok)), int(warnings)),
            )
        result = "успешно" if ok else "с предупреждениями"
        self.notify(f"Проверка «{name}»: {result}.")

    def failed_tests(self):
        with self.connect() as connection:
            return connection.execute(
                "SELECT COUNT(*) FROM tests WHERE ok=0"
            ).fetchone()[0]

    def get_notifications(self):
        with self.connect() as connection:
            rows = connection.execute(
                "SELECT message FROM notifications ORDER BY id DESC LIMIT 100"
            ).fetchall()
        return [row[0] for row in rows]

    def clear_notifications(self):
        with self.connect() as connection:
            connection.execute("DELETE FROM notifications")
