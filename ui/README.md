# Phonics Planet OS — Owner Dashboard UI (`ui/`)

Modular TypeScript + Tailwind + Vite refactor of the single-file `phonics_planet_os_agent_playbooks.html` prototype.

## Data Policy

- **Synthetic by default:** `src/data/fixtures.ts` contains placeholder demo data only (`meta.synthetic = true`). Per repository [`AGENTS.md`](../AGENTS.md) §2, real Etsy listing IDs, shop revenue, customer research, and decision records must **never** be committed to GitHub.
- **Load real data at runtime:** Click the **Import OS State JSON** icon in the sidebar (or the synthetic data banner) to load a local JSON export kept in Google Drive. Both v14 snapshots and legacy prototype v13 snapshots are accepted and validated before loading.
- **No live integrations:** Approvals, publish packs, and Drive sync buttons update local browser state (`localStorage`) only.

## Commands

```bash
cd ui
npm install
npm run dev         # local dev server
npm run typecheck   # strict tsc check
npm run lint        # eslint src
npm run test        # vitest unit + smoke tests
npm run build       # production bundle in ui/dist/
```

## Structure

```text
ui/src/
  styles/            # Design tokens & Tailwind @layer components
  types/domain.ts    # OsState (exportable) & UiState (ephemeral) interfaces
  data/fixtures.ts   # Strictly synthetic demo dataset
  state/             # Store, typed actions, localStorage v14 & JSON validator
  components/ui/     # XSS-safe html`...` helper, Pill, KpiTile, Tabs, Modal, Toast
  components/shell/  # Sidebar, MobileDrawer, synthetic banner
  screens/           # 9 screens (+ deep links #/loop, #/curriculum, #/listing)
  router.ts          # Hash router supporting agent/resp/SKU deep links
  main.ts            # Bootstrap + single delegated event dispatcher
```
