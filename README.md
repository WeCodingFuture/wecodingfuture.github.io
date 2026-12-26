# site/ — wecodefuture.net (GitHub Pages)

Studio home page (`index.html`: intro + apps/games list). Each product lives in its own folder (`/<app-id>/` with
`index.html`, `privacy/`, `support/`). Operator: Cumhur Çetinkaya, individual developer (şahıs) trading as We Code Future.
When changing `style.css`, bump the `?v=` query in every page.

- Turkish home is `/`, English home is `/en/`. Design: "Gece Stüdyosu" (`docs/site-tasarim/yon2-gece-studyosu.html` in the studio repo).
- Products on both home pages: edit `tools/products.json`, then run `python3 tools/build.py` (rewrites the hero and the block between
  `<!-- products:start -->` / `<!-- products:end -->`). Colour classes: `t-kira`, `t-elektrik`, `t-klinik`, `t-medya`. Screens: `assets/img/*.webp`.
- Elektrik Limiti guides: `python3 tools/elektrik.py`. App Store links carry `pt=129851323&ct=<page>&mt=8` so App Analytics can count them.
- Fonts (Sora, Inter, JetBrains Mono) are self-hosted in `assets/fonts/` (fontsource 5.3.0, SIL OFL 1.1). Never link Google Fonts:
  the privacy policies say only the hosting provider sees visitors' IPs.
- Share images (1200×630) are rendered from `tools/og.html?v=tr|en|kiradefteri` into `assets/img/og*.png`.

Published to the GitHub repo `wecodingfuture/wecodingfuture.github.io` (branch `main`, root).
- `kiradefteri/privacy/` → AppConfig.privacyURL and App Store Connect "Privacy Policy URL"
- `kiradefteri/support/` → App Store Connect "Support URL"
- `data/rent-rules-tr.json` → AppConfig.remoteRulesURL. Monthly TÜFE update: edit, validate with the app's RuleSet tests, push.
  Must stay identical in schema to `apps/rent-increase-tracker/Resources/rent-rules-tr.json`; bump `updatedAt`.
- Custom domain `wecodefuture.net` is live (CNAME file, HTTPS enforced, domain verified on the account) since 2026-11-23.
  Email stays on the DirectAdmin host (`mail.wecodefuture.net`); never change MX / mail / SPF when editing web records.
- Clinical Hours Log guides, calculator, template, `sitemap.xml`, `robots.txt`: `python3 tools/guides.py`. Numbers come from the app's preset
  files. Run it after presets change, after adding any page (sitemap) and on launch day (it switches to App Store buttons when
  `tools/products.json` says live with App ID 6842353155).
