# CLAUDE.md

Context for Claude Code when working in this repository.

## Project

University lab project for **Programare Orientată pe Servicii** (TI, year IV, TUIAȘI, 2026–2027): a service-oriented platform that manages Linux computers (simulated with Docker containers), grouped into clusters, and runs scripts on them asynchronously over SSH.

- **Computer**: a Linux machine (Docker container) reachable over SSH.
- **Cluster**: a named group of computers that all have the same scripts installed.
- **Task**: one run of a script on a target, either a computer or a cluster.

Full design spec (Romanian): https://claude.ai/code/artifact/e4bd2136-b4f1-41cd-bffa-4e274957d2d4

The spec is the source of truth. This file describes the target design; see Progress for what exists.

## Roles (must be enforced on every endpoint)

| Action | Administrator | Maintainer |
| --- | --- | --- |
| Create / list / deactivate accounts | Yes | No |
| Manage computers, clusters and scripts | Yes | No |
| Assign maintainers | Yes | No |
| View computers and clusters | All | Only assigned |
| View scripts | Yes | Yes |
| Launch tasks | **No** (`403`) | Only on assigned targets |
| Task history and results | All | Only their own |
| Live notifications (WebSocket) | No | Yes |

## Architecture

```
React SPA ── gRPC-Web ─────────→ A&A Services   → PostgreSQL (accounts)
          ── REST ─────────────→ Job Management → MongoDB (writes)
          ── REST + WebSocket ─→ Job Status     → MongoDB (reads)

Job Management → Unix socket → SSH executor → SSH → Linux nodes (isolated network)
```

| Module | Folder | Port |
| --- | --- | --- |
| A&A Services | `services/auth` | 50051 (gRPC), 8081 (gRPC-Web) |
| Job Management, `/api/manager` | `services/manager` | 8000 |
| Job Status, `/api/status` | `services/status` (not created yet) | 8001 |
| React SPA | `frontend` | 5173 |

- The **SSH executor** and **Linux nodes** are provided by the course; don't write them. The executor runs inside the Job Management container.
- REST services validate every token by calling `ValidateToken` over gRPC, through the shared `auth_client` library. Only A&A knows `JWT_SECRET`.
- The Nginx gateway (`:8080`, only `/api/manager/`) is temporary, for development. The spec doesn't require it.

## A&A Services

- Contract: `libs/auth_client/protos/auth_client/auth.proto`. Methods: `Login`, `ListUsers`, `CreateUser`, `DeactivateUser`, `ActivateUser`, `ValidateToken`, `DestroyToken`.
- Token: JWS, HS256, valid one hour, claims `iss`, `sub`, `exp`, `jti`, `role`. No refresh tokens.
- Logout puts the token in an in-memory blacklist, which is emptied on restart. Invalid and expired tokens go there too.
- There is a single administrator, inserted manually with `scripts/add_first_admin.sh`.
- New accounts are maintainers, inactive and without a password, until the user calls `ActivateUser`.
- Deactivation is permanent. Accounts are never deleted.
- gRPC codes: bad token or credentials → `UNAUTHENTICATED`; wrong role, login on an inactive account or activation not allowed → `PERMISSION_DENIED`.

## Data model

**PostgreSQL** `auth_db`, table `users`: `uid` (UUIDv7), `username`, `password`, `role`, `is_active`.

**MongoDB** `cluster_db`, on replica set `rs0` (needed for transactions):

| Collection | Fields besides `_id` |
| --- | --- |
| `users` | `id_user_grpc` (unique), `username`, `id_comp_clust` [`{id, type}`] |
| `computers` | `ip` (unique), `hostname` (optional, unique when present), `id_script` [], `id_users` [] |
| `clusters` | `name` (unique), `id_comp` [], `id_users` [] |
| `scripts` | `name`, `store_path`, `store_comp`, `is_active` (missing = inactive) |
| `tasks` | `id_user`, `id_script`, `target` `{id, type}`, `date`, `state`, `status`, `results` [], `notification` |

- `type` is `computer` or `cluster`.
- `state` is `pending`, `active` or `finished` (missing = `pending`). `status` is `succeeded`, `failed` or `partial`, only once finished.
- Same identity everywhere: `uid` (SQL) = `sub` (token) = `id_user_grpc` (MongoDB). Other collections reference users by `users._id`.
- Leave `hostname` out of the document when it isn't set. Storing `null` breaks the sparse unique index.

### Cluster rules

- A computer belongs to at most one cluster.
- A computer can join only if its `id_script` matches the cluster's other computers, otherwise `409`.
- Scripts of a computer in a cluster change only at cluster level, on all its computers. Changing them on one computer returns `409`.
- An assignment is written on both sides (`id_users` and `id_comp_clust`) in one transaction. The `users` document is created at the first assignment.

### Tasks and notifications

- `POST /tasks` checks the assignment and that the script is installed on every target computer, creates the task (`pending`, `notification: false`), sends its id to the executor and returns `202` with a `Location` in Job Status.
- If `EXECUTOR_SOCKET` or `JOB_STATUS_URL` is missing, `POST /tasks` returns mock responses.
- The executor writes `state`, `status`, `date` and `results`, and resets `notification` to `false` on every state change.
- Job Status only reads `tasks`. Its one write is `notification: true`, after sending a state over WebSocket.

## Stack

- **Backend:** Python 3.12, FastAPI (REST services), grpcio + sonora + waitress (A&A), SQLAlchemy 2.0 + psycopg (A&A only), pymongo (REST services), pydantic-settings, PyJWT, bcrypt
- **Frontend:** React + TypeScript (Vite)
- **Infra:** Docker Compose, PostgreSQL 18, MongoDB 8, Nginx (temporary)

## Repository layout

```
├── docker-compose.yml
├── .env
├── postgres/                # auth_db and its schema, run on first start
├── gateway/nginx.conf       # temporary
├── libs/auth_client/        # auth.proto, generated gRPC code, AuthClient
├── clients/auth_console/    # console client for A&A
├── scripts/                 # helper shell scripts, not cluster scripts
├── services/
│   ├── auth/app/            # main, servicer, grpc_web, security, blacklist, models
│   └── manager/app/         # main, database, schemas, security, links, pagination, routers/
└── frontend/
```

## Conventions

### REST services
- Token in `Authorization: Bearer <token>`. Use the dependencies in `security.py` (`get_current_user`, `require_admin`, `require_maintainer`).
- Every representation has at least `self` and `parent` links. Build URLs in `links.py`.
- Lists are paginated with `?page=&items_per_page=`, using the helpers in `pagination.py`.
- `POST` returns `201` with `Location`. `PUT` creates or replaces (`replace_one` with `upsert`): `201` if created, `204` if replaced. `DELETE` returns `204`.
- Errors: `401` missing or invalid token, `403` role or assignment, `404` not found, `409` uniqueness or cluster rules, `415` content type, `422` invalid fields, `503` A&A unavailable.
- Error responses use FastAPI's default shape `{ "detail": "..." }` (raised via `HTTPException`).
- Each service exposes `GET /openapi.json`.
- Collection and field names are in snake_case.
- Settings come from environment variables via `config.py`, never hard-coded. Containers address each other by name, not IP.

### Auth contract
- After changing `auth.proto`, run `scripts/create_grpc_contracts.sh` and rebuild `auth` and `manager`. Never edit the `*_pb2*` files by hand.

### Frontend
- Calls A&A through gRPC-Web and the two REST services with the token in `Authorization`.
- Page routes must not start with `/api`.

## Commands

```bash
docker compose up --build            # start everything (rebuild after requirements or auth_client changes)
docker compose down -v               # reset, including the database volumes
docker compose logs -f manager       # follow one service's logs
bash scripts/add_first_admin.sh      # insert the administrator (first run only)
bash scripts/create_grpc_contracts.sh   # regenerate the gRPC code
docker compose exec postgres psql -U admin -d auth_db
docker compose exec mongo mongosh cluster_db
cd frontend && npm run dev           # frontend on http://localhost:5173
```

## Progress

- [x] A&A Services (left: remove `username` from the token and `TokenClaims`, make `AuthClient.destroy_token` return the message)
- [ ] Job Management: MongoDB connection, token validation and pagination ✔ → computers (in progress) → clusters (still old SQLAlchemy code, to rewrite) → scripts → assignments and users → tasks
- [ ] Job Status
- [ ] Docker: remove RabbitMQ (unused); add `status`, `frontend`, Linux nodes, isolated network, `scripts` volume, port 8000 for `manager`
- [ ] SSH executor integration
- [ ] Frontend (still the Vite template)

## How to work with me

- Stick strictly to what the lab requires. Don't add features beyond the spec.
- Work step by step and wait for my confirmation before moving to the next stage.
- When changing a file, give me the complete updated file, not partial snippets.
- Keep code clean and scalable. Prefer array-based patterns over `Object.entries()`.
- Keep explanations short.
