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

CREATE TABLE IF NOT EXISTS motif_licenses(
  id TEXT PRIMARY KEY,
  title TEXT NOT NULL, summary TEXT NOT NULL, style TEXT NOT NULL,
  design TEXT UNIQUE REFERENCES designs(id),
  permit TEXT NOT NULL, certificate TEXT NOT NULL UNIQUE,
  state TEXT NOT NULL CHECK(state IN ('pending','valid','rejected','revoked')),
  editor TEXT NOT NULL, created TEXT NOT NULL,
  checked_by TEXT, decided_at TEXT, note TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS rights_by_state ON motif_licenses(state,id);

CREATE TABLE IF NOT EXISTS editions (
  id TEXT PRIMARY KEY,
  design TEXT NOT NULL REFERENCES designs(id),
  mode TEXT NOT NULL CHECK(mode IN ('custom','presale','limited')),
  title TEXT NOT NULL, creator TEXT NOT NULL,
  market TEXT NOT NULL CHECK(market IN ('local','overseas')),
  unit_price INTEGER NOT NULL CHECK(unit_price>0),
  goal INTEGER NOT NULL CHECK(goal>=1),
  capacity INTEGER NOT NULL CHECK(capacity>=goal),
  allocated INTEGER NOT NULL DEFAULT 0 CHECK(allocated>=0 AND allocated<=capacity),
  lead INTEGER NOT NULL CHECK(lead>0),
  close_date TEXT,
  stage TEXT NOT NULL CHECK(stage IN ('awaiting','live','expired','stopped')),
  opened TEXT NOT NULL, released TEXT, factory_note TEXT,
  license TEXT NOT NULL, agreed TEXT NOT NULL, ver TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS orders (
  id TEXT PRIMARY KEY,
  edition TEXT NOT NULL REFERENCES editions(id),
  placed TEXT NOT NULL,
  quantity INTEGER NOT NULL CHECK(quantity>0),
  total INTEGER NOT NULL CHECK(total>0),
  due TEXT NOT NULL,
  buyer TEXT NOT NULL,
  status TEXT NOT NULL, prior TEXT,
  rev INTEGER NOT NULL DEFAULT 1 CHECK(rev>=1),
  frozen TEXT NOT NULL, problem TEXT,
  ticket TEXT, assigned_to TEXT, checks TEXT NOT NULL DEFAULT '[]',
  tracking TEXT, finalized TEXT
);
CREATE INDEX IF NOT EXISTS orders_by_edition ON orders(edition,status);
CREATE TABLE IF NOT EXISTS serials (
  edition TEXT NOT NULL REFERENCES editions(id),
  serial INTEGER NOT NULL,
  order_id TEXT NOT NULL REFERENCES orders(id),
  voided INTEGER NOT NULL DEFAULT 0 CHECK(voided IN (0,1)),
  PRIMARY KEY(edition,serial)
);
CREATE TABLE IF NOT EXISTS entries (
  seq INTEGER PRIMARY KEY AUTOINCREMENT,
  order_id TEXT NOT NULL REFERENCES orders(id),
  kind TEXT NOT NULL CHECK(kind IN ('collect','refund','share')),
  source TEXT NOT NULL, target TEXT NOT NULL, cents INTEGER NOT NULL CHECK(cents>0),
  recorded TEXT NOT NULL,
  CHECK(source<>target),
  UNIQUE(order_id,kind,target)
);
CREATE TRIGGER IF NOT EXISTS no_change_entries BEFORE UPDATE ON entries
BEGIN SELECT RAISE(ABORT,'read-only posting'); END;
CREATE TRIGGER IF NOT EXISTS no_delete_entries BEFORE DELETE ON entries
BEGIN SELECT RAISE(ABORT,'read-only posting'); END;
CREATE TABLE IF NOT EXISTS receipts (
  actor TEXT NOT NULL, token TEXT NOT NULL, content_hash TEXT NOT NULL, record_id TEXT NOT NULL,
  PRIMARY KEY(actor,token)
);

CREATE TABLE IF NOT EXISTS inquiries(
  id TEXT PRIMARY KEY,
  industry TEXT NOT NULL, sku TEXT NOT NULL, edition TEXT NOT NULL, lang TEXT NOT NULL,
  service TEXT NOT NULL, channel TEXT NOT NULL, market TEXT NOT NULL,
  quantity INTEGER NOT NULL CHECK(quantity>0),
  prompt TEXT NOT NULL, advice TEXT NOT NULL, reply TEXT NOT NULL DEFAULT '',
  consent INTEGER NOT NULL CHECK(consent IN (0,1)),
  team TEXT NOT NULL, priority TEXT NOT NULL, opened TEXT NOT NULL, due TEXT,
  first_reply TEXT, updated TEXT NOT NULL,
  rev INTEGER NOT NULL DEFAULT 1 CHECK(rev>=1),
  stage TEXT NOT NULL CHECK(stage IN ('inbox','ready','followed','sample','won','lost','erased')),
  CHECK ((stage='erased')=(consent=0))
);
CREATE INDEX IF NOT EXISTS inquiry_inbox ON inquiries(industry,stage,due);
CREATE TABLE IF NOT EXISTS interactions(
  seq INTEGER PRIMARY KEY AUTOINCREMENT, lead TEXT NOT NULL REFERENCES inquiries(id),
  note TEXT NOT NULL, changed_at TEXT NOT NULL, step TEXT NOT NULL, revision INTEGER NOT NULL,
  UNIQUE(lead,revision)
);

CREATE TABLE IF NOT EXISTS screenings (
  id TEXT PRIMARY KEY, work TEXT NOT NULL, stamp TEXT NOT NULL,
  state TEXT NOT NULL CHECK (state IN ('submitted','approved','revise','withdrawn')),
  submitted TEXT NOT NULL, decided TEXT, declaration TEXT NOT NULL,
  response TEXT NOT NULL DEFAULT '', criteria TEXT NOT NULL DEFAULT '[]'
);
CREATE INDEX IF NOT EXISTS screenings_work ON screenings(work, stamp, submitted);
CREATE UNIQUE INDEX IF NOT EXISTS current_screening ON screenings(work, stamp)
  WHERE state IN ('submitted','approved');
CREATE TABLE IF NOT EXISTS mockups (
  id TEXT PRIMARY KEY, screening TEXT NOT NULL REFERENCES screenings(id),
  kind TEXT NOT NULL, batch TEXT NOT NULL, opinion TEXT NOT NULL,
  criteria TEXT NOT NULL, checked_at TEXT NOT NULL,
  passed INTEGER NOT NULL CHECK (passed IN (0,1)),
  UNIQUE (screening,kind,batch)
);

CREATE TABLE IF NOT EXISTS festival_trials (
  id TEXT PRIMARY KEY,
  season TEXT NOT NULL,
  entry TEXT NOT NULL,
  stamp TEXT NOT NULL,
  design TEXT UNIQUE NOT NULL REFERENCES designs(id),
  cap INTEGER NOT NULL CHECK(cap>0),
  scores TEXT NOT NULL,
  created TEXT NOT NULL,
  revision INTEGER NOT NULL DEFAULT 1 CHECK(revision>0),
  state TEXT NOT NULL CHECK (state IN ('testing','rework','passed','winner','closed')),
  UNIQUE(season,entry)
);
CREATE TABLE IF NOT EXISTS festival_samples (
  id TEXT PRIMARY KEY,
  trial TEXT NOT NULL REFERENCES festival_trials(id),
  batch TEXT NOT NULL,
  checked_at TEXT NOT NULL,
  criteria TEXT NOT NULL,
  passed INTEGER NOT NULL CHECK(passed IN (0,1)),
  note TEXT NOT NULL,
  UNIQUE(trial,batch)
);
