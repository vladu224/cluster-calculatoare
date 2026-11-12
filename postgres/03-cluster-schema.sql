\connect cluster_db

CREATE TYPE station_status AS ENUM ('ONLINE', 'OFFLINE', 'BUSY', 'UNKNOWN');

CREATE TABLE stations (
    id            UUID           PRIMARY KEY,
    name          VARCHAR(100)   NOT NULL UNIQUE,
    hostname      VARCHAR(255)   NOT NULL,
    ssh_port      INT            NOT NULL DEFAULT 22,
    ssh_user      VARCHAR(50)    NOT NULL DEFAULT 'maint',
    status        station_status NOT NULL DEFAULT 'UNKNOWN',
    failed_checks INT            NOT NULL DEFAULT 0,
    last_seen_at  TIMESTAMPTZ,
    created_at    TIMESTAMPTZ    NOT NULL DEFAULT now()
);

CREATE TABLE groups (
    id          UUID         PRIMARY KEY,
    name        VARCHAR(100) NOT NULL UNIQUE,
    description TEXT,
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE TABLE group_stations (
    group_id   UUID NOT NULL REFERENCES groups(id) ON DELETE CASCADE,
    station_id UUID NOT NULL REFERENCES stations(id) ON DELETE CASCADE,
    PRIMARY KEY (group_id, station_id)
);

CREATE TABLE group_assignments (
    group_id      UUID        NOT NULL REFERENCES groups(id) ON DELETE CASCADE,
    maintainer_id UUID        NOT NULL,
    assigned_by   UUID        NOT NULL,
    assigned_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (group_id, maintainer_id)
);

CREATE TABLE health_checks (
    id         BIGSERIAL   PRIMARY KEY,
    station_id UUID        NOT NULL REFERENCES stations(id) ON DELETE CASCADE,
    checked_at TIMESTAMPTZ NOT NULL DEFAULT now(),
    reachable  BOOLEAN     NOT NULL,
    latency_ms INT
);

CREATE INDEX health_checks_station_time ON health_checks (station_id, checked_at DESC);