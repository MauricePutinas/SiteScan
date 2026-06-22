# Euro-Verlust-Rechner – Methodik & Quellen

Dieses Dokument legt offen, wie SiteScan den geschätzten monatlichen Umsatzverlust berechnet.
Ziel: Die Zahl hält jeder kritischen GF-Nachfrage stand – **lieber 2.840 € sauber hergeleitet als
12.000 € geraten.**

> ⚠️ **Vor dem öffentlichen Launch:** Die unten verlinkten Studienzahlen an den Primärquellen
> verifizieren und das `retrieved`-Datum im aktiven `BenchmarkProfile`
> (`backend/app/services/benchmark.py`) aktualisieren. Die Werte sind bewusst konservativ gewählt.

## Die Formel

```
Monatlicher Verlust = Besucher/Monat
                    × rückgewinnbare Conversion
                    × durchschnittlicher Auftrags-/Lead-Wert
```

- **Besucher/Monat** – eine *Annahme* mit Default (1.000), im Report frei editierbar. Kein
  behaupteter Fakt: Der GF setzt seine echte Zahl ein, der Betrag rechnet live nach.
- **Rückgewinnbare Conversion** – die Differenz zwischen der aus dem Score abgeleiteten heutigen
  Conversion und dem Branchen-Median, **hart gedeckelt** (max. 3× der Ist-Conversion).
- **Auftrags-/Lead-Wert** – konservative Annahme (Default 350 €), im Report editierbar.

## Ableitung der Conversion

| Größe | Wert | Herleitung |
| --- | --- | --- |
| Baseline-Conversion (Median KMU) | 2,0 % | konservativ am unteren Rand der 1–3-%-Spanne |
| Heutige Conversion | `2,0 % × (0,40 + 0,60 × Score/100)` | eine schlechtere Seite konvertiert messbar schlechter |
| Erreichbare Conversion | 2,0 % | ein Redesign bringt auf den Median, nicht darüber |
| Rückgewinnbar | `erreichbar − heute` (gedeckelt) | das ist der monetarisierte Hebel |

Beispiel (Score 38): heutige Conversion ≈ 2,0 % × (0,40 + 0,60 × 0,38) = **1,26 %**,
rückgewinnbar ≈ 0,74 Prozentpunkte. Bei 1.000 Besuchern und 350 € → ≈ **2.590 €/Monat** (Spanne ±25 %).

## Quellen

1. **Ladezeit → Conversion** — Google / Deloitte, *„Milliseconds Make Millions"* (2020).
   Schon 0,1 s schnellere Ladezeit steigert Conversions messbar.
   <https://www2.deloitte.com/ie/en/pages/consulting/articles/milliseconds-make-millions.html>
2. **Mobile-Bounce** — Google / SOASTA Research. 53 % der mobilen Besuche werden abgebrochen, wenn
   das Laden länger als 3 s dauert.
   <https://www.thinkwithgoogle.com/consumer-insights/consumer-trends/mobile-site-load-time-statistics/>
3. **Baseline-Conversion KMU** — WordStream / Unbounce Conversion Benchmark. Median ~1–3 %.
   <https://www.wordstream.com/blog/ws/2014/03/17/what-is-a-good-conversion-rate>
4. **Auftrags-/Lead-Wert** — konservative Modellannahme, vom Nutzer überschreibbar.

## Schutz gegen den „Fantasiezahl"-Vorwurf

- **Spanne statt Punktwert** (±25 %); der Counter tickt auf die Mitte.
- **Editierbare Eingangsgrößen** (Besucher, Auftragswert) → interaktives Modell, kein Behauptungs-Fakt.
- **Harte Deckelung** des Uplifts → keine absurden Beträge.
- **Versionierung** über `benchmark_version` → alte Reports bleiben reproduzierbar.
- **Sprache durchgehend „geschätzt / Modellrechnung / Annahme"**, nie „Sie verlieren exakt".
