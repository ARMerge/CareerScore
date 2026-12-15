# 0009. Portuguese domain names, English infrastructure

- Status: Accepted
- Date: 2026-12-07

## Context
The existing code names domain concepts in Portuguese (`Candidato`, `VagaNormalizada`, `compatibilidade`, `escolaridade`). The MCP tool names in the restructuring summary are also Portuguese.

## Decision
- Domain concepts, fields, services and MCP tools use **Portuguese** (`avaliar_perfil_candidato`, `buscar_vagas_compativeis`, `recomendar_atividades`, `gerar_certificado_ats`).
- Infrastructure and framework code (config, auth, middleware, database plumbing, CI) uses **English**.
- Python follows `snake_case`; TypeScript keeps `camelCase`; generated contracts preserve field names exactly as defined in Pydantic (configure aliases rather than renaming).
- User-facing text is Brazilian Portuguese.

## Consequences
- Porting a TS service to Python keeps the same concept names, which makes parity review easier.
