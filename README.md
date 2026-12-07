# Cluster Management Platform

Lab project for **Programare Orientată pe Servicii** (TI, year IV, TUIAȘI, 2026–2027).

The platform manages Linux computers (simulated with Docker containers), grouped into clusters, and runs scripts on them asynchronously over SSH.

## Architecture

```mermaid
flowchart TB
    SPA["ReactJS SPA"]

    AUTH["A&A Services<br/>gRPC + gRPC-Web"]
    PG[("PostgreSQL<br/>accounts")]
    STATUS["Job Status<br/>/api/status"]
    MONGO[("MongoDB<br/>task data")]

    subgraph MANAGER["Job Management · /api/manager"]
        ROUTES["/computers · /clusters<br/>/scripts · /users<br/>/tasks · assignments"]
        SSH["SSH executor"]
    end

    subgraph NET["Isolated network"]
        N1["Linux node 1"]
        N2["Linux node 2"]
        N3["Linux node 3"]
    end

    SPA -->|gRPC-Web| AUTH
    SPA -->|REST| MANAGER
    SPA -->|REST + WebSocket| STATUS
    MANAGER --> AUTH
    AUTH --> PG
    MANAGER -->|writes| MONGO
    STATUS -->|reads| MONGO
    SSH -->|SSH| NET

    classDef provided stroke-dasharray: 5 5
    class SSH,N1,N2,N3 provided
```

Dashed = provided by the course.

| Module | Responsibility | Port |
| --- | --- | --- |
| A&A Services | Accounts, login, tokens | 50051 (gRPC), 8081 (gRPC-Web) |
| Job Management | Computers, clusters, scripts, assignments, launching tasks | 8000 |
| Job Status | Task history, results, live notifications | 8001 |
| ReactJS SPA | User interface | 5173 |

During development, Job Management is reached through a temporary Nginx gateway on port 8080.

**Stack:** Python 3.12, FastAPI, gRPC, PostgreSQL 18, MongoDB 8, React + TypeScript, Docker Compose.

## Roles

| Role | Can do |
| --- | --- |
| Administrator | Manage accounts, computers, clusters and scripts; assign maintainers. Cannot launch tasks. |
| Maintainer | Launch tasks on assigned computers and clusters, see their own history, receive notifications. |

## Run

1. Create `.env` in the project root:

   ```env
   POSTGRES_USER=admin
   POSTGRES_PASSWORD=admin
   JWT_SECRET=change-me-to-a-long-random-string
   ```

2. Start the backend:

   ```bash
   docker compose up --build -d
   ```

3. Add the administrator (first run only; `admin` / `Admin123!`):

   ```bash
   bash scripts/add_first_admin.sh
   ```

4. Start the frontend:

   ```bash
   cd frontend
   npm install
   npm run dev
   ```

Job Management API docs: http://localhost:8080/api/manager/docs

## Status

- [x] A&A Services
- [ ] Job Management (moving to MongoDB)
- [ ] Job Status
- [ ] SSH executor and Linux nodes
- [ ] Frontend
