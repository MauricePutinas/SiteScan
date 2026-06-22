# SiteScan – Funktionsliste & Verifikation

Stand: v1.0 · Backend **25/25 pytest grün** · **3/3 Playwright-E2E grün** · Frontend-Build grün ·
Live gegen echte Domains geprüft (example.com, www.python.org).

Legende: ✅ implementiert **und** verifiziert · 🧪 = Test/Beleg.

## 1. Audit-Pipeline
| Funktion | Status | Beleg |
|---|---|---|
| Domain-Eingabe + Normalisierung (Schema/www ergänzen) | ✅ | 🧪 `test_normalizer::test_adds_scheme_and_path_for_public_ip` |
| Asynchroner Audit-Job (queued→crawling→measuring→scoring→done) | ✅ | 🧪 `test_api::test_full_audit_flow`, E2E |
| Live-Fortschritt via SSE **+ Polling-Fallback** | ✅ | E2E (Scan→Report-Navigation), `ScanProgressView` |
| Mobil-Screenshot (Playwright, 375×812) | ✅ | 🧪 Live: `screenshot_url` gesetzt, echte PNG 375×812 |
| Heuristik-DOM-Analyse in einem Pass | ✅ | 🧪 `browser.py` `_PROBE_JS` |
| PageSpeed Insights (mobile) mit Key | ✅ | 🧪 Live python.org: `psi_available: True` |

## 2. Sicherheit & Missbrauchsschutz
| Funktion | Status | Beleg |
|---|---|---|
| SSRF-Schutz: DNS-Auflösung + IP-Blocklist (privat/loopback/link-local/Metadata) | ✅ | 🧪 `test_normalizer` (4 Fälle) |
| Nur http/https, lokale Namen gesperrt | ✅ | 🧪 `test_normalizer::test_rejects_non_http_scheme`, `_localhost_name` |
| Rate-Limiting pro IP + globaler Tages-Cap | ✅ | `ratelimiter.py`, 🧪 indirekt in E2E |
| 24-h-Domain-Cache (Kostenschutz) | ✅ | 🧪 `test_api::test_cache_returns_same_slug` |
| Idempotenz: kein Doppel-Job pro Domain | ✅ | `routes.py` create_audit |

## 3. Scoring (deterministisch, versioniert v1.0.0)
| Funktion | Status | Beleg |
|---|---|---|
| 0–100 Gesamtscore + 4 Subscores (Performance/Mobil/Conversion/Vertrauen) | ✅ | 🧪 `test_scoring` (5 Tests) |
| Note A–F | ✅ | 🧪 `test_scoring::test_perfect_site_scores_high` |
| Graceful Degradation bei PSI-Ausfall | ✅ | 🧪 `test_scoring::test_psi_unavailable_still_scores` + Live example.com |
| Determinismus | ✅ | 🧪 `test_scoring::test_deterministic` |

## 4. Euro-Verlust-Rechner (Benchmark 2026.06)
| Funktion | Status | Beleg |
|---|---|---|
| Formel Besucher × rückgewinnbare Conversion × Auftragswert | ✅ | 🧪 `test_loss` (6 Tests) |
| Spanne (low/mid/high), gedeckelter Uplift | ✅ | 🧪 `test_loss::test_band_ordering`, `_uplift_capped` |
| Live-Neuberechnung im UI (Besucher/Auftragswert-Slider) | ✅ | `AssumptionsBox`, `lib/loss.ts` |
| Versionierte, quellenbelegte Annahmen + `/methodik`-Seite | ✅ | 🧪 `test_api::test_methodik_has_sources`, E2E Methodik |

## 5. Heuristik-Checks (12 „Conversion-Killer")
SSL · Mobil-Viewport · klickbare Telefonnummer · Kontaktweg · Online-Terminbuchung ·
Impressum/Datenschutz · H1 · Favicon · Seitentitel · Bild-Alt-Texte · Social-Media · Standort/Karte
→ ✅ alle aktiv · 🧪 `test_api` prüft `{social, maps, title, image_alt} ⊆ checks` und `len(checks) ≥ 12`.

## 6. Report-UI (Dark-Glow-Glass)
| Funktion | Status | Beleg |
|---|---|---|
| Score-Ring (animiert, farbcodiert grün→rot) | ✅ | E2E „von 100" sichtbar |
| Euro-Counter (Tick, Spanne, Jahreswert) | ✅ | E2E „Geschätzter Umsatzverlust / Monat" |
| Screenshot mit roten Killer-Overlays | ✅ | `ScreenshotOverlay`, Live-Report |
| Killer-Liste (Severity-Badges, Evidence, Fix) | ✅ | E2E „Conversion-Killer" Heading |
| Subscore-Balken | ✅ | Live-Report-Snapshot |
| Teilen (Link kopieren) + 404-Seite + Favicon | ✅ | E2E 404-Test |

## 7. Lead & Funnel
| Funktion | Status | Beleg |
|---|---|---|
| Lead-Erfassung mit DSGVO-Consent | ✅ | 🧪 `test_api` Lead 201 |
| Funnel-CTA (MeisterSeiten) + ROI-Satz | ✅ | `LeadCTA` |
| PDF-Download nach E-Mail-Eintrag (Gate) | ✅ | `LeadCTA` reveal |

## 8. Export & Sharing
| Funktion | Status | Beleg |
|---|---|---|
| Branded PDF-Report (ReportLab) | ✅ | 🧪 `test_assets::test_pdf_is_valid_pdf` + Live 58 KB %PDF |
| Share-Card PNG 1200×630 (Pillow, Dark-Glow) | ✅ | 🧪 `test_assets::test_share_card_is_png` + Live 66 KB PNG |
| OG-Share-Seite (Rich-Link-Preview) | ✅ | 🧪 `test_api` `/share` enthält og:image + Live 200 |

## 9. Wettbewerbsvergleich
| Funktion | Status | Beleg |
|---|---|---|
| Konkurrenz-Domain live scannen + Score/€ nebeneinander | ✅ | `CompetitorCompare`, E2E „Wettbewerber vergleichen" sichtbar |

## 10. Betrieb & Robustheit
| Funktion | Status | Beleg |
|---|---|---|
| Mock-Modus (offline, ohne Key/Chromium) | ✅ | 🧪 gesamte Test-Suite läuft im Mock |
| HTTP-Fallback ohne Chromium | ✅ | `browser.probe_via_http` |
| Harte Timeouts → „Befund statt Hänger" | ✅ | `orchestrator` `_fail`, `ScanProgressView` Fehlerpfad |
| `/healthz` Statusendpunkt | ✅ | 🧪 `test_api::test_healthz` |

## 11. Tests & CI
| Funktion | Status | Beleg |
|---|---|---|
| 25 Backend-Tests (pytest) | ✅ | `25 passed` |
| 3 E2E-Tests (Playwright, echter Browser) | ✅ | `3 passed` |
| GitHub-Actions CI (backend + frontend + e2e) | ✅ | `docs/github-actions-ci.yml` (nach `.github/workflows/` kopieren zum Aktivieren) |

## 12. Deployment
| Funktion | Status | Beleg |
|---|---|---|
| Backend-Dockerfile (Playwright-Image) | ✅ | `backend/Dockerfile` |
| Frontend-Dockerfile (Build → nginx + Proxy/SSE) | ✅ | `frontend/Dockerfile`, `nginx.conf` |
| docker-compose (Full-Stack, Volume, ein Befehl) | ✅ | `docker-compose.yml` |
| Windows One-Click `run-dev.bat` | ✅ | startet beide Server |
