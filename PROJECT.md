# Platformă de gestiune a clusterelor

Proiect de laborator pentru **Programare Orientată pe Servicii** (TI, anul IV, TUIAȘI, 2026–2027).

Platforma gestionează calculatoare Linux (simulate cu containere Docker), grupate în clustere, și rulează scripturi pe ele, asincron, prin SSH.

## Arhitectură

Diagrama arată designul complet. Vezi [Stadiu](#stadiu) pentru ce este implementat până acum.

```mermaid
flowchart TB
    SPA["ReactJS SPA"]

    AUTH["A&A Services<br/>gRPC + gRPC-Web"]
    PG[("PostgreSQL<br/>conturi")]
    STATUS["Job Status<br/>/api/status"]
    MONGO[("MongoDB<br/>date despre task-uri")]

    subgraph MANAGER["Job Management · /api/manager"]
        ROUTES["/computers · /clusters<br/>/scripts · /users<br/>/tasks · asignări"]
        SSH["SSH executor"]
    end

    subgraph NET["Rețea izolată"]
        N1["Nod Linux 1"]
        N2["Nod Linux 2"]
        N3["Nod Linux 3"]
    end

    SPA -->|gRPC-Web| AUTH
    SPA -->|REST| MANAGER
    SPA -->|REST + WebSocket| STATUS
    MANAGER --> AUTH
    AUTH --> PG
    MANAGER -->|scrie| MONGO
    STATUS -->|citește| MONGO
    SSH -->|SSH| NET

    classDef provided stroke-dasharray: 5 5
    class SSH,N1,N2,N3 provided
```

Componentele cu linie punctată sunt furnizate de curs.

| Modul | Responsabilitate | Port |
| --- | --- | --- |
| A&A Services | Conturi, autentificare, token-uri | 50051 (gRPC), 8081 (gRPC-Web) |
| Job Management | Calculatoare, clustere, scripturi, asignări, lansarea task-urilor | 8000 (nginx) |
| Job Status | Istoricul task-urilor, rezultate, notificări live | 8000 (nginx) |
| ReactJS SPA | Interfața cu utilizatorul | 5173 |

În dezvoltare, ambele servicii REST sunt accesate printr-un gateway Nginx temporar, pe portul 8080:

- Job Management: http://localhost:8080/api/manager/
- Job Status: http://localhost:8080/api/status/

SSH executor rulează în containerul Job Management. Cele trei noduri Linux (`10.89.0.11`–`13`) se află în rețeaua izolată `lab-net`, accesibilă doar din Job Management.

**Tehnologii:** Python 3.12, FastAPI, gRPC, PostgreSQL 18, MongoDB 8, React + TypeScript, Docker Compose.

## Roluri

| Rol | Ce poate face |
| --- | --- |
| Administrator | Gestionează conturile, calculatoarele, clusterele și scripturile; asignează maintaineri. Nu poate lansa task-uri. |
| Maintainer | Lansează task-uri pe calculatoarele și clusterele asignate, își vede propriul istoric, primește notificări. |

## API Job Management

Toate rutele sunt sub `/api/manager` și necesită `Authorization: Bearer <token>`.

| Resursă | Rute | Acces |
| --- | --- | --- |
| Calculatoare | `/computers`, `/computers/{id}`, `/computers/{id}/scripts` | Administratorul gestionează; maintainerul le vede pe cele asignate |
| Clustere | `/clusters`, `/clusters/{id}`, `/clusters/{id}/computers/{computer_id}`, `/clusters/{id}/scripts/{script_id}` | Administratorul gestionează; maintainerul le vede pe cele asignate |
| Scripturi | `/scripts`, `/scripts/{id}` (încărcare de fișier, salvat în volumul `scripts`) | Administratorul gestionează; ambele roluri le pot vedea |
| Asignări | `/computers/{id}/users/{uid}`, `/clusters/{id}/users/{uid}` | Administrator |
| Utilizatori | `/users`, `/users/{id}` | Administrator |
| Task-uri | `POST /tasks` (răspunde cu `202` și un `Location` în Job Status) | Maintainer, pe țintele asignate |

Documentația completă: http://localhost:8080/api/manager/docs (contractul OpenAPI exportat: `openapi.json`)

## API Job Status

Toate rutele sunt sub `/api/status` și necesită `Authorization: Bearer <token>`.

| Resursă | Rute | Acces |
| --- | --- | --- |
| Task-uri | `/tasks` (paginat cu `?page=&items_per_page=`), `/tasks/{id}` (stare, status și rezultate pe fiecare calculator) | Administratorul le vede pe toate; maintainerul doar pe ale lui |
| Notificări | `POST /notifications/session`, `/notifications/ws?session_token=` (WebSocket) | Maintainer |

Notificările live funcționează în doi pași:

1. Maintainerul cere o sesiune cu `POST /notifications/session` (cu token-ul în `Authorization`) și primește un `session_token` de unică folosință, împreună cu link-ul WebSocket.
2. Se conectează la `ws://localhost:8080/api/status/notifications/ws?session_token=...`. Serviciul trimite câte un mesaj la fiecare schimbare de stare a task-urilor lui (`pending`, `active`, `finished`, cu `status` la final) și le marchează cu `notification: true`.

Documentația completă: http://localhost:8080/api/status/docs (contractul OpenAPI exportat: `openapi-status.json`)

## Rulare

1. Creează `.env` în rădăcina proiectului:

   ```env
   POSTGRES_USER=admin
   POSTGRES_PASSWORD=admin
   JWT_SECRET=change-me-to-a-long-random-string
   ```

2. Pornește backend-ul (bazele de date, A&A, cele două servicii REST, gateway-ul, executorul și nodurile Linux):

   ```bash
   docker compose up --build -d
   ```

3. Adaugă administratorul (doar la prima rulare; `admin` / `Admin123!`):

   ```bash
   bash scripts/add_first_admin.sh
   ```

4. Pornește frontend-ul (încă este șablonul Vite):

   ```bash
   cd frontend
   npm install
   npm run dev
   ```

Pentru autentificare și gestiunea conturilor din terminal, folosește clientul de consolă:

```bash
pip install ./libs/auth_client
python clients/auth_console/main.py
```

## Stadiu

- [x] A&A Services
- [x] Job Management: calculatoare, clustere, scripturi, asignări, utilizatori, acces pentru maintaineri, lansarea task-urilor
- [x] SSH executor și noduri Linux
- [x] Job Status: lista paginată a task-urilor, detaliile unui task, notificări prin WebSocket
- [ ] Frontend
