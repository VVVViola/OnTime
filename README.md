# OnTime | Delivery assistant

OnTime predicts total delivery duration after rider assignment and answers GrabFood Malaysia questions.
The agent selects prediction, support or both and saves the result to MongoDB.

## Quick start from Docker Hub

Install Docker Desktop with Linux containers and Docker Compose v2. Run from the repository root.
Create a private configuration file once. In PowerShell run the following commands.

```powershell
if (!(Test-Path backend/.env)) { Copy-Item backend/.env.example backend/.env }
notepad backend/.env
```

Set GEMINI_API_KEY to your own Google AI Studio key and save. Never commit this file.
Internet access and Gemini quota are required for live questions.

```powershell
docker compose --env-file backend/.env -f hub-deploy/compose.yaml up -d --pull always
```

Open [OnTime](http://127.0.0.1:25173/) or [API docs](http://127.0.0.1:28000/docs).
Click Load example and Ask assistant. Verify the estimate, support citations and saved record ID.
Stop the stack with `docker compose --env-file backend/.env -f hub-deploy/compose.yaml down`.
The named database volume is retained.

Images on Docker Hub are [frontend](https://hub.docker.com/r/violameeeee/ontime-frontend)
and [backend](https://hub.docker.com/r/violameeeee/ontime-backend), both tagged v1.0.0.
For a local build using the included Dockerfiles run `docker compose up -d --build`
after creating backend/.env. The local build uses ports 5173 and 8000.

## Windows
In the prepared project double-click start.cmd in the root. Keep its console open.
The browser opens http://127.0.0.1:5173/ with a clearly marked example from a prior test.
Click Ask assistant for a new request. API documentation is at http://127.0.0.1:8010/docs.

On a fresh system install Python 3.13, Node.js 24 and MongoDB 8 (mongod on PATH).
Start in the project root. Create backend/.env from backend/.env.example only if
it does not yet exist, then set GEMINI_API_KEY privately. Do not put keys in frontend files.

```powershell
py -3.13 -m venv .venv-rag
.\.venv-rag\Scripts\python.exe -m pip install -r backend/requirements.txt
.\.venv-rag\Scripts\python.exe backend/rag/retrieval.py --build
.\start.cmd
```

The launcher installs frontend dependencies if missing, builds the site and starts
local services if needed. Stop via Ctrl+C. Restart already running servers after code changes.
For development, run backend/start-agent.cmd and npm run dev from frontend in separate consoles.

## Use and verify
Expand More order details for seven additional inputs. Choose Quick questions for timing,
support, or both. The browser sends POST /api/agent through a same-origin proxy.
Review sources and expand Agent workflow to inspect the tool names and database ID.
The header checks API health only. MongoDB saves successful requests. History retains
20 successful submissions in browser local storage. Use synthetic data. Clearing browser
history does not erase MongoDB records. Avoid shared devices for private queries.

From frontend, run node smoke.mjs with Chrome installed and the site running.
Add --live for a real combined request, storage and history checks. This consumes Gemini quota.
See backend/README.md for prediction, retrieval, and agent evaluations.

## Containers
Stop local servers using ports 5173 and 8000 before running docker compose up --build
from the root. Open http://127.0.0.1:5173/. Nginx forwards /api/ to backend:8000.
MongoDB uses a private Compose network and named volume. The compose file builds
local images. Publishing and configuring Docker Hub image tags is a separate step.
Never distribute .env, .local-mongo, virtual environments, node_modules or caches.

## Side-by-side Docker verification on Windows
Start Docker Desktop and wait for its engine to be ready. Double-click start-docker.cmd
from the project root. It calls verify-docker.ps1, builds the ontimecheck stack,
then makes a live Gemini request and checks the saved record in the container database.
Web http://127.0.0.1:15173/ and docs http://127.0.0.1:18000/docs.
Use stop-docker.cmd to stop these containers and keep their data.
Use docker compose -p ontimecheck start to resume existing containers without rebuilding.
The native stack uses separate storage and ports 5173 and 8010.

## Publish to Docker Hub
Create public ontime-frontend and ontime-backend repositories in your Docker ID.
Run docker login in your own PowerShell. From the project root run:

```powershell
$id = Read-Host "Docker ID"
.\publish-hub.ps1 -DockerId $id
.\publish-hub.ps1 -DockerId $id -Publish
docker compose --env-file backend/.env -f hub-deploy/compose.yaml up -d --pull always
```

The script regenerates hub-deploy/compose.yaml for the supplied account and tag.
Default tag is v1.0.0. Choose a new -Tag for subsequent releases.
Test http://127.0.0.1:25173/ and http://127.0.0.1:28000/docs.
Confirm both tag pages are visible when signed out.
For standalone use, share hub-deploy/compose.yaml and .env.example after publication.
Recipients supply their own GEMINI_API_KEY in a private .env beside compose.yaml,
then run docker compose up -d --pull always from that directory. Never share .env.
