# CareerScore API (`apps/api`)

Decoupled REST API layer for **CareerScore**, built with **Python + Django + Django REST Framework (DRF)**.
It mirrors all domain engines, workflows, and data flows of the existing browser-coupled application so the Front-End can migrate incrementally to consume it, while establishing clean boundaries for the future **Front-End** and **Data** layers.

---

## Architecture Overview

```text
apps/api/
├── config/          # Django project settings, root URL routing, WSGI/ASGI
├── core/            # Shared enums, normalization/date utils, uniform error handler, health check
├── references/      # Read-only reference catalogs (areas, skills, platforms, study resources, compatibility bands/weights)
├── candidates/      # CandidateProfile & draft persistence, form validation, seniority/education inference
├── integrations/    # Public GitHub profile analyzer & certificate skill detector
├── resumes/         # 10-category heuristic ATS analyzer, optimized ATS resume generator, comparator & validator
├── jobs/            # JSearch proxy, 24h DB cache (JobSearchCache), MockJobProvider fallback, 15-dim compatibility & market patterns
├── analyses/        # Full analysis orchestrator, Employability Score v2, benchmark, What-If simulator, career suggestions, action-plan progress & history
└── skills/          # Local API feature skills (e.g., vagas-jsearch.md)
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

Interactive OpenAPI 3 documentation:
- Schema JSON/YAML: `GET http://localhost:8000/api/schema/`
- Swagger UI: `GET http://localhost:8000/api/docs/`

Run tests:
```bash
python manage.py test
```

### Environment Variables (`apps/api/.env`)

| Variable | Required | Default | Description |
|---|---|---|---|
| `DJANGO_SECRET_KEY` | Prod | local dev key | Django signing secret |
| `DJANGO_DEBUG` | No | `true` | Enable Django debug mode |
| `DJANGO_ALLOWED_HOSTS` | No | `localhost,127.0.0.1` | Comma-separated allowed hosts |
| `DATABASE_URL` | No | local `db.sqlite3` | Optional `postgres://...` connection string |
| `CORS_ALLOWED_ORIGINS` | No | `http://localhost:5173,http://127.0.0.1:5173` | Allowed front-end origins |
| `JSEARCH_API_KEY` | For real jobs | empty (falls back to demo jobs) | OpenWeb Ninja JSearch key (`X-API-Key`, server-side only) |
| `GITHUB_API_TOKEN` | No | empty | Optional token to raise GitHub API rate limits |

---

## Conventions

- **Base URL:** `/api/v1/`
- **JSON Payload Naming:** Domain JSON keys keep the product's existing Portuguese `camelCase` names (`scoreEmpregabilidade`, `pontuacaoDetalhes`, `vagaRecomendada`, etc.) for direct Front-End compatibility.
- **Anonymous Client Scoping:** Send an optional `X-Client-Id` header (e.g. a browser-generated UUID) to isolate drafts, candidate profiles, analyses, and score history per client until formal auth is added.
- **Privacy Guarantee:** PDF/DOCX parsing remains in the browser. Pass extracted plain text via `textoCurriculo` / `textosCertificados`; no binary resume files are persisted.
- **Uniform Error Envelope:**
  ```json
  {
    "erro": "dados_invalidos",
    "mensagem": "Os dados enviados contêm erros de validação.",
    "detalhes": {}
  }
  ```

---

## API Contract (`/api/v1/`)

### 1. System & Reference Catalogs

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/health/` | Service health check (`status`, `version`, `jsearchConfigurado`) |
| `GET` | `/api/v1/referencias/areas/` | Full professional areas & subareas taxonomy |
| `GET` | `/api/v1/referencias/competencias/?area=&areaId=` | Reference skills per area and job-matching skills catalog |
| `GET` | `/api/v1/referencias/plataformas/?areaId=` | Recommended job platforms (area-specific + general) |
| `GET` | `/api/v1/referencias/recursos-estudo/?competencias=React,SQL` | Free study resources for missing skills |
| `GET` | `/api/v1/referencias/faixas-compatibilidade/` | Compatibility bands (`agora`, `tentar`, `entrada`, `preparo`) and 15 dimension weights |

---

### 2. Candidates & Form Drafts

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/candidatos/?draft=true` | List candidate profiles or drafts (scoped by `X-Client-Id` when sent) |
| `POST` | `/api/v1/candidatos/` | Create candidate profile or draft (`{ "isDraft": true, "candidato": { ... } }` or flat `Candidato`) |
| `GET` | `/api/v1/candidatos/{id}/` | Retrieve candidate profile |
| `PUT` / `PATCH` | `/api/v1/candidatos/{id}/` | Update candidate profile/draft |
| `DELETE` | `/api/v1/candidatos/{id}/` | Delete candidate profile/draft |
| `POST` | `/api/v1/candidatos/validar/` | Validate personal info, area, career objective, and links (`{ "valido": bool, "erros": {} }`) |

---

### 3. Career Analyses, Simulator, Benchmark, Suggestions & History

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/v1/analises/` | Run the full career analysis pipeline and persist report + history |
| `GET` | `/api/v1/analises/` | List recent analyses |
| `GET` | `/api/v1/analises/{id}/` | Retrieve complete stored report (`id` accepts UUID or `idAnalise` code) |
| `POST` | `/api/v1/analises/{id}/reanalisar/` | Re-run analysis (optionally pass `{ "sugestaoId": "tecnologia" }` to adopt a career exploration suggestion as defined objective) |
| `POST` | `/api/v1/analises/{id}/atualizar-vagas/` | Force-refresh jobs & market patterns for an existing analysis (bypasses 24h cache) |
| `PATCH` | `/api/v1/analises/{id}/plano-acao/{id_plano}/` | Persist action-plan task completion (`{ "concluida": true }`) |
| `GET` | `/api/v1/analises/{id}/benchmark/` | Compute heuristic area benchmark & percentile for an analysis |
| `POST` | `/api/v1/analises/benchmark/` | Stateless area benchmark (`{ "analise": {...}, "area": "Tecnologia e Dados" }`) |
| `POST` | `/api/v1/analises/simular/` | Stateless "What-If" score simulator (`scoreAtual`, `scoreSimulado`, `delta`, `pontuacaoDetalhes`) |
| `POST` | `/api/v1/analises/sugestoes-carreira/` | Generate cautious exploration career suggestions from declared profile evidence |
| `GET` | `/api/v1/historico/?candidatoId=` | Chronological score history (latest 12 analyses) |

#### Example: `POST /api/v1/analises/` Request

```json
{
  "candidato": {
    "nome": "Ana Souza",
    "email": "ana@example.com",
    "telefone": "(83) 99999-0000",
    "cidade": "João Pessoa",
    "estado": "PB",
    "areaInteresse": { "nome": "Tecnologia e Dados" },
    "objetivoProfissional": {
      "modo": "definido",
      "opcoes": [
        {
          "cargoOuArea": "Desenvolvedor Front-end",
          "nivelAlvo": "Estágio",
          "tiposContratoAceitos": ["Estágio"],
          "modalidadesAceitas": ["Remoto", "Híbrido"],
          "modalidadePreferida": "Remoto"
        }
      ],
      "preferenciasExploracao": { "interesses": [] }
    },
    "modalidadesPreferidas": ["Remoto", "Híbrido"],
    "escolaridades": [
      {
        "instituicao": "UFPB",
        "curso": "Ciência da Computação",
        "nivel": "Superior",
        "status": "Cursando",
        "dataInicio": "2024-02"
      }
    ],
    "experiencias": [],
    "competencias": [
      { "nome": "React", "tipo": "Técnica" },
      { "nome": "TypeScript", "tipo": "Técnica" },
      { "nome": "Comunicação", "tipo": "Comportamental" }
    ],
    "certificados": [],
    "idiomas": [{ "nome": "Inglês", "nivelProficiencia": "Intermediário" }],
    "links": [{ "tipo": "GitHub", "url": "https://github.com/anasouza" }]
  },
  "textoCurriculo": "Ana Souza\nana@example.com\nResumo: Estudante de Computação...",
  "textosCertificados": {},
  "consultarGithub": true
}
```

#### Example: `POST /api/v1/analises/` Response (`201 Created`)

Returns `id`, `idAnalise`, `candidato`, `analise` (Score v2 + 5 categories + `checklistPerfil` + `planoAcao`), `recomendacoes`, `padraoMercado`, `metaVagas`, `contextoExterno`, `atsAnalise`, `curriculoOtimizado`, `sugestoesCarreira`, and `tarefasConcluidas`.

---

### 4. ATS & Optimized Resume

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/analises/{id}/curriculo/` | Fetch active resume (edited or generated), `original`, `foiEditado`, and `validacao` |
| `PUT` | `/api/v1/analises/{id}/curriculo/` | Save manual resume edits and recalculate `atsOtimizado` + `validacao` |
| `DELETE` | `/api/v1/analises/{id}/curriculo/` | Discard manual edits and restore the system-generated ATS resume |
| `GET` | `/api/v1/analises/{id}/curriculo/comparacao/` | Section-by-section comparison (`Perfil cadastrado × Currículo ATS`) and ATS score delta |
| `POST` | `/api/v1/curriculo/ats/` | Stateless 10-category ATS compatibility analysis |
| `POST` | `/api/v1/curriculo/gerar/` | Stateless optimized ATS resume generation |
| `POST` | `/api/v1/curriculo/validar/` | Validate resume structure (name, duplicate/empty skills, URLs) |
| `POST` | `/api/v1/curriculo/comparar/` | Stateless profile vs optimized resume comparison + ATS delta |

---

### 5. Jobs Proxy, Recommendations & 15-Dimension Compatibility

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/v1/vagas/?termo=&area=&cargo=&cidade=&estado=&pais=Brasil&modalidade=&pagina=1` | Direct JSearch proxy (replaces Edge `api/vagas.ts`). Returns `vagas`, `pagina`, `fonte`, `diagnostico` with conditional `Cache-Control` (`s-maxage=86400` if non-empty, `no-store` if empty). Errors: `503 chave_ausente`, `429 cota_excedida`, `504 timeout`, `502 falha_conexao/erro_fonte_externa/resposta_invalida/falha_normalizacao`. |
| `POST` | `/api/v1/vagas/recomendacoes/` | Aggregate jobs (JSearch + 24h DB cache + Mock fallback), filter by audience/seniority/recency/impediments, score 15-dim compatibility, and compute market patterns |
| `POST` | `/api/v1/vagas/compatibilidade/` | Evaluate 15-dimension compatibility for `{ "candidato": {...}, "vaga": {...} }` or `{ "candidato": {...}, "vagas": [...] }` |

---

### 6. External Integrations

| Method | Endpoint | Description |
|---|---|---|
| `POST` | `/api/v1/integracoes/github/` | Analyze a public GitHub profile (`{ "url": "https://github.com/user" }`) |
| `POST` | `/api/v1/integracoes/certificados/competencias/` | Detect known competencies from extracted certificate text (`{ "texto": "..." }` or `{ "textosPorCertificado": { "cert-1": "..." } }`) |
