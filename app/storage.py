"""SQLite persistence for queue entries and audit trail (stdlib sqlite3).

Entries are stored as JSON payloads with indexed columns for status/urgency,
so the schema survives additive field changes during a hackathon while still
being queryable. Use BVQ_DB=/path/file.db for persistence (Docker volume);
default :memory: keeps the judge demo zero-setup.
"""
import json, sqlite3, threading


class Storage:
    def __init__(self, path=":memory:"):
        self.path = path
        self._lock = threading.Lock()
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        with self._lock:
            self._conn.execute("PRAGMA journal_mode=WAL")
            self._conn.execute("PRAGMA synchronous=NORMAL")
            self._conn.execute("PRAGMA busy_timeout=5000")
        with self._lock, self._conn:
            self._conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS entries (
                    id TEXT PRIMARY KEY, token TEXT UNIQUE NOT NULL,
                    status TEXT NOT NULL, urgency TEXT NOT NULL,
                    language TEXT NOT NULL, created INTEGER NOT NULL,
                    payload TEXT NOT NULL);
                CREATE INDEX IF NOT EXISTS idx_entries_status ON entries(status);
                CREATE INDEX IF NOT EXISTS idx_entries_urgency ON entries(urgency);
                CREATE INDEX IF NOT EXISTS idx_entries_created ON entries(created);
                CREATE TABLE IF NOT EXISTS audit (
                    seq INTEGER PRIMARY KEY AUTOINCREMENT, ts INTEGER NOT NULL,
                    action TEXT NOT NULL, token TEXT, name TEXT, detail TEXT);
                CREATE INDEX IF NOT EXISTS idx_audit_ts ON audit(ts);
                CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
                """)

    def save_entry(self, entry):
        with self._lock, self._conn:
            self._conn.execute(
                "INSERT OR REPLACE INTO entries VALUES (?,?,?,?,?,?,?)",
                (entry["id"], entry["token"], entry["status"], entry["urgency"],
                 entry["language"], entry["created"],
                 json.dumps(entry, ensure_ascii=False)))

    def load_entries(self):
        with self._lock:
            rows = self._conn.execute(
                "SELECT payload FROM entries ORDER BY created DESC").fetchall()
        return [json.loads(r["payload"]) for r in rows]

    def get_entry(self, entry_id):
        with self._lock:
            row = self._conn.execute(
                "SELECT payload FROM entries WHERE id=?", (entry_id,)).fetchone()
        return json.loads(row["payload"]) if row else None

    def audit(self, ts, action, token, name, detail=""):
        with self._lock, self._conn:
            self._conn.execute(
                "INSERT INTO audit(ts,action,token,name,detail) VALUES (?,?,?,?,?)",
                (ts, action, token, name, detail))

    def load_audit(self, limit=50):
        with self._lock:
            rows = self._conn.execute(
                "SELECT ts,action,token,name,detail FROM audit ORDER BY seq DESC LIMIT ?",
                (limit,)).fetchall()
        return [dict(r) for r in rows]

    def clear(self):
        with self._lock, self._conn:
            self._conn.execute("DELETE FROM entries")
            self._conn.execute("DELETE FROM audit")

    def counts(self):
        with self._lock:
            rows = self._conn.execute(
                "SELECT status, COUNT(*) c FROM entries GROUP BY status").fetchall()
        return {r["status"]: r["c"] for r in rows}
