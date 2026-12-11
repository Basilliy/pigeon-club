-- Moments are bigint microseconds since 1970-01-01T00:00:00Z (plan R-3). `received_at` is the time
-- of the server, for diagnostics only. Rows are only added, never changed or deleted.
-- Every statement is CREATE ... IF NOT EXISTS, so a restart on a ready database changes nothing.
CREATE TABLE IF NOT EXISTS races (
  race_id     text PRIMARY KEY,
  release_at  bigint NOT NULL,              -- microseconds since the epoch (R-3)
  raw         text NOT NULL,
  received_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE IF NOT EXISTS race_entries (
  race_id  text NOT NULL REFERENCES races (race_id),
  position integer NOT NULL CHECK (position >= 0),
  ring     text NOT NULL,
  loft_id  text NOT NULL,
  PRIMARY KEY (race_id, position)
);
CREATE TABLE IF NOT EXISTS race_distances (
  race_id text NOT NULL REFERENCES races (race_id),
  loft_id text NOT NULL,
  meters  text NOT NULL                      -- the JSON number of the event, character by character (R-8)
          CHECK (meters ~ '^-?(0|[1-9][0-9]*)(\.[0-9]+)?([eE][+-]?[0-9]+)?$'),
  PRIMARY KEY (race_id, loft_id)
);
CREATE TABLE IF NOT EXISTS timer_events (
  timer_id    text NOT NULL,
  seq         bigint NOT NULL,
  type        text NOT NULL CHECK (type IN ('arrival', 'power_on', 'clock_check')),
  clock       bigint,
  true_time   bigint,
  race_id     text,
  ring        text,
  raw         text NOT NULL,
  received_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (timer_id, seq),
  CHECK (type = 'power_on' OR clock IS NOT NULL),
  CHECK ((type = 'clock_check') = (true_time IS NOT NULL)),
  CHECK (type = 'arrival' OR (race_id IS NULL AND ring IS NULL))
);
CREATE INDEX IF NOT EXISTS timer_events_race_id ON timer_events (race_id) WHERE type = 'arrival';
CREATE TABLE IF NOT EXISTS ring_replacements (
  old_ring    text NOT NULL,
  new_ring    text NOT NULL,
  raw         text NOT NULL,
  received_at timestamptz NOT NULL DEFAULT now(),
  PRIMARY KEY (old_ring, new_ring)
);
CREATE TABLE IF NOT EXISTS event_conflicts (
  id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  kind        text NOT NULL CHECK (kind IN ('race', 'timer_event')),
  key_text    text NOT NULL,
  raw         text NOT NULL,
  raw_sha256  text NOT NULL CHECK (raw_sha256 ~ '^[0-9a-f]{64}$'),
  received_at timestamptz NOT NULL DEFAULT now(),
  UNIQUE (kind, key_text, raw_sha256)
);
