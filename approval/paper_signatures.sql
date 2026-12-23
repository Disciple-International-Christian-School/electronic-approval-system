CREATE TABLE teacher_signatures (
    uid INTEGER PRIMARY KEY REFERENCES users, ink BLOB NOT NULL, updated INTEGER NOT NULL
);
CREATE TABLE subject_signatures (
    event_id INTEGER PRIMARY KEY REFERENCES events, signer TEXT NOT NULL, ink BLOB
);
CREATE TABLE paper_blocks (
    doc INTEGER NOT NULL REFERENCES docs, page INTEGER NOT NULL, slot INTEGER NOT NULL,
    slots INTEGER NOT NULL CHECK(slots IN (3,4)), subject TEXT NOT NULL,
    PRIMARY KEY(doc,page,slot), CHECK(slot>=0 AND slot<slots)
);
