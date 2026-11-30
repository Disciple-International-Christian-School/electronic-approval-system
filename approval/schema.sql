PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS people (
 id TEXT PRIMARY KEY, role TEXT NOT NULL CHECK(role IN ('student','admin','reviewer')),
 name TEXT NOT NULL, student_no TEXT UNIQUE, email TEXT,
 CHECK(role!='student' OR student_no IS NOT NULL)
);
CREATE TABLE IF NOT EXISTS routes (
 label TEXT PRIMARY KEY, reviewers TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS cases (
 receipt TEXT PRIMARY KEY, state TEXT NOT NULL CHECK(state IN ('submitted','waiting','changes','approved','rejected')),
 owner TEXT REFERENCES people, route TEXT REFERENCES routes, members TEXT NOT NULL DEFAULT '[]',
 step INTEGER NOT NULL DEFAULT 0, version INTEGER NOT NULL DEFAULT 1,
 waiting_since INTEGER, created INTEGER NOT NULL, digest TEXT NOT NULL, pdf BLOB NOT NULL,
 CHECK ((state='waiting')=(waiting_since IS NOT NULL)),
 CHECK (state='submitted' OR (owner IS NOT NULL AND route IS NOT NULL))
);
CREATE TABLE IF NOT EXISTS history (
 id INTEGER PRIMARY KEY, receipt TEXT NOT NULL REFERENCES cases, ts INTEGER NOT NULL, version INTEGER NOT NULL,
 step INTEGER NOT NULL, assigned TEXT REFERENCES people, actor TEXT NOT NULL REFERENCES people,
 action TEXT NOT NULL, reason TEXT NOT NULL, digest TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS notices (
 id INTEGER PRIMARY KEY, receipt TEXT NOT NULL REFERENCES cases, version INTEGER NOT NULL,
 step INTEGER NOT NULL, kind TEXT NOT NULL CHECK(kind IN ('assigned','reminder')),
 recipient TEXT NOT NULL REFERENCES people, sent INTEGER, attempts INTEGER NOT NULL DEFAULT 0,
 retry_at INTEGER NOT NULL DEFAULT 0, UNIQUE(receipt,version,step,kind)
);
CREATE INDEX IF NOT EXISTS cases_owner ON cases(owner);
CREATE INDEX IF NOT EXISTS cases_waiting ON cases(state,waiting_since);
CREATE INDEX IF NOT EXISTS history_receipt ON history(receipt,id);
CREATE INDEX IF NOT EXISTS notices_pending ON notices(sent,retry_at);
CREATE TABLE IF NOT EXISTS intake_attempts (
 actor TEXT NOT NULL REFERENCES people, attempt TEXT NOT NULL, source_digest TEXT NOT NULL,
 receipt TEXT NOT NULL UNIQUE REFERENCES cases, PRIMARY KEY(actor,attempt)
);
CREATE TRIGGER IF NOT EXISTS history_no_update BEFORE UPDATE ON history
BEGIN SELECT RAISE(ABORT,'history is append-only'); END;
CREATE TRIGGER IF NOT EXISTS history_no_delete BEFORE DELETE ON history
BEGIN SELECT RAISE(ABORT,'history is append-only'); END;
