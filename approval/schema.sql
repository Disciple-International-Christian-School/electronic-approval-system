CREATE TABLE users (
 id INTEGER PRIMARY KEY, role TEXT NOT NULL CHECK(role IN ('student','staff','admin')),
 login TEXT NOT NULL, label TEXT NOT NULL, password TEXT, email TEXT NOT NULL DEFAULT '',
 core_student_id TEXT UNIQUE, auth_subject TEXT, CHECK(role<>'student' OR core_student_id IS NOT NULL)
);
CREATE UNIQUE INDEX staff_login ON users(role,login) WHERE role<>'student';
CREATE TABLE sessions (token TEXT PRIMARY KEY, uid INTEGER NOT NULL REFERENCES users, touched INTEGER NOT NULL, expires INTEGER NOT NULL);
CREATE TABLE attempts (key TEXT PRIMARY KEY, hits INTEGER NOT NULL, since INTEGER NOT NULL);
CREATE TABLE routes (id INTEGER PRIMARY KEY, name TEXT UNIQUE NOT NULL, keywords TEXT NOT NULL, active INTEGER NOT NULL DEFAULT 1);
CREATE TABLE route_steps (route INTEGER NOT NULL REFERENCES routes, seq INTEGER NOT NULL, uid INTEGER NOT NULL REFERENCES users, PRIMARY KEY(route,seq));
CREATE TABLE docs (
 id INTEGER PRIMARY KEY, code TEXT UNIQUE NOT NULL, owner INTEGER REFERENCES users, core_student_id TEXT REFERENCES users(core_student_id),
 title TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('submitted','pending','revision','approved','rejected')),
 rev INTEGER NOT NULL DEFAULT 1, stamp INTEGER NOT NULL DEFAULT 1, step INTEGER NOT NULL DEFAULT 0,
 since INTEGER NOT NULL, created INTEGER NOT NULL, updated INTEGER NOT NULL, route_name TEXT, review TEXT NOT NULL DEFAULT '',
 hinted_login TEXT NOT NULL DEFAULT '', file BLOB NOT NULL,
 submitter INTEGER NOT NULL REFERENCES users, nonce TEXT NOT NULL, UNIQUE(submitter,nonce)
);
CREATE INDEX board ON docs(updated DESC);
CREATE INDEX owner_docs ON docs(owner);
CREATE TABLE steps (doc INTEGER NOT NULL REFERENCES docs, seq INTEGER NOT NULL, uid INTEGER NOT NULL REFERENCES users, PRIMARY KEY(doc,seq));
CREATE TABLE versions (doc INTEGER NOT NULL REFERENCES docs, rev INTEGER NOT NULL, sha256 TEXT NOT NULL, author INTEGER NOT NULL REFERENCES users, at INTEGER NOT NULL, method TEXT NOT NULL, PRIMARY KEY(doc,rev));
CREATE TABLE delegates (id INTEGER PRIMARY KEY, principal INTEGER NOT NULL REFERENCES users, deputy INTEGER NOT NULL REFERENCES users, starts INTEGER NOT NULL, ends INTEGER NOT NULL, reason TEXT NOT NULL, authority TEXT NOT NULL, creator INTEGER NOT NULL REFERENCES users, revoked INTEGER, CHECK(principal<>deputy AND starts<ends));
CREATE TABLE events (id INTEGER PRIMARY KEY, doc INTEGER NOT NULL REFERENCES docs, rev INTEGER NOT NULL, step INTEGER NOT NULL, action TEXT NOT NULL, actor INTEGER NOT NULL REFERENCES users, principal INTEGER REFERENCES users, delegation INTEGER REFERENCES delegates, reason TEXT NOT NULL DEFAULT '', at INTEGER NOT NULL);
CREATE INDEX document_events ON events(doc,id);
CREATE TABLE outbox (
 id INTEGER PRIMARY KEY, doc INTEGER NOT NULL REFERENCES docs, rev INTEGER NOT NULL,
 step INTEGER NOT NULL, uid INTEGER NOT NULL REFERENCES users, kind TEXT NOT NULL,
 state TEXT NOT NULL DEFAULT 'queued', attempts INTEGER NOT NULL DEFAULT 0, due INTEGER NOT NULL, lease TEXT, error TEXT NOT NULL DEFAULT '',
 UNIQUE(doc,rev,step,uid,kind)
);
CREATE INDEX delivery_due ON outbox(state,due);
CREATE TABLE admin_log (id INTEGER PRIMARY KEY, actor INTEGER NOT NULL REFERENCES users, action TEXT NOT NULL, detail TEXT NOT NULL, at INTEGER NOT NULL);
