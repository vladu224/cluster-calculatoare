\connect manager_db

CREATE TYPE computer_status AS ENUM ('ONLINE', 'OFFLINE', 'UNKNOWN');

CREATE TABLE computers (
    id            UUID            PRIMARY KEY,
    name          VARCHAR(100)    NOT NULL UNIQUE,
    hostname      VARCHAR(255)    NOT NULL,
    ssh_port      INT             NOT NULL DEFAULT 22,
    ssh_user      VARCHAR(50)     NOT NULL DEFAULT 'maint',
    status        computer_status NOT NULL DEFAULT 'UNKNOWN',
    failed_checks INT             NOT NULL DEFAULT 0,
    last_seen_at  TIMESTAMPTZ,
    created_at    TIMESTAMPTZ     NOT NULL DEFAULT now()
);

CREATE TABLE clusters (
    id          UUID         PRIMARY KEY,
    name        VARCHAR(100) NOT NULL UNIQUE,
    description TEXT,
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE TABLE cluster_computers (
    cluster_id  UUID NOT NULL REFERENCES clusters(id) ON DELETE CASCADE,
    computer_id UUID NOT NULL REFERENCES computers(id) ON DELETE CASCADE,
    PRIMARY KEY (cluster_id, computer_id)
);

CREATE TABLE cluster_assignments (
    cluster_id    UUID        NOT NULL REFERENCES clusters(id) ON DELETE CASCADE,
    maintainer_id UUID        NOT NULL,
    assigned_by   UUID        NOT NULL,
    assigned_at   TIMESTAMPTZ NOT NULL DEFAULT now(),
    PRIMARY KEY (cluster_id, maintainer_id)
);