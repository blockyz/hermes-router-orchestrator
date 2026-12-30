# آجر پازلی — محمدپویا عیوضخانی

Windows PowerShell, Node 22 and pnpm 10. From this directory:

```powershell
pnpm.cmd install --ignore-scripts
pnpm.cmd dev
```

Open http://localhost:3000. To check a production build, stop dev and run:

```powershell
pnpm.cmd build
pnpm.cmd start -H 127.0.0.1 -p 3174
```

In another PowerShell in this directory, run `pnpm.cmd test` (requires installed Chrome). Set `SHOTS` to an existing directory for full-page captures. Tests cover Persian SSR content, layout, navigation, structured data, the schematic and questions.

**Publishing:** Before building, set `SITE_URL` to the real public HTTPS origin (no path) in the build environment. Without it the preview is intentionally noindex and omits the canonical. Use the same variable for the canonical test. Serve the landing at `/`, redirect alternate hosts to that origin and verify indexing in Search Console. Ranking is not guaranteed. The schematic is conceptual, not a technical specification.
