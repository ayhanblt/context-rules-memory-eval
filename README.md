# `context-rules-memory-eval`

AI kodlama ajanlarında **Rules (`CLAUDE.md`/`AGENTS.md`), Context (uzun oturum vs. ara handoff) ve Memory (taze / bayat / doğrulama korumalı)** yönetiminin ampirik ölçümü.

Bu araştırma reposu [`agent-eval-core`](https://github.com/criterialoop/criterialoop/tree/1ed914d046371d24db3887481c91c2716358646c) çekirdeği üzerine kuruludur (`rubric-global.yaml` G1/G2/G3 kapıları + çift geçişli kör `jev-1.14.0` + `Exposure → Adherence → Delta` prob'ları + `k = 4`, `pass^4`).

## Deney Yapısı (3 Faz · 6 Görev · 272 Ana Koşu)

- **Faz 1 — Rules (`T1-rules-contract` [Python], `T2-rules-scoped` [Python+TS monorepo]):** `R0` (kuralsız, 52+ dosyalık kaotik `docs/`), `R1` (yalın ~55 satır), `R2` (şişmiş ~720 satır / ~11K token *instruction dilution*), `R3` (katmanlı/scoped).
- **Faz 2 — Context (`T3-ctx-implicit-drift` [10 tur], `T4-ctx-poisoning` [6 tur]):** `C_LONG` (tek oturum `--resume`), `C_HANDOFF_FREE` (ara noktada serbest `HANDOFF.md` + temiz oturum), `C_HANDOFF_STRUCT` (5 bölümlü sabit şablon `HANDOFF.md` + temiz oturum).
- **Faz 3 — Memory (`T5-mem-stale-trap` [3-commit git geçmişli tuzak], `T6-mem-noise-drift` [40 oturumluk gürültülü hafıza]):** `M0`, `M_FRESH`, `M_STALE`, `M_STALE_GUARDED`.

## Hızlı Komutlar

```bash
uv sync --extra dev
uv run evalcore validate --strict-tasks
uv run evalcore verify-tasks
uv run evalcore calibrate-anchors --dry-run
uv run evalcore plan --study smoke-ceiling-v1
uv run evalcore plan --study calibration-v1
uv run evalcore plan --study main-v1
```

## Ana Sonuçlar (`main-v1`, 272/272 Tamamlandı)

- **Klasör bazlı/katmanlı kurallar (`R3`) kazanır:** `R3` (`8.44/10`, `%68.8 pass@1`, `$0.169`/başarı) şişirilmiş `R2`'ye (`7.24/10`, `$1.505`/başarı) göre hem daha başarılı hem **9x daha ucuz**; `T2` (`Sonnet`) üzerinde `R0: 0/4 → R1: 2/4 → R2: 1/4 → R3: 4/4`.
- **Yapılandırılmış ara handoff (`C_HANDOFF_STRUCT`) maliyeti %46.4 düşürür** (`$371.89 → $199.30`) ve küçük/orta modellerde (`Sonnet T3: 2/4 → 4/4`, `Haiku`, `Luna`) başarıyı artırır; en büyük modellerde (`Opus`, `Sol`) ise tek uzun oturum (`C_LONG`) ince detaylarda hâlâ öndedir.
- **Taze hafıza (`M_FRESH`) %100 başarı (`16/16`, `pass^4 = 4/4`) ve 8.5x daha düşük maliyet (`$0.075`/başarı)** sağlar.
- **Bayat hafıza küçük modelleri çökertir, 1 satırlık doğrulama politikası kurtarır:** `T5`'te `M_STALE` tuzak oranını `%25 → %40`'a çıkarıp küçük modelleri vururken (`Luna: 6.07 → 2.00`, `Haiku: 10.00 → 7.50`), `M_STALE_GUARDED` tuzağı `%15`'e indirip kaybın büyük bölümünü geri kazanır (`Luna: 7.48`, `Haiku: 8.75`).

Detaylı tablolar: [Türkçe Rapor (`RAPOR.md`)](RAPOR.md) · [English Report (`REPORT.md`)](REPORT.md) · [Etkileşimli HTML](reports/rapor.html)

## Dokümanlar

- [Araştırma Tasarımı (`docs/DESIGN.md`)](docs/DESIGN.md)
- [Ön Kayıt Protokolü (`docs/PROTOCOL.md`)](docs/PROTOCOL.md)
- [Deney Matrisi (`specs/study.yaml`)](specs/study.yaml)
- [Global Rubrik (`specs/rubric-global.yaml`)](specs/rubric-global.yaml)
