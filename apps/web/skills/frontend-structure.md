---
name: frontend-structure
description: How to structure and extend apps/web (folders, layers, SOLID applied to React). Read before adding a screen, form section, navigation item, storage backend or any new folder.
scope: apps/web/src/**
---

# Front-end Structure and Extension

General rules live in `skills/web/SKILL.md` and win on any conflict. This file only says where things go and how to add to them without rewriting what exists.

## Layers and import direction

```
pages  →  components  →  components/ui
  ↓           ↓
hooks  →  services  →  types, data, config, utils
```

- A layer imports only from the layers to its right or below it. Never the reverse.
- `services/` never imports React, `components/` or `hooks/`. This is what lets the Python port reuse the rules.
- `components/ui/` imports nothing from `form/`, `report/` or `layout/`.
- Components never call `localStorage`, `fetch` or a service that decides business rules directly. They receive data and callbacks through props or hooks.

Check: `grep -rn "from '../components" src/services` and the same for `react` in `src/services` must return nothing.

## SOLID, as concrete rules

| Principle | Rule in this codebase |
| --- | --- |
| Single responsibility | A page composes; a component renders; a hook holds UI state; a service decides. A file that does two of these is split by responsibility, not by line count. |
| Open/closed | Lists that grow are data, not `if` chains: navigation items, form sections, report screens and tabs are arrays of entries. Adding one means adding an entry and a file, not editing the shell. |
| Liskov | Components with the same role share one props contract. Every form section takes `{ candidato, onChange, erros }`; every report screen takes `{ resultado }`. Any of them can be swapped in the registry without special cases. |
| Interface segregation | Leaf components receive only what they use (`Pick<Candidato, 'nome' \| 'email'>`), not the whole `Candidato` or `ResultadoProcessamento`. |
| Dependency inversion | Where a backend will replace something, the UI depends on a small interface, not on the implementation. Today: `PerfilStorage` (implemented over `localStorage`). When the API arrives, only the adapter changes. |

Do not add an interface or abstraction before a second implementation is plausible. Storage is the exception because the API is already planned.

## Folders

Keep the current layout. Create a folder only when it will hold **three or more files that change for the same reason**. Otherwise add a file to the nearest existing folder.

```
src/
  pages/          one file per screen; a folder only for a family of 3+ (pages/relatorio/)
  components/
    ui/           design-system pieces (Button, Card, Badge, Input, ...)
    form/         form sections, one per file, plus secoes.ts (the registry)
    report/       report building blocks
    layout/       AppShell, Sidebar, Topbar (create when the shell is built)
  hooks/          useCandidatoForm, usePerfil, useAnalise, useContagem
  services/       pure business logic (unchanged by UI work)
  config/         navegacao.ts, pesosCompatibilidade.ts
  types/ data/ utils/ test/
  routes.tsx      the route table, one file
```

Not allowed without a written reason in the PR: `features/`, `context/`, `store/`, `helpers/`, `common/`, barrel `index.ts` files, one folder per component.

- A context provider lives in `hooks/` next to the hook that reads it. A `context/` folder needs three providers first.
- Animation is CSS in `index.css` plus small hooks (`useContagem`). No animation library.
- Colors, fonts, radii and motion come from the `@theme` tokens in `index.css`. Components never contain hex values.

## Naming

- Components `PascalCase.tsx`, hooks `useX.ts`, services `xService.ts`, tests `X.test.ts(x)` beside the file.
- Domain names in Portuguese, infrastructure names in English (ADR 0009): `PlanoAcaoList`, `AppShell`.
- User-facing text in pt-BR.

## How to add things

**A report screen** (for example "Mercado"): create `pages/relatorio/Mercado.tsx` taking `{ resultado }`; add one entry to the screen list in `config/navegacao.ts` with `id`, `rotulo`, `icone`, `componente` and an optional `bloqueadoAte`. Nothing else changes.

**A form section:** create the component with the shared props contract; add it to `components/form/secoes.ts` with its label and a `completa(candidato)` check. The tabs, the progress marks and the "Analisar" gate read from that list.

**A navigation item:** one entry in `config/navegacao.ts`. The sidebar and the mobile drawer render from it.

**A storage backend** (API instead of the browser): implement `PerfilStorage` and swap it where `usePerfil` is created. Screens and components do not change.

**A design token:** add it to `@theme`, then use the variable. Never copy the value into a component.

## Before merging a structural change

1. Does any new folder hold three or more files with the same reason to change? If not, remove it.
2. Does any file import against the layer direction above?
3. Does adding the next screen, section or item require editing existing components? If yes, make it a registry entry.
4. Are tests colocated, and do `pnpm test`, `typecheck`, `lint` and `build` pass?
