---
name: careerscore-data
description: Boundary guidelines for the future CareerScore Data layer (reference taxonomies, job market datasets, and analytics).
scope: apps/data/**, apps/api/references/**, src/data/**
---

# Data Layer Rules (Future `apps/data`)

## Scope

The Data layer owns structured domain datasets that evolve independently of HTTP views and UI components:
- Professional area taxonomy and synonyms (`areasProfissionais`)
- Reference technical & behavioral skills (`competenciasReferencia`, `competenciasReferenciaVagas`)
- Transferable skill mappings (`competenciasTransferiveis`)
- Recommended job platforms by area (`plataformasPorArea`)
- Free study resource catalog (`recursosEstudo`)
- Job compatibility dimension weights and bands (`pesosCompatibilidade`, `faixasCompatibilidade`)
- Future market-pattern ingestion pipelines and analytics storage

## Guidelines

1. **Data-driven catalogs:** Keep taxonomies and reference tables declarative (JSON/dict structures or DB fixtures) so adding a new area or skill never requires changing scoring code.
2. **Single source of truth:** Today, `apps/api/references/` mirrors `src/data/` so the Django API is self-contained. When `apps/data/` is extracted, both ingestion pipelines and `apps/api/references/` should read from shared versioned datasets or database seed tables.
3. **No PII in reference datasets:** Reference tables and market aggregates must never store personal candidate identifiers.
