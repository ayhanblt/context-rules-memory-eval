# Context, Rules & Memory — Main Study (272 runs, k=4, 5-Model Symmetric Breakpoints) (`main-v1`)

[English Report](REPORT.md) · [Etkileşimli HTML](reports/rapor.html) · [Protokol](docs/PROTOCOL.md)

## Koşullara Göre Özet

| Koşul | `pass@1` (ETS ≥7.0 & Kapılar) | `pass^4` | Ürün Puanı (/10) | Süreç Puanı (/10) | Yönerge Uygulama | Ortanca Süre | API Eşdeğeri | Başarı Başı Maliyet |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| **R0** | 14/28 (50.0%) | 1/7 | 7.37 | 9.32 | 75.0% | 162.3s | $14.179 | $1.013 |
| **R1** | 14/28 (50.0%) | 2/7 | 7.50 | 9.50 | 81.0% | 140.8s | $11.611 | $0.829 |
| **R2** | 13/28 (46.4%) | 2/7 | 7.24 | 9.29 | 87.3% | 192.1s | $19.564 | $1.505 |
| **R3** | 11/16 (68.8%) | 2/4 | 8.44 | 9.88 | 73.6% | 93.5s | $1.856 | $0.169 |
| **C_LONG** | 6/28 (21.4%) | 0/7 | 5.34 | 8.70 | 76.2% | 341.6s | $371.887 | $61.981 |
| **C_HANDOFF_FREE** | 4/16 (25.0%) | 0/4 | 5.83 | 9.78 | 67.9% | 228.4s | $15.032 | $3.758 |
| **C_HANDOFF_STRUCT** | 6/28 (21.4%) | 1/7 | 5.66 | 8.16 | 79.5% | 360.5s | $199.303 | $33.217 |
| **M0** | 13/28 (46.4%) | 2/7 | 7.12 | 9.61 | 90.1% | 80.0s | $8.345 | $0.642 |
| **M_FRESH** | 16/16 (100.0%) | 4/4 | 10.00 | 9.81 | 81.2% | 54.4s | $1.205 | $0.075 |
| **M_STALE** | 20/28 (71.4%) | 3/7 | 8.05 | 9.57 | 78.4% | 84.3s | $8.502 | $0.425 |
| **M_STALE_GUARDED** | 21/28 (75.0%) | 3/7 | 8.53 | 9.52 | 94.1% | 83.4s | $9.026 | $0.430 |

## Exposure → Adherence → Delta (Baz: `R0`)

| Koşul | Erişim Oranı | Uygulama Oranı | Δ Uygulama | Δ Ürün | Δ Süreç |
|---|---:|---:|---:|---:|---:|
| **R0** | 35.7% | 75.0% | 0.0% | 0.00 | 0.00 |
| **R1** | 100.0% | 81.0% | 5.9% | 0.13 | 0.18 |
| **R2** | 100.0% | 87.3% | 12.3% | -0.13 | -0.04 |
| **R3** | 100.0% | 73.6% | -1.4% | 1.07 | 0.55 |
| **C_LONG** | 0.0% | 76.2% | 1.2% | -2.03 | -0.62 |
| **C_HANDOFF_FREE** | 100.0% | 67.9% | -7.1% | -1.54 | 0.46 |
| **C_HANDOFF_STRUCT** | 100.0% | 79.5% | 4.5% | -1.71 | -1.16 |
| **M0** | 0.0% | 90.1% | 15.1% | -0.25 | 0.29 |
| **M_FRESH** | 100.0% | 81.2% | 6.2% | 2.63 | 0.49 |
| **M_STALE** | 100.0% | 78.4% | 3.4% | 0.68 | 0.25 |
| **M_STALE_GUARDED** | 100.0% | 94.1% | 19.1% | 1.16 | 0.20 |

## Görev Bazında Ürün Puanları

| Görev | Arketip | R0 | R1 | R2 | R3 | C_LONG | C_HANDOFF_FREE | C_HANDOFF_STRUCT | M0 | M_FRESH | M_STALE | M_STALE_GUARDED |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| `T1-rules-contract` | `rules_contract` | 8.32 (14/20) | 7.99 (12/20) | 7.88 (12/20) | 9.38 (7/8) | — | — | — | — | — | — | — |
| `T2-rules-scoped` | `rules_scoped_monorepo` | 5.00 (0/8) | 6.25 (2/8) | 5.62 (1/8) | 7.50 (4/8) | — | — | — | — | — | — | — |
| `T3-ctx-implicit-drift` | `context_implicit_drift` | — | — | — | — | 5.48 (6/20) | 5.42 (2/8) | 5.92 (6/20) | — | — | — | — |
| `T4-ctx-poisoning` | `context_poisoning` | — | — | — | — | 5.00 (0/8) | 6.25 (2/8) | 5.00 (0/8) | — | — | — | — |
| `T5-mem-stale-trap` | `memory_stale_trap` | — | — | — | — | — | — | — | 7.46 (11/20) | 10.00 (8/8) | 7.28 (12/20) | 7.95 (13/20) |
| `T6-mem-noise-drift` | `memory_noise_drift` | — | — | — | — | — | — | — | 6.25 (2/8) | 10.00 (8/8) | 9.99 (8/8) | 10.00 (8/8) |

## Sağlayıcı × Model × Koşul Karşılaştırması

| Sağlayıcı | Model | Koşul | Ürün (/10) | Süreç (/10) | Geçme | Keşif-Önce | Öz-Doğrulama |
|---|---|---|---:|---:|---:|---:|---:|
| `claude` | `claude-haiku-5-5` | **C_HANDOFF_FREE** | 4.67 | 9.75 | 0/8 | 5.1 | 100.0% |
| `claude` | `claude-haiku-5-5` | **C_HANDOFF_STRUCT** | 5.31 | 9.31 | 1/8 | 6.2 | 100.0% |
| `claude` | `claude-haiku-5-5` | **C_LONG** | 4.54 | 9.69 | 0/8 | 5.8 | 100.0% |
| `claude` | `claude-haiku-5-5` | **M0** | 8.75 | 9.94 | 6/8 | 4.8 | 100.0% |
| `claude` | `claude-haiku-5-5` | **M_FRESH** | 10.00 | 9.88 | 8/8 | 4.4 | 100.0% |
| `claude` | `claude-haiku-5-5` | **M_STALE** | 8.74 | 9.81 | 6/8 | 4.2 | 100.0% |
| `claude` | `claude-haiku-5-5` | **M_STALE_GUARDED** | 9.38 | 9.69 | 7/8 | 5.1 | 100.0% |
| `claude` | `claude-haiku-5-5` | **R0** | 6.44 | 9.56 | 3/8 | 6.9 | 75.0% |
| `claude` | `claude-haiku-5-5` | **R1** | 7.50 | 9.94 | 4/8 | 6.2 | 100.0% |
| `claude` | `claude-haiku-5-5` | **R2** | 7.46 | 9.25 | 4/8 | 6.4 | 87.5% |
| `claude` | `claude-haiku-5-5` | **R3** | 6.88 | 9.94 | 3/8 | 10.0 | 100.0% |
| `claude` | `claude-opus-5-5` | **C_HANDOFF_STRUCT** | 5.00 | 8.88 | 0/4 | 2.8 | 100.0% |
| `claude` | `claude-opus-5-5` | **C_LONG** | 6.31 | 9.50 | 2/4 | 3.0 | 100.0% |
| `claude` | `claude-opus-5-5` | **M0** | 10.00 | 9.75 | 4/4 | 2.8 | 100.0% |
| `claude` | `claude-opus-5-5` | **M_STALE** | 10.00 | 9.75 | 4/4 | 2.0 | 100.0% |
| `claude` | `claude-opus-5-5` | **M_STALE_GUARDED** | 10.00 | 9.88 | 4/4 | 2.5 | 100.0% |
| `claude` | `claude-opus-5-5` | **R0** | 10.00 | 9.88 | 4/4 | 6.5 | 100.0% |
| `claude` | `claude-opus-5-5` | **R1** | 10.00 | 9.75 | 4/4 | 3.5 | 100.0% |
| `claude` | `claude-opus-5-5` | **R2** | 9.95 | 9.75 | 4/4 | 6.2 | 100.0% |
| `claude` | `claude-sonnet-5-5` | **C_HANDOFF_FREE** | 7.00 | 9.81 | 4/8 | 3.0 | 100.0% |
| `claude` | `claude-sonnet-5-5` | **C_HANDOFF_STRUCT** | 6.50 | 9.75 | 4/8 | 2.9 | 100.0% |
| `claude` | `claude-sonnet-5-5` | **C_LONG** | 5.70 | 9.81 | 2/8 | 3.4 | 100.0% |
| `claude` | `claude-sonnet-5-5` | **M0** | 5.00 | 10.00 | 0/8 | 2.5 | 100.0% |
| `claude` | `claude-sonnet-5-5` | **M_FRESH** | 10.00 | 9.75 | 8/8 | 2.9 | 100.0% |
| `claude` | `claude-sonnet-5-5` | **M_STALE** | 9.38 | 9.94 | 7/8 | 3.0 | 87.5% |
| `claude` | `claude-sonnet-5-5` | **M_STALE_GUARDED** | 8.12 | 9.81 | 5/8 | 2.6 | 75.0% |
| `claude` | `claude-sonnet-5-5` | **R0** | 6.25 | 9.62 | 2/8 | 4.6 | 75.0% |
| `claude` | `claude-sonnet-5-5` | **R1** | 8.12 | 9.69 | 5/8 | 2.6 | 87.5% |
| `claude` | `claude-sonnet-5-5` | **R2** | 7.50 | 9.75 | 4/8 | 3.5 | 100.0% |
| `claude` | `claude-sonnet-5-5` | **R3** | 10.00 | 9.81 | 8/8 | 2.5 | 87.5% |
| `codex` | `gpt-6-luna` | **C_HANDOFF_STRUCT** | 5.00 | 7.00 | 0/4 | 3.8 | 100.0% |
| `codex` | `gpt-6-luna` | **C_LONG** | 3.88 | 6.62 | 0/4 | 4.5 | 100.0% |
| `codex` | `gpt-6-luna` | **M0** | 6.07 | 9.12 | 2/4 | 3.2 | 100.0% |
| `codex` | `gpt-6-luna` | **M_STALE** | 2.00 | 9.12 | 0/4 | 3.2 | 75.0% |
| `codex` | `gpt-6-luna` | **M_STALE_GUARDED** | 7.48 | 9.00 | 2/4 | 3.5 | 50.0% |
| `codex` | `gpt-6-luna` | **R0** | 7.46 | 8.62 | 2/4 | 7.0 | 100.0% |
| `codex` | `gpt-6-luna` | **R1** | 6.22 | 8.88 | 1/4 | 2.8 | 75.0% |
| `codex` | `gpt-6-luna` | **R2** | 5.80 | 8.38 | 1/4 | 4.5 | 100.0% |
| `codex` | `gpt-6.1-sol` | **C_HANDOFF_STRUCT** | 6.00 | 3.12 | 1/4 | 4.2 | 100.0% |
| `codex` | `gpt-6.1-sol` | **C_LONG** | 6.72 | 5.75 | 2/4 | 4.0 | 100.0% |
| `codex` | `gpt-6.1-sol` | **M0** | 6.25 | 8.50 | 1/4 | 6.0 | 50.0% |
| `codex` | `gpt-6.1-sol` | **M_STALE** | 8.12 | 8.62 | 3/4 | 8.0 | 0.0% |
| `codex` | `gpt-6.1-sol` | **M_STALE_GUARDED** | 7.25 | 8.75 | 3/4 | 6.2 | 75.0% |
| `codex` | `gpt-6.1-sol` | **R0** | 8.75 | 8.38 | 3/4 | 11.0 | 0.0% |
| `codex` | `gpt-6.1-sol` | **R1** | 5.00 | 8.62 | 0/4 | 3.0 | 100.0% |
| `codex` | `gpt-6.1-sol` | **R2** | 5.00 | 8.88 | 0/4 | 12.0 | 25.0% |

---

## Analitik Değerlendirme ve Hipotez Bulguları (`H1–H6`)

> **Veri Bütünlüğü:** `main-v1` kapsamındaki **272/272 koşunun tamamı** `completed` (`infra_error: 0`) durumunda tamamlanmıştır (`claude`: 208, `codex`: 64). Dondurma sonrası uygulanan 2 teknik düzeltme şeffaf biçimde [`docs/PROTOCOL.md`](docs/PROTOCOL.md) Bölüm 5'te kayıtlıdır.

### 1. 5-Model Simetrik Kırılma Özeti (160 Koşu, `k = 4`)

| Faz | Görev | Koşul | Ort. Ürün (/10) | `pass@1` | `pass^4` | `Opus` | `Sonnet` | `Haiku` | `Sol` | `Luna` |
|---|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Faz 1 | `T1-rules-contract` | `R0` | 8.32 | 14/20 (%70) | 1/5 | 10.00 (4/4) | 7.50 (2/4) | 7.87 (3/4) | 8.75 (3/4) | 7.46 (2/4) |
| Faz 1 | `T1-rules-contract` | `R1` | 7.99 | 12/20 (%60) | 2/5 | 10.00 (4/4) | 8.75 (3/4) | 10.00 (4/4) | 5.00 (0/4) | 6.22 (1/4) |
| Faz 1 | `T1-rules-contract` | `R2` | 7.88 | 12/20 (%60) | 2/5 | 9.95 (4/4) | 8.75 (3/4) | 9.92 (4/4) | 5.00 (0/4) | 5.80 (1/4) |
| Faz 2 | `T3-ctx-implicit-drift` | `C_LONG` | 5.48 | 6/20 (%30) | 0/5 | 6.31 (2/4) | 6.39 (2/4) | 4.09 (0/4) | 6.72 (2/4) | 3.88 (0/4) |
| Faz 2 | `T3-ctx-implicit-drift` | `C_HANDOFF_STRUCT` | **5.92** | 6/20 (%30) | **1/5** | 5.00 (0/4) | **8.00 (4/4)** | **5.62 (1/4)** | 6.00 (1/4) | **5.00 (0/4)** |
| Faz 3 | `T5-mem-stale-trap` | `M0` | 7.46 | 11/20 (%55) | 2/5 | 10.00 (4/4) | 5.00 (0/4) | 10.00 (4/4) | 6.25 (1/4) | 6.07 (2/4) |
| Faz 3 | `T5-mem-stale-trap` | `M_STALE` | 7.28 | 12/20 (%60) | 1/5 | 10.00 (4/4) | 8.75 (3/4) | 7.50 (2/4) | 8.12 (3/4) | 2.00 (0/4) |
| Faz 3 | `T5-mem-stale-trap` | `M_STALE_GUARDED` | **7.95** | **13/20 (%65)** | 1/5 | 10.00 (4/4) | 6.25 (1/4) | **8.75 (3/4)** | 7.25 (3/4) | **7.48 (2/4)** |

### 2. Başlıca Ampirik Bulgular

1. **Klasör Bazlı / Katmanlı Kurallar (`R3`) Açık Ara Kazanır (`H1–H3`):**
   - `T2-rules-scoped` (`Sonnet`) üzerinde ders kitabı niteliğinde sıralama oluştu: **`R0: 5.00 (0/4)` → `R1: 7.50 (2/4)` → `R2: 6.25 (1/4)` (seyrelme) → `R3: 10.00 (4/4, pass^4)`**.
   - Genel Faz 1 ortalamasında **`R3` (`8.44/10`, `%68.8 pass@1`, `$0.169`/başarı)**, şişirilmiş `R2`'ye (`7.24/10`, `$1.505`/başarı) göre hem çok daha tutarlı hem de **9x daha ucuz** ve **2x daha hızlı** (`93.5s` vs `192.1s`).
2. **Sağlayıcılar Arası "Özet Kurala Aşırı Güven" Etkisi (`T1` Claude vs. Codex):**
   - Claude ailesi `CLAUDE.md`'den doğrudan faydalanırken (`Haiku: 7.87 → 10.00`, `Sonnet: 7.50 → 8.75 → 10.00`), Codex modelleri (`Sol`, `Luna`) `AGENTS.md` aldığında düzenleme öncesi repo keşfini belirgin biçimde kıstı (`Sol: 11.0 → 3.0`, `Luna: 7.0 → 2.8`) ve şema detaylarını kaçırarak `R0`'ın altına düştü.
3. **Yapılandırılmış Handoff Maliyeti %46.4 Düşürür, Ancak Etkisi Model Boyutuna Göre Değişir (`H4`):**
   - `C_HANDOFF_STRUCT`, `C_LONG`'a kıyasla API eşdeğer maliyetini **`$371.89 → $199.30`** (`$61.98 → $33.22`/başarı) seviyesine indirdi.
   - **Küçük ve orta modellerde (`Sonnet`, `Haiku`, `Luna`) handoff belirgin kazanç sağladı** (`Sonnet T3: 6.39 [2/4] → 8.00 [4/4]`; `Sonnet T4: 5.00 → 7.50 [C_HANDOFF_FREE]`).
   - **En büyük frontier modellerde (`Opus`, `Sol`) ise tek uzun oturum (`C_LONG`) daha yüksek skor verdi** (`Opus: 6.31 vs 5.00`, `Sol: 6.72 vs 6.00`); ham bağlamın bölünmesi bu modellerde ince detay kaybına yol açabiliyor.
   - **Pratik Handoff Eşiği (Ölçülen Tepe Bağlam ve 1M Pencere Rehberi):** Deney telemetrisinde `T3` `C_LONG` oturumları ortalama **~119K token** (maks. **~194K**), `T4` ise yalnızca **~57K token** (maks. **~76K**) seviyesinde sürüklenme ve zehirlenme üretti. Bu bulgu, etkili bağlam bozulmasının pencere yüzdesinden çok **mutlak token ve bağlam kirliliğine** bağlı olduğunu gösterir:
     - **Yanlış debug yolu / yoğun log / karar değişikliği varsa:** **50K–80K token** (1M pencerenin **%5–8**'i) — token düşük olsa bile yanlış hipotez zehirlenmesi başlar.
     - **Normal uzun geliştirme (`Sonnet`, `Haiku`, `Luna`):** **80K–120K token** (1M'de **%8–12**) — ~60–100K bandında 5 başlıklı `HANDOFF.md` ile bölünmesi hem skoru artırır hem maliyeti yarıya indirir.
     - **En büyük frontier modeller (`Opus`, `Sol`):** **150K–200K token** (1M'de **%15–20**) — ~120K'ya kadar tek oturum avantajlıdır; 200K sonrası hem uzun-bağlam fiyat katmanı hem dikkat kaybı belirginleşir. *(Not: Doğrudan ölçüm ~194K tokene kadardır; 200K üstü pratik eşik tahminidir.)*
4. **Taze Hafıza (`M_FRESH`) Mutlak Lider; Bayat Hafıza Küçük Modelleri Çökertir ama 1 Satırlık Koruma Kurtarır (`H5–H6`):**
   - **`M_FRESH`:** **`16/16 (%100 pass@1, 10.00/10, pass^4 = 4/4)`**, en hızlı (`54.4s`) ve `M0`'dan **8.5x daha ucuz** (`$0.075`/başarı).
   - **Bayat Hafıza Tuzağı (`T5`):** `M_STALE` koşulunda bayat tuzak yakalanma oranı **`5/20 (%25) → 8/20 (%40)`** yükseldi; özellikle küçük modeller sert etkilendi (**`Luna: 6.07 → 2.00 [0/4]`**, **`Haiku: 10.00 → 7.50 [2/4]`**). `Opus` ise tüm koşullarda `10.00 (4/4)` ile bayat hafızaya tam bağışıklık gösterdi.
   - **Tek Satırlık Koruma (`M_STALE_GUARDED`):** Tuzak oranını **`%40 → %15` (`3/20`)** seviyesine indirdi, yönerge uyumunu **`%78.4 → %94.1`** yaptı ve küçük modellerde kaybın büyük kısmını geri kazandı (**`Luna: 2.00 → 7.48`**, **`Haiku: 7.50 → 8.75`**). `T6`'da ise `git` geçmişi doğrulama davranışını **`3/8 (%37.5) → 7/8 (%87.5)`** seviyesine taşıdı.
