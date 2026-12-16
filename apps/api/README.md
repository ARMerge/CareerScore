# CareerScore API (`apps/api`)

REST API layer for **CareerScore**, built with **Python + Django + Django REST Framework (DRF)** per [ADR 0011](../../docs/adr/0011-django-drf-backend.md).

---

## Architecture & Layering

```text
views.py (thin HTTP)  ─┐
                       ├─► use_cases.py / services/ (framework-free domain logic) ─► repositories.py (Django ORM) ─► DB
serializers.py (schema)┘
```

```text
apps/api/
├── config/          # Django settings, root URL routing, WSGI/ASGI
├── core/            # External JWT auth (ADR 0004), rate throttling (ADR 0005), uniform errors, enums, utils, pgvector migration (ADR 0008), health check
├── references/      # Read-only reference catalogs (areas, skills, platforms, study resources, compatibility bands/weights)
├── candidates/      # CandidateProfile model, repository, use cases, form validation, seniority/education inference
├── integrations/    # Public GitHub profile analyzer & certificate skill detector
├── resumes/         # 10-category heuristic ATS analyzer, optimized ATS résumé generator, comparator & validator
├── jobs/            # JSearch proxy, 24h DB cache repository, MockJobProvider fallback, 15-dim compatibility & market patterns
├── analyses/        # Career analysis pipeline, repository, Employability Score v2, benchmark, What-If simulator, career suggestions, action-plan progress & history
└── skills/          # Local API feature skills (README.md, vagas-jsearch.md)
```

---

## Quick Start (Local Development)

```bash
cd apps/api
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env
python manage.py migrate
python manage.py runserver 8000
```

Interactive OpenAPI 3 documentation & contract export (ADR 0011):
- Schema JSON/YAML: `GET http://localhost:8000/api/schema/`
- Swagger UI: `GET http://localhost:8000/api/docs/`
- Export to `packages/contracts`:
  ```bash
  python manage.py spectacular --format openapi-json --file ../../packages/contracts/openapi.json
  ```

Run verification checks & tests:
```bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test
```

### Environment Variables (`apps/api/.env`)

| Variable | Required | Default | Description |
|---|---|---|---|
| `DJANGO_SECRET_KEY` | Prod | local dev key | Django signing secret |
| `DJANGO_DEBUG` | No | `true` | Enable Django debug mode |
| `DJANGO_ALLOWED_HOSTS` | No | `localhost,127.0.0.1` | Comma-separated allowed hosts |
| `DATABASE_URL` | No | local `db.sqlite3` | Optional `postgres://...` URL (pgvector extension auto-enabled in migration) |
| `CORS_ALLOWED_ORIGINS` | No | `http://localhost:5173,http://127.0.0.1:5173` | Allowed front-end origins |
| `JWT_SECRET` / `JWT_JWKS_URL` / `JWT_PUBLIC_KEY` | Auth | empty | External identity provider JWT verification keys (ADR 0004) |
| `JWT_ISSUER` / `JWT_AUDIENCE` | Auth | empty | Expected JWT `iss` and `aud` claims |
| `API_THROTTLE_ANON` / `API_THROTTLE_USER` / `API_THROTTLE_JSEARCH` | No | `60/minute`, `120/minute`, `20/minute` | Rate limits per IP (anon) and per user (auth) |
| `JSEARCH_API_KEY` | For real jobs | empty (falls back to demo jobs) | OpenWeb Ninja JSearch key (`X-API-Key`, server-side only) |
| `GITHUB_API_TOKEN` | No | empty | Optional token to raise GitHub API rate limits |

---

## Security, Auth & Conventions

- **Base URL:** `/api/v1/`
- **JSON Payload Naming:** Portuguese `camelCase` domain names (`scoreEmpregabilidade`, `pontuacaoDetalhes`, `vagaRecomendada`), English `snake_case` infrastructure code (ADR 0009).
- **External JWT Authentication (ADR 0004):** Persistent endpoints require `Authorization: Bearer <jwt>` verified for signature, expiry, issuer, audience, and `sub`. User IDs are never accepted from request bodies, query params, or unverified headers.
- **Per-User Isolation:** Every repository method on user-owned data requires `owner_id`. Accessing another user's resource returns **404** (never 403).
- **Anonymous Mode (ADR 0005):** Stateless endpoints — including `POST /api/v1/analises/` — remain publicly usable without an account. Anonymous analyses return `200 OK` with `"persistido": false` and write **nothing** to the server database.
- **Privacy Guarantee (ADR 0006):** PDF/DOCX parsing remains in the browser. Only extracted plain text is sent via `textoCurriculo` / `textosCertificados`.
- **Uniform Error Envelope:**
  ```json
  {
    "erro": "nao_encontrado",
    "mensagem": "Recurso não encontrado."
  }
  ```

---

## API Contract (`/api/v1/`)

### 1. System & Reference Catalogs (Public)

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/health/` | Service health check (`status`, `version`, `jsearchConfigurado`) |
| `GET` | `/api/v1/referencias/areas/` | Full professional areas & subareas taxonomy |
| `GET` | `/api/v1/referencias/competencias/?area=&areaId=` | Reference skills per area and job-matching skills catalog |
| `GET` | `/api/v1/referencias/plataformas/?areaId=` | Recommended job platforms (area-specific + general) |
| `GET` | `/api/v1/referencias/recursos-estudo/?competencias=React,SQL` | Free study resources for missing skills |
| `GET` | `/api/v1/referencias/faixas-compatibilidade/` | Compatibility bands (`agora`, `tentar`, `entrada`, `preparo`) and 15 dimension weights |

### 2. Candidates & Form Drafts

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/v1/candidatos/?draft=true` | Bearer JWT | List authenticated user's candidate profiles or drafts |
| `POST` | `/api/v1/candidatos/` | Bearer JWT | Create candidate profile or draft |
| `GET` | `/api/v1/candidatos/{id}/` | Bearer JWT | Retrieve own candidate profile (`404` for other users) |
| `PUT` / `PATCH` | `/api/v1/candidatos/{id}/` | Bearer JWT | Update own candidate profile/draft (`404` for other users) |
| `DELETE` | `/api/v1/candidatos/{id}/` | Bearer JWT | Delete own candidate profile/draft (`404` for other users) |
| `POST` | `/api/v1/candidatos/validar/` | Public | Stateless candidate form validation (`{ "valido": bool, "erros": {} }`) |

### 3. Career Analyses, Simulator, Benchmark, Suggestions & History

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `POST` | `/api/v1/analises/` | Optional | Authenticated: runs & persists (`201`, `persistido: true`). Anonymous: runs statelessly without DB storage (`200`, `persistido: false`) |
| `GET` | `/api/v1/analises/` | Bearer JWT | List authenticated user's recent analyses |
| `GET` | `/api/v1/analises/{id}/` | Bearer JWT | Retrieve own stored report (`id` accepts UUID or `idAnalise`; `404` for other users) |
| `POST` | `/api/v1/analises/{id}/reanalisar/` | Bearer JWT | Re-run own analysis (optionally adopting `sugestaoId`) |
| `POST` | `/api/v1/analises/{id}/atualizar-vagas/` | Bearer JWT | Force-refresh jobs & market patterns for own analysis |
| `PATCH` | `/api/v1/analises/{id}/plano-acao/{id_plano}/` | Bearer JWT | Persist action-plan task completion (`{ "concluida": true }`) |
| `GET` | `/api/v1/analises/{id}/benchmark/` | Bearer JWT | Heuristic area benchmark & percentile for own analysis |
| `POST` | `/api/v1/analises/benchmark/` | Public | Stateless area benchmark |
| `POST` | `/api/v1/analises/simular/` | Public | Stateless "What-If" score simulator |
| `POST` | `/api/v1/analises/sugestoes-carreira/` | Public | Stateless cautious exploration career suggestions |
| `GET` | `/api/v1/historico/?candidatoId=` | Bearer JWT | Authenticated user's chronological score history (latest 12) |

### 4. ATS & Optimized Résumé

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/v1/analises/{id}/curriculo/` | Bearer JWT | Fetch active résumé (edited or generated), `original`, `foiEditado`, and `validacao` |
| `PUT` | `/api/v1/analises/{id}/curriculo/` | Bearer JWT | Save manual résumé edits and recalculate `atsOtimizado` + `validacao` |
| `DELETE` | `/api/v1/analises/{id}/curriculo/` | Bearer JWT | Discard manual edits and restore generated ATS résumé |
| `GET` | `/api/v1/analises/{id}/curriculo/comparacao/` | Bearer JWT | Section-by-section comparison and ATS score delta |
| `POST` | `/api/v1/curriculo/ats/` | Public | Stateless 10-category ATS compatibility analysis |
| `POST` | `/api/v1/curriculo/gerar/` | Public | Stateless optimized ATS résumé generation |
| `POST` | `/api/v1/curriculo/validar/` | Public | Validate résumé structure |
| `POST` | `/api/v1/curriculo/comparar/` | Public | Stateless profile vs optimized résumé comparison + ATS delta |

### 5. Jobs Proxy, Recommendations & 15-Dimension Compatibility (Public, Quota-Protected)

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/vagas/?termo=&area=&cargo=&cidade=&estado=&pais=Brasil&modalidade=&pagina=1` | Direct JSearch proxy with conditional `Cache-Control` and stricter throttle |
| `POST` | `/api/v1/vagas/recomendacoes/` | Aggregate jobs (JSearch + 24h DB cache + Mock fallback), 15-dim compatibility, and market patterns |
| `POST` | `/api/v1/vagas/compatibilidade/` | Evaluate 15-dimension compatibility for `{ "candidato": {...}, "vaga": {...} }` or `{ "candidato": {...}, "vagas": [...] }` |

### 6. External Integrations (Public, Stateless)

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/v1/integracoes/github/` | Analyze a public GitHub profile (`{ "url": "https://github.com/user" }`) |
| `POST` | `/api/v1/integracoes/certificados/competencias/` | Detect known competencies from extracted certificate text |
