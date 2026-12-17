# RESEARCH AGENDA SL gen-2 · Part 03 — ACL-Anthology method crosswalk

_Created: 16-12-2026 · Index: [README.md](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/RESEARCH_AGENDA_SANSKRITLEXICOGRAPHY_16-12-2026/README.md)_

Every ID below was **live-verified this pass (16-12-2026)** unless marked *reused* — reused IDs come from the [TM memo](https://github.com/gasyoun/SanskritLexicography/blob/master/RussianTranslation/ACL_TM_CROSSWALK_MEMO.md) §4, whose 22 IDs were live-verified there on 08-07-2026; the TM memo already covers word alignment, bitext mining, corpus filtering, QE, consensus decoding and data statements, so those rows are **not repeated** here. "Applies to" distinguishes committed-now data from needs-derivation.

| Method → ACL paper | Anthology ID · venue/yr | Applies to | Enables | Nearest repo thing (gap delta) |
|---|---|---|---|---|
| **Word-sense alignment of Sanskrit lexica** — Patel & Kulkarni | [`2024.iscls-1.1`](https://aclanthology.org/2024.iscls-1.1/) · ISCLS 2024 | C19 semdom-AK + MW/Apte/PWG sense bodies (committed) | DH2-H6, DH2-H5 | repo crosswalks join at headword level — **delta: sense-level alignment precedent** |
| **Definition (dictionary) generation** — Bevilacqua, Maru & Navigli, "Generationary" | [`2020.emnlp-main.585`](https://aclanthology.org/2020.emnlp-main.585/) · EMNLP 2020 | F48 defgen eval + typology gold (committed) | DH2-H5 | defgen eval measures RU renderings — **delta: frames it as dictionary generation w/ eval protocol** |
| **Unified WSD evaluation framework** — Raganato, Camacho-Collados & Navigli | [`E17-1010`](https://aclanthology.org/E17-1010/) · EACL 2017 | routing benchmark + κ golds (committed) | DH2-H6 gold discipline, [GAPS §10](https://github.com/gasyoun/SanskritLexicography/blob/master/GAPS.md) human-κ lane | single-annotator golds exist — **delta: unified eval-set discipline** |
| **Diachronic embeddings / laws of semantic change** — Hamilton, Leskovec & Jurafsky | [`P16-1141`](https://aclanthology.org/P16-1141/) · ACL 2016 | kosha per-period frequency vectors (E26, committed); appendix-6/7 (needs derivation, VisualDCS-owned) | DH2-H3 | per-period **counts** exist — **delta: embedding-space change framing** |
| **Unsupervised lexical semantic change eval protocol** — Schlechtweg et al., SemEval-2020 Task 1 | [`2020.semeval-1.1`](https://aclanthology.org/2020.semeval-1.1/) · SemEval 2020 | same | DH2-H3 graded-change protocol; DH2-H1 gold discipline | none — **new protocol import** |
| **Neural OCR post-hoc correction of historical corpora** | [`2021.tacl-1.29`](https://aclanthology.org/2021.tacl-1.29/) · TACL 2021 | etext-acquire lane: KEWA/PWG scans, the [SANSKRITLIBRARY_PDFS_RIGHTS_NOTE](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/SANSKRITLIBRARY_PDFS_RIGHTS_NOTE_26-09-2026.md) corpus (needs acquisition) | post-OCR quality pass over newly acquired scans | vision-OCR lanes exist as skills — **delta: measured post-correction step** |
| **LLM-as-judge with form-based scoring** — Liu et al., "G-Eval" | [`2023.emnlp-main.153`](https://aclanthology.org/2023.emnlp-main.153/) · EMNLP 2023 | pwg_ru independent-judge lanes ([JUDGE_POLICY](https://github.com/gasyoun/SanskritLexicography/blob/master/docs_site/wiki/research/JUDGE_POLICY.md)) | judge-protocol comparison + auto-coherence scoring | judge policy exists in-repo — **delta: published protocol to calibrate against** |
| *reused* **Data Statements** — Bender & Friedman | [`Q18-1041`](https://aclanthology.org/Q18-1041/) · TACL 2018 | witness-independence disclosure layer (E47) | DH2-H1 readout as a data statement | the TM datasheet pattern — **delta: witness provenance as the stated limitation** |
| *reused* **VecMap** — Artetxe, Labaka & Agirre | [`P18-1073`](https://aclanthology.org/P18-1073/) · ACL 2018 | BHS recovery ranking eval | DH2-H4 P@k/MRR protocol | none in the BHS lane |
| *reused* **Sanskrit word segmentation** — Hellwig & Nehrdich | [`D18-1295`](https://aclanthology.org/D18-1295/) · EMNLP 2018 | boundary note: corpus-side segmentation | boundary → VisualDCS | consumed via kosha, never re-derived |

**What to adopt first and why.** The **2024.iscls-1.1 + 2020.emnlp-main.585 pair** — both map onto feeds already committed in `data/` (DH2-H5, DH2-H6 need zero acquisition and both land as FINDINGS rows); **2020.semeval-1.1** supplies the gold/graded-change protocol that DH2-H1 and DH2-H3 borrow wholesale; **2021.tacl-1.29** matters only when the next OCR pack is acquired (gate it into the etext-acquire runbook then, not now); **2023.emnlp-main.153** is the cheapest external calibration target for the judge lanes at Wave-2 time. Everything else is protocol citation, not adoption work.

### Venue note (updated 16-12-2026, supersedes H265 §1 timing)

LaTeCH-CLfL 2027 (now "SIGHUM 2027 Workshop") at EACL 2027, Athens, 9–14 Mar 2027 — submission deadline **15 Dec 2026, 23:59 AoE, passed** ([2nd CFP](https://list.elra.info/mailman3/hyperkitty/list/corpora@list.elra.info/message/RPTJNICPXFL7NFUHMZAPBSRJD6TWCJPB); notification 20-01-2027, camera-ready 29-01-2027). Nearest next targets: **NLP4DH 2027** (annual at ACL-family venues; 2026 deadline was 13 Mar), **ALP 2027** (watch for CFP), flagship **20th WSC Dec 2027 IIT Bombay** ([2025.wsc-csdh](https://aclanthology.org/2025.wsc-csdh.0/) lineage), then ISCLS/WILDRE/LREC 2028. Venue *choice* remains a human ruling at scaffold time (see part 05).

---

_[Part 03 of 6 · Index](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/RESEARCH_AGENDA_SANSKRITLEXICOGRAPHY_16-12-2026/README.md) · [Part 04 — Sections + backlog](https://github.com/gasyoun/SanskritLexicography/blob/master/docs/RESEARCH_AGENDA_SANSKRITLEXICOGRAPHY_16-12-2026/04-sections-and-backlog.md)_

_Dr. Mārcis Gasūns_
