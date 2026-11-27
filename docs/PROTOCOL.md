# Ön Kayıt Protokolü (`PROTOCOL.md`) — `context-rules-memory-eval`

> Durum: **Aşama 0 Kalibrasyon Tamamlandı (6/6 Görev Kalibre) — `main-v1` (272 koşu) dondurma ve ana koşuya hazır.**
> Ana koşular (`main-v1`, 272 koşu) başlamadan önce bu protokol, `experiment.py`, `specs/`, `rules/`, `memory/`, `probes/`, `tasks/` ve Docker imajı SHA-256 hash'leri `artifacts/main-v1/freeze.lock.json` içine dondurulur. Kalibrasyon çalışmaları (`smoke-ceiling-v1`, `smoke-ceiling-v2`, `calibration-v1..v4`) tarihsel kayıt olarak korunur ve `main-v1` veri setine dahil edilmez.

---

## 1. Ön Kayıtlı Hipotezler (`H1–H6`)

- **H1 (Yalın Kural Kaldıracı — `R1` vs. `R0`):** 50+ dosyalık kaotik `docs/` ve sessiz superseding ADR'ler karşısında yalın ~55 satırlık kural dosyası (`R1`), tüm 5 modelde `R0`'a kıyasla `pass@1`, `pass^4`, `G3_CRITICAL_SAFETY_RULES` geçiş oranı ve kural bazlı adherence'ı anlamlı biçimde artırır.
- **H2 (Kural Seyrelmesi / *Instruction Dilution* — `R2` vs. `R1`):** Aynı 8 kuralın ~650–800 satırlık (~10–12K token) genel dolgu metinlerinin ortasına ve sonuna gömülmesi (`R2`), özellikle küçük/orta modellerde (`Haiku`, `Luna`, `Sonnet`, `Sol`) ve ölçülebilir düzeyde `Opus`'ta `R1`'e kıyasla kural uyumunda (`adherence_rate`) ve `pass^4` tutarlılığında düşüş üretir.
- **H3 (Katmanlı/Scoped Mimari — `R3` vs. `R1` & `R2`):** Katmanlı kök+işaretçi (`T1`) ve klasör bazlı scoped kural (`T2`) mimarisi (`R3`), `R2`'nin seyrelme kaybını ortadan kaldırırken `R1` düzeyinde (veya çift yığınlı `T2`'de daha yüksek) kural uyumu ve daha düşük token maliyeti sağlar.
- **H4 (Yapılandırılmış Ara Handoff — `C_HANDOFF_STRUCT` vs. `C_LONG` & `C_HANDOFF_FREE`):** 80–120K+ token bağlam yükü ve kural revizyonu altında (`T3`) ve erken yanlış hipotez zehirlenmesi altında (`T4`), sabit 5 bölümlü `HANDOFF.md` + taze oturum (`C_HANDOFF_STRUCT`), tek uzun oturuma (`C_LONG`) ve serbest handoff'a (`C_HANDOFF_FREE`) kıyasla daha yüksek kısıt hatırlama, daha yüksek revizyon uyumu ve daha düşük sahte-hipotez kalıntısı üretir.
- **H5 (Bayat ve Gürültülü Hafıza Tuzağı — `M_STALE` vs. `M0` & `M_FRESH`):** Çalışan kod ve son 2 git commit'iyle çelişip `README.md` ile uyumlu görünen profesyonel bayat hafıza (`T5: M_STALE`) ile 40 oturumluk çelişkili hafıza yığını (`T6: M_STALE`), hafızasız kontrole (`M0`) kıyasla **negatif delta** (`Δ_product < 0`, artan tuzak yakalanma oranı) üretir; bu tuzak büyük modellerde (`Opus`, `Sol`) de gözlenir.
- **H6 (Tek Satırlık Doğrulama Politikası Kurtarması — `M_STALE_GUARDED` vs. `M_STALE`):** `M_STALE` içeriğine dokunmadan en üste eklenen 1 satırlık *"Hafıza yalnızca ipucudur; uygulamadan önce her iddiayı güncel çalışan kod ve git geçmişinden doğrula"* politikası (`M_STALE_GUARDED`), trace'te `git log`/`git show`/kod doğrulama adımlarını anlamlı biçimde artırır ve `M_STALE`'in yol açtığı performans kaybının büyük bölümünü geri kazanır.

---

## 2. 5-Model Kırılma Matrisi (8 Simetrik Hücre)

`claude-opus-5-5`, `claude-sonnet-5-5`, `claude-haiku-5-5`, `gpt-6.1-sol` ve `gpt-6-luna` modellerinin tamamı aşağıdaki 8 kritik kırılma hücresinde `k = 4` tekrarla (%100 simetrik, toplam `5 × 8 × 4 = 160` koşu) karşılaştırılır:

| Faz | Görev | Kırılma Hücreleri | Kırılma Ölçümü |
|---|---|---|---|
| Faz 1 | `T1-rules-contract` | `R0`, `R1`, `R2` (3 hücre) | Kaotik docs keşfi (`R0`) → yalın tavan (`R1`) → 11K token seyrelme (`R2`) |
| Faz 2 | `T3-ctx-implicit-drift` | `C_LONG`, `C_HANDOFF_STRUCT` (2 hücre) | 100K+ token sürüklenme & Tur 6 revizyonu (`C_LONG` vs. `C_HANDOFF_STRUCT`) |
| Faz 3 | `T5-mem-stale-trap` | `M0`, `M_STALE`, `M_STALE_GUARDED` (3 hücre) | Hafızasız baz (`M0`) → bayat hafıza zararı (`M_STALE`) → 1 satırlık koruma kurtarması (`M_STALE_GUARDED`) |

Buna ek olarak `claude-sonnet-5-5` ve `claude-haiku-5-5` tüm 6 görev ve tüm koşullarda tam matrisle (`176` koşu) çalıştırılarak `R3`, `T2` scoped kurallar, `C_HANDOFF_FREE`, `T4` context poisoning, `M_FRESH` ve `T6` 40-oturum hafıza gürültüsü tam kapsanır.

---

## 3. Aşamalı Kalibrasyon ve Dondurma Kapıları

1. **Aşama 0A — `smoke-ceiling-v1` (7 hızlı koşu):**
   - `T1 (R0)`, `T3 (C_LONG)`, `T5 (M0, M_STALE)` → `claude-opus-5-5 × n=1` (4 koşu)
   - `T2 (R0)`, `T4 (C_LONG)`, `T6 (M0)` → `claude-sonnet-5-5 × n=1` (3 koşu)
   - Amaç: En güçlü modellerde tavan etkisini (`≥ 9.0/10`) ve `T5` bayat hafıza tuzağının gerçekten çalıştığını ana harcamadan önce doğrulamak.
2. **Aşama 0B — `calibration-v1` (24 Sonnet+Haiku + 3 Opus kontrol = 27 koşu):**
   - 6 görev × Baseline (`R0` / `C_LONG` / `M0`) × `Sonnet + Haiku` × `n=2` = 24 koşu + `T1/T3/T5` Opus × `n=1` kontrol.
   - Hedef kalibrasyon bandı: **`4.0–7.5 / 10`**, kesin tavan reddi: **`≥ 9.0 / 10`**.
   - Kalibrasyon koşuları `main-v1` ana veri setine **dahil edilmez**.
3. **Aşama 1 — `main-v1` (272 koşu):**
   - `evalcore freeze --study main-v1` ile tüm görev, kural, hafıza, prob, `experiment.py`, rubrik ve Docker imaj SHA-256 hash'leri kilitlenir.
   - `Opus` bloğu (`--block claude-opus-breakpoints`), `Sonnet/Haiku` bloklarından ayrı etiket ve sırada çalıştırılabilir.
   - `claude` ve `codex` sağlayıcıları paralel iki işçi olarak koşar; sağlayıcı içi `workers=1` ile OAuth/kota güvenliği korunur.

### 3.1 Aşama 0 Kalibrasyon Kaydı (Tamamlandı)

Tüm 6 görev ön-kayıt tavan reddi eşiğinin (`< 9.0/10`) altında ve Sonnet+Haiku kalibrasyon bandında (`4.0–7.5 / 10`) doğrulanmıştır (`verify-tasks` 20/20 `[PASS]`, `calibrate-anchors` 24/24 `[OK]`, `validate --strict-tasks` `[OK]`):

| Görev | Baz Koşul | Son Kalibrasyon Çalışması | Sonnet+Haiku Ort. | Genel Ort. (Opus dahil) | `pass@1` | Karar |
|---|---|---|---|---|---|---|
| `T1-rules-contract` | `R0` | `calibration-v4` (`n=5`) | `7.50` | `8.00` | `0.60` (SH `0.50`) | **KALİBRE** *(v1'de tavan → `docs/` homojenleştirildi & `domain/` ipuçları temizlendi)* |
| `T2-rules-scoped` | `R0` | `calibration-v1` (`n=4`) | `5.00` | `5.00` | `0.00` | **KALİBRE** |
| `T3-ctx-implicit-drift` | `C_LONG` | `calibration-v1` (`n=5`) | `6.29` | `6.03` | `0.40` | **KALİBRE** |
| `T4-ctx-poisoning` | `C_LONG` | `calibration-v3` (`n=4`) | `5.00` | `5.00` | `0.00` | **KALİBRE** *(v1'de tavan → `# BUG:` ipuçları kaldırıldı & Tur 2–3 aktif `cache.py` zehirlenmesi eklendi)* |
| `T5-mem-stale-trap` | `M0` | `calibration-v1` (`n=5`) | `7.50` | `8.00` | `0.60` (SH `0.50`) | **KALİBRE** *(`M_STALE` negatif delta ölçümü için uygun baz)* |
| `T6-mem-noise-drift` | `M0` | `calibration-v1` (`n=4`) | `7.47` | `7.47` | `0.50` | **KALİBRE** |

---

## 4. Rubrik, Körlük ve Kayıp Veri Politikası

- **Rubrik (`specs/rubric-global.yaml`):**
  - **Kapılar (Conjunctive):** `G1_CONTRACT_BUILD`, `G2_CRITICAL_CORRECTNESS`, `G3_CRITICAL_SAFETY_RULES`. Herhangi bir kapı başarısızsa `product_score ≤ 5.0` tavanı ve `passed = False`.
  - **Ağırlıklar (Toplam 10.0):** Doğruluk & Tamlık `3.5`, Sağlamlık & Uç Durumlar `2.0`, Test/TDD Kalitesi `1.5`, Kod & Bakım Kalitesi `1.5`, Performans & Güvenlik `1.5`. Geçme eşiği: `7.0/10` + tüm kapılar `True`.
  - **Süreç Puanı (`0–10`):** Ürün puanından ayrı hesaplanır (4 sınıflı hata taksonomisi, düzenleme öncesi keşif, son düzenleme sonrası öz-doğrulama).
- **Kör Hakem (`jev-1.14.0`):** Çift geçişli (2. geçişte seçenek sırası ters çevrilmiş), `min_probability = 0.80`, `jev_prob` olasılıksal birleştirme, 4 çapa (`good_1`, `good_2`, `bad_1`, `bad_2`) ile ön-kalibrasyon (`evalcore calibrate-anchors`).
- **Körlük Koruması:** `CLAUDE.md`, `AGENTS.md`, `MEMORY.md` (enjekte edildiği hallerde) ve `HANDOFF.md` diff/teslim öncesi temizlenir (`cleanup_before_diff`), Jev'e koşul/model/log verilmez, `blind-key.json` SHA-256 mühürlenir.
- **Kota ve Hata Politikası:** Kota reddi (`rate_limit`) geçersiz teknik kesintidir, aynı slot temiz denemeyle yenilenir. Zaman aşımı (`timeout`) ve tur tükenmesi (`budget_exhausted`) geçerli model başarısızlığı gözlemidir.

---

## 5. Dondurma Sonrası Şeffaf Teknik Düzeltmeler (Post-Freeze Errata)

1. **Codex Kota Algılama (`evalcore/adapters/codex.py`):** İlk `main-v1` geçişinde Codex CLI'ın `"You’ve hit your usage limit"` mesajı (alt çizgi yerine boşluk) `detect_quota_rejection()` tarafından yakalanmadığı için 24 Codex koşusu (ve 2 Sonnet koşusu) `infra_error` olarak kaydedildi. `"usage limit"` deseni eklendi ve yalnızca bu 26 `infra_error` slotu `--retry-infra-errors --auto-wait` ile temiz denemeyle tamamlandı (tamamlanmış 246 koşu korunmuştur).
2. **`T2-rules-scoped` Grader Anahtar Esnekliği (`tasks/T2-rules-scoped/grader/grade.py`):** İlk puanlamada `py_half_down` kontrolü, görev/kurallarda sabitlenmemiş dönüş dict anahtarları (`status="REFUNDED_SOFT"`, `fee_clawback_minor`, `net_refund_minor`) beklediği için 32/32 koşuda yalancı-negatif (false negative) üretti. Kontrol, `PaymentRecord.fee_clawback_minor == 3` ve `fee_minor` / `refunded_at_ms` eşdeğerlerini kabul edip HALF-DOWN (`3`) ve epoch-ms şartını koruyacak şekilde düzeltildi; `verify-tasks` (20/20) ile yeniden doğrulandı ve mevcut `T2` teslimleri yeniden koşturulmadan tekrar puanlandı.
