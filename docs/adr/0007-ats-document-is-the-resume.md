# 0007. "ATS certificate" means the optimized résumé

- Status: Accepted
- Date: 2026-12-07

## Context
The restructuring summary mentions "ATS-friendly certificate generation" and an MCP tool `gerar_certificado_ats`. In the existing product, certificates are files users upload; what the app generates is an **ATS-optimized résumé** (`curriculoGenerator.ts`, exported via `window.print()`).

## Decision
- "ATS certificate" refers to the optimized résumé. Server-side PDF generation (WeasyPrint or ReportLab) will produce that résumé.
- The MCP tool keeps the name `gerar_certificado_ats` as specified, documented as generating the ATS-optimized résumé.
- The rule that the résumé is built only from data the candidate provided (nothing invented) is preserved.

## Consequences
- If a separate certificate feature is wanted later, it needs its own ADR and a distinct tool name.
