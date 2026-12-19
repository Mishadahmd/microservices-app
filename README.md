# Daymark • personal daily planner

Create a goal, choose 1–30 calendar days (inclusive) and add multiple tasks to each date. The default is today plus 29 days. Start date changes reset the end date. Select any day to enter its tasks, edit a title, check it off or reopen it. The percentage measures completed tasks across the goal. Days planned counts dates with at least one task. Deleting a goal permanently deletes its tasks. Dates use the browser's local calendar. Reload after midnight.

## Start on Windows

Use Docker Desktop with Linux containers. Open PowerShell in the extracted folder containing compose.yaml. The following generates a local credential once. Keep .env private and retain it while using the volume.

~~~powershell
if (!(Test-Path .env)) {
    "DB_PASSWORD=$([guid]::NewGuid().ToString('N'))" | Set-Content -Encoding ascii .env
}
docker compose up -d --build
docker compose ps
Start-Process http://127.0.0.1:8090
~~~

The API creates tables on first startup. Wait for healthy database and API services. Run ./smoke-test.ps1 from PowerShell to create and remove a temporary goal via the UI proxy. If the port is occupied, edit the host port in compose.yaml and pass -BaseUrl with the new address. Use docker compose logs --tail 100 or docker compose logs -f planner-api to investigate failures. If recreating the API alone changes its container IP, run docker compose restart frontend to refresh NGINX DNS.

Stop with docker compose down. Your records stay in the named volume. Do not add -v unless you intend to erase the database. Run docker compose up -d to return. For a persistence check, create a goal, mark a task done, restart the stack and reload.

## Architecture

Browser → loopback 8090 → NGINX frontend (8080) → planner-api (8000) → PostgreSQL 17 (5432). Only the frontend is published. NGINX proxies /api/ to planner-api. The API owns both goals and tasks so date constraints, updates and cascading deletes stay in the same database. It reads PGHOST, PGDATABASE, PGUSER and PGPASSWORD. Future Helm Services should keep the DNS name planner-api and service port 8000. Use /health for both liveness probes and /ready for the API's database readiness. Use /health for frontend readiness. No scheduler is required to plan dates.

The app is a single shared workspace without accounts, access controls, reminders or backups. Keep it on localhost and use sample data when testing. For a hosted version add authentication and user-level authorization, migration tooling, backups and secret management. Never deploy the CI test credentials.

## Independent GitHub Actions

Use a fresh application repo or an isolated branch of microservices-app. Replace the previous shop workflows and shop services when migrating. Keep existing .git history and check git status before committing. Do not combine the old shop CI or Kustomize promotion with these files. The original lab archive is unchanged.

1. Create Docker Hub repositories daymark-frontend and daymark-planner-api. Choose public visibility only for demo images you intend to share.
2. In the source repository configure Settings → Environments → registry. Allow main only. Set DOCKERHUB_USERNAME as an environment variable and DOCKERHUB_TOKEN as an environment secret with push access. No GitOps credential is needed for this checkpoint.
3. For an empty remote, run the following after replacing the URL. Verify .env is ignored before committing.

~~~powershell
git init -b main
git check-ignore .env
git add .
git status --short
git commit -m "Start Daymark planner with independent service CI"
git remote add origin https://github.com/YOUR_ACCOUNT/YOUR_REPO.git
git push -u origin main
~~~

Each service has a complete workflow. A PR targeting main verifies changes. A main push or manual dispatch on main also publishes the exact tested image. Changes under frontend/ or planner-api/ trigger their respective workflows, as do edits to each workflow file. Root-only Compose changes do not publish images. No shared CI workflow or change detection script is required.

Frontend checks JavaScript syntax, NGINX configuration and HTTP responses. The planner API runs tests using an ephemeral PostgreSQL instance. Trivy rejects fixable HIGH and CRITICAL findings. Review failures before changing dependencies. The registry job records the digest as an image-ref artifact for future Helm values. External actions and base images use version tags in this starter. Pin and review them before a production rollout.

This checkpoint contains local infrastructure and CI. Helm, GitOps promotion and Argo CD bootstrap are separate work. No existing cluster needs to be changed.
