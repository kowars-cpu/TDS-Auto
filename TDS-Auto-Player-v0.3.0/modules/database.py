import sqlite3, json
from pathlib import Path

class Database:
    def __init__(self,path):
        self.path=Path(path); self.path.parent.mkdir(parents=True,exist_ok=True)
        with self.connect() as c:
            c.executescript("""
            CREATE TABLE IF NOT EXISTS strategies(id INTEGER PRIMARY KEY, name TEXT UNIQUE, payload TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS loadouts(id INTEGER PRIMARY KEY, name TEXT UNIQUE, towers TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS maps(id INTEGER PRIMARY KEY, name TEXT UNIQUE, difficulty TEXT, modes TEXT, notes TEXT DEFAULT '');
            CREATE TABLE IF NOT EXISTS tests(id INTEGER PRIMARY KEY, strategy TEXT, ok INTEGER, warnings INTEGER, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
            CREATE TABLE IF NOT EXISTS notifications(id INTEGER PRIMARY KEY, message TEXT, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
            """)
    def connect(self): return sqlite3.connect(self.path)
    def count(self,table):
        with self.connect() as c: return c.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    def save_strategy(self,name,payload):
        with self.connect() as c: c.execute("INSERT INTO strategies(name,payload) VALUES(?,?) ON CONFLICT(name) DO UPDATE SET payload=excluded.payload",(name,json.dumps(payload,ensure_ascii=False)))
    def get_strategy(self,name):
        with self.connect() as c: row=c.execute("SELECT payload FROM strategies WHERE name=?",(name,)).fetchone()
        return json.loads(row[0]) if row else None
    def save_loadout(self,name,towers):
        with self.connect() as c: c.execute("INSERT INTO loadouts(name,towers) VALUES(?,?) ON CONFLICT(name) DO UPDATE SET towers=excluded.towers",(name,json.dumps(towers,ensure_ascii=False)))
    def seed_maps(self,maps):
        with self.connect() as c:
            for m in maps: c.execute("INSERT INTO maps(name,difficulty,modes,notes) VALUES(?,?,?,?) ON CONFLICT(name) DO UPDATE SET difficulty=excluded.difficulty,modes=excluded.modes",(m["name"],m["difficulty"],m["modes"],m.get("notes","")))
    def get_maps(self):
        with self.connect() as c: rows=c.execute("SELECT name,difficulty,modes,notes FROM maps ORDER BY name").fetchall()
        return [dict(name=a,difficulty=b,modes=c,notes=d) for a,b,c,d in rows]
    def add_test(self,name,ok,warnings):
        with self.connect() as c: c.execute("INSERT INTO tests(strategy,ok,warnings) VALUES(?,?,?)",(name,int(ok),warnings))
    def failed_tests(self):
        with self.connect() as c: return c.execute("SELECT COUNT(*) FROM tests WHERE ok=0").fetchone()[0]
    def get_notifications(self):
        with self.connect() as c: rows=c.execute("SELECT message FROM notifications ORDER BY id DESC LIMIT 100").fetchall()
        return [r[0] for r in rows]
    def clear_notifications(self):
        with self.connect() as c: c.execute("DELETE FROM notifications")
