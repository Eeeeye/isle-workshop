CREATE TABLE IF NOT EXISTS equipment(
  id TEXT PRIMARY KEY, kind TEXT NOT NULL, revision INTEGER NOT NULL CHECK(revision>0), content TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS designs(
  id TEXT PRIMARY KEY, owner TEXT NOT NULL, created TEXT NOT NULL, kind TEXT NOT NULL,
  shop TEXT NOT NULL REFERENCES equipment(id), revision INTEGER NOT NULL, style TEXT NOT NULL,
  measures TEXT NOT NULL, report TEXT NOT NULL, status TEXT NOT NULL CHECK(status IN ('blocked','pending','approved','revise')),
  reviewed_at TEXT, reviewer TEXT, note TEXT NOT NULL DEFAULT '', source_asset TEXT
);
CREATE TABLE IF NOT EXISTS trail(
  seq INTEGER PRIMARY KEY AUTOINCREMENT, topic TEXT NOT NULL, event TEXT NOT NULL,
  actor TEXT NOT NULL, at TEXT NOT NULL, data TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS trail_topic ON trail(topic,seq);
CREATE INDEX IF NOT EXISTS designs_recent ON designs(created DESC);
