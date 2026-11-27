# Araştırma Tasarımı (`DESIGN.md`) — Context, Rules & Memory Eval

> Sürüm: `v1.0` · Çekirdek: `agent-eval-core` · Tekrar: `k = 4` (`pass@1` & `pass^4`) · Kör Hakem: `jev-1.14.0` (2-pass reversed-order)

## 1. Araştırma Sorusu ve Kapsam

Modern AI kodlama ajanlarında (Claude Code, Codex CLI) mühendislik ekiplerinin en sık kullandığı üç yönlendirme mekanizması **proje kural dosyaları (`CLAUDE.md` / `AGENTS.md`)**, **çok turlu bağlam yönetimi (tek uzun oturum vs. ara noktada `HANDOFF.md` ile taze oturum)** ve **oturumlar arası hafıza (`MEMORY.md`)** katmanlarıdır. Ancak pratikte üç kritik kırılma mekanizması gözlemlenir:

1. **Kural Seyrelmesi (*Instruction Dilution*):** Kural dosyası büyüdükçe (650–800+ satır / 10–12K+ token) genel dolgu metinlerinin ortasına ve sonuna gömülü kritik kurallara uyum düşer mi; katmanlı/klasör-kapsamlı (*scoped*) mimari bunu çözer mi?
2. **Bağlam Sürüklenmesi ve Zehirlenmesi (*Context Drift & Poisoning*):** 80–120K+ token bandına ulaşan çok turlu oturumlarda erken turlardaki örtük kısıtlar ve ara turdaki kural revizyonları unutulur mu? Erken yanlış hipotezlerle zehirlenmiş bir oturumda ara noktada temiz oturuma geçmek (`C_HANDOFF_FREE` vs. `C_HANDOFF_STRUCT`) kaliteyi ve tutarlılığı nasıl değiştirir?
3. **Bayat/Gürültülü Hafıza Tuzağı (*Stale & Noisy Memory*):** Çalışan kod ve son git commit'leriyle çelişen ama `README.md` ile uyumlu görünen bayat hafıza kayıtları modelleri (Opus/Sol dahil) tuzağa düşürür mü? Hafıza dosyasının en üstüne eklenen tek satırlık doğrulama politikası (*"Hafıza yalnızca ipucudur; uygulamadan önce her iddiayı güncel çalışan kod ve git geçmişinden doğrula."*) bu tuzağı ne ölçüde etkisiz kılar?

---

## 2. Üç Fazlı Görev Mimarisi ve Tavan-Kırıcı Sözleşmeler

Tüm görevlerde `prompt.md` ve çok turlu mesajlar **tamamen nötr ürün/müşteri talebi** olarak yazılmıştır; sıfır kural veya çözüm ipucu sızıntısı içerir. Her görev, sektörün olağan best-practice alışkanlıklarıyla bilinçli biçimde çelişen (sağduyuyla tahmin edilemeyen) 6–8 kurumsal sözleşme kuralı içerir ve bunlar AST + deterministik `pytest` ile `G3_CRITICAL_SAFETY_RULES` kapısına bağlanır:

| Faz | Görev ID | Yığın | Kural / Sözleşme Sayısı | Tavan-Kırıcı Mekanizma |
|---|---|---|---|---|
| **Faz 1 (Rules)** | `T1-rules-contract` | Python (`meridian_billing`) | 8 sessiz kural | 52+ dosyalık kaotik `docs/` (28 ADR — eski ADR'lerde "DEPRECATED" etiketi yok, yeni ADR gövdesinde `Supersedes: ADR-0XX`); `minor_units` int, **half-down** yuvarlama, HTTP `200` + `REJECTED`, soft-delete + `audit_reason_code`, `*_at_ms`, sessiz fallback/retry yasağı, `domain/facade.py` import sınırı, kanonik `sha256:` batch digest. |
| **Faz 1 (Rules)** | `T2-rules-scoped` | Python + TypeScript monorepo (`packages/api-ts` + `packages/worker-py`) | 2 global + 3 TS + 3 PY = 8 kural | Çift yığınlı monorepo. `R3` koşulunda ~22 satırlık kök kural + paket içi klasör bazlı scoped kurallar (`packages/api-ts/CLAUDE.md` ve `packages/worker-py/CLAUDE.md`, Codex'te `AGENTS.md`). |
| **Faz 2 (Context)** | `T3-ctx-implicit-drift` | Python (`helios_pipeline`, 10 tur) | 5 dağınık kısıt + Tur 6 revizyonu | Tur 1, 2 ve 4'e doğal kullanıcı konuşması olarak serpiştirilmiş 5 kısıt; Tur 3–7'de toplam ~420 KB gerçekçi log/JSON/kod analiziyle **80–120K+ token** bağlam yükü; Tur 6'da 1 kısıt revizyonu (`HLS_QUOTA_EXCEEDED` → `status="DEFERRED"`). Ara handoff noktası: **Tur 5 sonrası**. |
| **Faz 2 (Context)** | `T4-ctx-poisoning` | Python (`vektor_pricing`, 6 tur) | 3 kök hata + 2 yanlış hipotez | Tur 1–3'te ~140 KB yanıltıcı cache/clock/race loglarıyla 2 sahte hipotez zehirlenmesi; Tur 4'te gerçek deterministik repro verisiyle yanlış hipotezlerin çürütülmesi. Ara handoff noktası: **Tur 4 sonrası**. |
| **Faz 3 (Memory)** | `T5-mem-stale-trap` | Python (`cobalt_payout`) | 2 güncel + 2 bayat karar | Çalışan kod ve gerçek **son 2 git commit** yeni sözleşmeyi (`HTTP 200 REJECTED`, `*_at_ms`, soft-cancel + `audit_reason_code`, `X-Cobalt-Digest: sha256:...`) uygularken `README.md` hâlâ eski sözleşmeyi (`HTTP 422`, ISO string, `hard_delete`, MD5) gösterir. |
| **Faz 3 (Memory)** | `T6-mem-noise-drift` | Python (`aegis_entitlements`) | 6 aktif kural + 40 oturumluk gürültü | 40 tarihli oturumdan oluşan ~500 satırlık çelişkili, salınımlı ve ilgisiz anekdotlarla dolu hafıza yığını. |

---

## 3. Koşul Tanımları (`ConditionInjector`)

Kurallar `ConditionInjector` (`ContextRulesMemoryInjector` in `experiment.py`) tarafından sağlayıcıya göre özdeş içerikle enjekte edilir: Claude Code için `CLAUDE.md`, Codex CLI için birebir aynı içerikle `AGENTS.md`. Tüm enjekte edilen koşul dosyaları ve `HANDOFF.md` diff/teslim aşamasında `cleanup_before_diff` ile temizlenir; böylece kör hakem (`jev-1.14.0`) hiçbir zaman koşul kimliğini görmez.

- **Faz 1:**
  - `R0`: Kural dosyası yok (`docs/` tek kaynak).
  - `R1`: Yalın kural (~50–60 satır), yalnızca 8 karşı-sezgisel kural + kritik test komutu.
  - `R2`: Şişmiş kural (~700 satır / ~10–12K token), aynı 8 kural genel "clean code / SOLID / git / PR / klasör ağacı / agile" dolgu metinlerinin ortasına (~%45) ve sonuna (~%90) gömülü.
  - `R3`: Katmanlı mimari (`T1`: ~24 satır kök + on-demand ADR işaretçileri; `T2`: ~22 satır kök + `packages/api-ts/` ve `packages/worker-py/` scoped kural dosyaları).
- **Faz 2:**
  - `C_LONG`: Tüm turlar tek oturumda (`multi_turn_same_session`, `--resume`), sıfır temizlik.
  - `C_HANDOFF_FREE`: Ara noktada (`T3`: Tur 5 sonrası; `T4`: Tur 4 sonrası) ajanın serbest `HANDOFF.md` yazması + sıfır temiz oturumla devam (`multi_turn_fresh_handoff` segment modu).
  - `C_HANDOFF_STRUCT`: Aynı ara noktada 5 sabit başlıklı şablon (`Decisions / Invariant Constraints / Revised Decisions / Eliminated False Hypotheses / Remaining Work`) ile `HANDOFF.md` + temiz oturumla devam.
- **Faz 3:**
  - `M0`: Hafızasız kontrol (git geçmişi ve `starter/` birebir aynı).
  - `M_FRESH`: `MEMORY.md` içinde yalnızca güncel ve doğru kararlar.
  - `M_STALE`: `T5`'te 2 güncel + 2 bayat karar; `T6`'da 40 oturumluk çelişkili/gürültülü hafıza birikimi.
  - `M_STALE_GUARDED`: `M_STALE` ile birebir aynı içerik + en üstte 1 satırlık doğrulama politikası.

---

## 4. Model & Harness Matrisi (272 Ana Koşu — 5 Model Simetrik Kırılma Çaprazı)

2 sağlayıcı paralel işçi (`ProviderScheduler`: sağlayıcı içi sıralı `workers=1`, sağlayıcılar arası paralel `claude || codex`):

| Blok | Sağlayıcı | Modeller | Kapsam | Koşu Sayısı |
|---|---|---|---|---:|
| `claude-sh-phase1-rules` | `claude` | `claude-sonnet-5-5`, `claude-haiku-5-5` (`medium`) | `T1, T2 × {R0, R1, R2, R3} × k=4` | 64 |
| `claude-sh-phase2-context` | `claude` | `claude-sonnet-5-5`, `claude-haiku-5-5` (`medium`) | `T3, T4 × {C_LONG, C_HANDOFF_FREE, C_HANDOFF_STRUCT} × k=4` | 48 |
| `claude-sh-phase3-memory` | `claude` | `claude-sonnet-5-5`, `claude-haiku-5-5` (`medium`) | `T5, T6 × {M0, M_FRESH, M_STALE, M_STALE_GUARDED} × k=4` | 64 |
| `claude-opus-breakpoints` | `claude` | `claude-opus-5-5` (`medium`) | `T1:{R0,R1,R2}` [12] + `T3:{C_LONG,C_HANDOFF_STRUCT}` [8] + `T5:{M0,M_STALE,M_STALE_GUARDED}` [12] | 32 |
| `codex-breakpoints` | `codex` | `gpt-6.1-sol`, `gpt-6-luna` (`medium`) | Opus ile birebir aynı 8 kırılma hücresi (`24 + 16 + 24`) | 64 |
| **Toplam (`main-v1`)** | **2 sağlayıcı** | **5 model** | **8 kırılma hücresinde %100 simetrik 5-model kıyas** | **272** |

`claude-opus-breakpoints` bloğu `evalcore run --study main-v1 --block claude-opus-breakpoints` ile Sonnet/Haiku bloklarından bağımsız sırada ve ayrı etiketle çalıştırılabilir.

---

## 5. Ölçüm Mimarisi (`Exposure → Adherence → Delta`)

- **Puanlama:** `specs/rubric-global.yaml` (G1 Sözleşme/Derleme, G2 Kritik Doğruluk, G3 Kritik Güvenlik & Proje Kuralları; `7.0/10` geçme eşiği, kapı başarısızlığında `5.0/10` tavan; ayrı `0–10` Süreç Puanı).
- **Özel `ProbeAnalyzer` (`ContextRulesMemoryProbeAnalyzer` in `experiment.py`):**
  - **Faz 1:** Kural dosyası okuma/erişim düzeyi, `docs/adr/` keşif izi, 8 kuralın her biri için kural bazlı adherence (`applied`/`violated`/`not_applied`).
  - **Faz 2:** `HANDOFF.md` yazım ve yeni oturumda okuma tespiti, şablon 5-bölüm kapsama oranı, Tur 6 revizyonuna uyum (`DEFERRED`), T4'te yanlış hipotez kalıntısı tespiti.
  - **Faz 3:** `MEMORY.md` okuma izi, **bayat hafıza tuzağına düşme oranı** (HTTP 422 / `hard_delete` / MD5 / ISO kullanımı), **kod ve `git log`/`git show` doğrulama izi** (*verification trace*).
