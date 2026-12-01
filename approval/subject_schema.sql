CREATE TABLE approval_lines (
    id INTEGER PRIMARY KEY, doc INTEGER NOT NULL REFERENCES docs,
    subject TEXT NOT NULL, page INTEGER NOT NULL,
    x0 REAL NOT NULL, y0 REAL NOT NULL, x1 REAL NOT NULL, y1 REAL NOT NULL,
    ink TEXT NOT NULL,
    CHECK (page >= 0 AND x0 >= 0 AND x0 < x1 AND x1 <= 1
           AND y0 >= 0 AND y0 < y1 AND y1 <= 1)
);
CREATE INDEX approval_lines_scope ON approval_lines(doc,subject);

CREATE TABLE approval_tasks (
    id INTEGER PRIMARY KEY, doc INTEGER NOT NULL REFERENCES docs,
    kind TEXT NOT NULL CHECK (kind IN ('subject','manager','principal')),
    subject TEXT NOT NULL, uid INTEGER NOT NULL REFERENCES users,
    state TEXT NOT NULL CHECK (state IN ('blocked','pending','approved','rejected')),
    version INTEGER NOT NULL DEFAULT 1, marks TEXT NOT NULL DEFAULT '[]',
    reason TEXT NOT NULL DEFAULT '', started INTEGER, finished INTEGER,
    event_id INTEGER UNIQUE REFERENCES events,
    UNIQUE(doc,kind,subject),
    CHECK ((kind='subject') = (subject<>''))
);
CREATE INDEX approval_tasks_inbox ON approval_tasks(uid,state,doc);
