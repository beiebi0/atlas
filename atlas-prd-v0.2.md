# Product Requirements Document v0.2

**Product:** [Codename: Atlas] — final name TBD
**Tagline:** *See where you stand in history.*
**Author:** Longjun Tan
**Status:** Working draft — v0.3
**Last updated:** June 9, 2026

> **Changelog v0.1 → v0.2.** Added measurable success criteria and a North Star metric (§6); concrete personas (§4); a "Riskiest Assumptions" register that ties Phase 0 to falsifiable tests (§7); explicit prioritization rationale and an MVP cut line (§10); fixed the coverage-denominator problem with curated finite sets (§11.3); elevated entity resolution and a placard-OCR ingestion path to a first-class technical concern and risk (§9, §15). Reframed Open Questions as Open Decisions with owners and timing (§19).
>
> **Changelog v0.2 → v0.3.** Grounded the core learning claim in established cognitive science (§5.3, "Why This Works"), mapping six replicated memory/learning effects onto specific features; sharpened the problem statement around the episodic-vs-semantic gap travelers experience (§2). Positions Atlas explicitly as an effective learning instrument whose value does not depend on revenue scale.
>
> **Changelog v0.3 → v0.4.** Added §22, "Extension — In-Museum Hunts (Atlas Live)": a post-v1 monetization extension (not a separate product) that converts an engaged user's acquired taste for historical learning into an in-situ, mystery-hunt purchase on their next museum visit. Documents the synthesis→hunt→corpus virtuous loop, its sidestep of the A1 long-tail-identification risk, the B2C-base vs. B2B-white-label routes, and the trigger-timing and coverage risks specific to the extension.

---

## 1. TL;DR

A personal world-history atlas that fuses a user's travel-photo library with global historical knowledge. By mapping the museums, monuments, and cultural sites a user has photographed onto an interactive, multi-civilizational timeline — anchored to a cognitive frame they already know (e.g., Chinese dynasties, Japanese eras, U.S. history) — Atlas turns a passive photo library into an active tool for learning world history.

Two layers:

- **Base layer** — an interactive world-history chart with standalone value (no user input required). Solves cold start.
- **Personal layer** — the user's photo corpus mapped onto that chart, surfacing what they have personally witnessed across civilizations. This is the lock-in.

**Core promise:** *"You've been more places in history than you think."*

**One-sentence bet:** if we can reliably resolve a traveler's photos to historical entities and place them on a shared timeline, the cross-civilizational "contemporaries" moment is a strong enough hook to drive retention and word of mouth.

---

## 2. Problem

People who travel and visit cultural sites accumulate thousands of photos carrying rich latent information — artworks, monuments, dates, locations, context. These photos stay disconnected, surfacing only as chronological scrolls or shallow "Memories" montages.

Existing tools cluster into three buckets, none of which solve synthesis:

- **Photo organizers** (Apple Photos, Google Photos, Excire) — store and search, no synthesis.
- **AI artwork identifiers** (ArtScan, MuseumAI, ArtworkID) — point solutions; one object at a time.
- **Travel-timeline apps** (Polarsteps, Globetrotter) — map-based, geography-first, no historical depth.

Separately, world-history education is anchored to single cultural lenses (Western canon in English-language education, Sinocentric in Chinese, etc.), making cross-civilizational understanding hard. Someone who has stood at the Pantheon, Hagia Sophia, and the Great Wall has personally witnessed three civilizational peaks — but rarely sees the connections.

The deeper observation: **travelers have already seen far more history than they realize, but it never becomes knowledge.** Standing in a place creates a vivid personal memory of *the moment*; it rarely consolidates into understanding of *what the place means* or *what else was happening in the world at the time*. The raw material is already in their pocket. What's missing is the connective tissue that turns having-been-there into historical understanding — and that is a problem with a well-understood solution in cognitive science (§5.3).

**The gap:** cross-corpus historical synthesis with configurable cultural anchoring.

**Why now:** on-device vision models are now good and cheap enough to identify cultural objects locally; public knowledge graphs (Wikidata, museum open APIs) are mature; and LLMs can synthesize narrative over retrieved facts without owning the facts. The same product was impractical (cost, privacy, accuracy) three years ago.

> **Evidence vs. assumption.** The *behavior* (travelers accumulate large cultural-photo libraries) is well established. The *demand* (people will actively use a tool to historically synthesize those photos) is currently a hypothesis. See §7 for how Phase 0 tests it before any app is built.

---

## 3. Goals & Non-Goals

**Goals (what success looks like for v1)**

- Deliver a reliable, repeatable "wow" moment — a user sees cross-civilizational contemporaries from their own photos within their first session.
- Build standalone base-layer value so the product is useful on day one with zero personal photos.
- Establish corpus lock-in that compounds: the longer someone uses it, the more it's worth.

**Non-Goals (explicitly out for v1)** — see §8 for full scope. Deep-time/geological history, Android, native Google Photos sync, social/sharing, AR live scanning, and trip planning are all deferred.

---

## 4. Target Users & Personas

**Primary persona — "The Witness" (Mei, 34).** Software professional, has visited 20+ countries, ~8,000 photos, many of museums and monuments. Photographs wall labels out of habit. Curious about history but has no system to connect what she's seen. Apple ecosystem. *Job-to-be-done:* "Help me make sense of everywhere I've already been, and feel the connections between them."

**Secondary persona — "The Student" (Arjun, 19).** History undergraduate, modest personal photo corpus. Wants an interactive, multi-anchor study tool. *Job-to-be-done:* "Help me see what was happening simultaneously across the world, not just in one tradition." Served primarily by the base layer — validates that the base layer has independent value.

**Tertiary (v2+) — "The Educator."** Uses Atlas as a teaching aid. Not a v1 design target.

**Quantified primary segment (v1 fit):** 5+ countries visited, multiple cultural-site visits per year, iOS/Mac, high cultural curiosity.

---

## 5. Vision, Principles & Learning Rationale

### 5.1 Vision

Make every traveler the historian of their own journey.

By the end of v1, a user with 5,000+ travel photos can open the app and see their personal coverage of world history at a glance; tap any photo to instantly see cross-civilizational contemporaries they've also visited, the threads connecting it to the rest of their corpus, and context anchored to their chosen schema; and use all of it to plan deeper future travel.

### 5.2 Principles

1. **Synthesis over identification.** Everyone identifies single objects; we synthesize across the whole corpus. This is the moat.
2. **Anchor to the familiar.** New facts stick when attached to a schema the user already knows. The cognitive anchor is user-selectable, not locked to one culture.
3. **KG-first, LLM second.** Facts come from structured sources; the LLM only narrates over retrieved facts. It never invents dates, places, or attributions.
4. **Privacy by architecture.** Photos stay on device; processing is local-first.
5. **No engagement anti-patterns.** No streak guilt, no leaderboards, no forced social, no notification anxiety. Earn time, don't capture it.
6. **Compound value over time.** Corpus accumulates, threads densify, coverage expands. This is the retention engine.

### 5.3 Why This Works — The Learning Science

Atlas's primary value is as a learning instrument. Its learning effects are grounded in established, replicated findings in cognitive psychology, each mapped to a specific design decision below.

**The root problem is episodic vs. semantic memory.** A traveler who stood in Hagia Sophia holds a vivid *episodic* memory — the place, the light, the moment — but usually never consolidates it into *semantic* knowledge: when it was built, what it meant, what else was happening in the world. The two memory systems are distinct but interdependent, and lived experience becomes durable understanding only when episodic traces are connected to a broader factual structure — the intermediate layer researchers call "personal semantics." Travelers accumulate enormous episodic wealth that never converts into historical understanding. **Atlas is the bridge that performs that conversion.** This is the literal mechanism behind "you've been more places in history than you think."

Stacked on top of that core, six well-replicated effects each reinforce a specific feature:

- **Anchor to the familiar → Ausubel's meaningful learning.** "The most important single factor influencing learning is what the learner already knows." New facts stick only when they attach to an existing schema. The user-selectable Anchor Schema and the base-layer timeline are, in Ausubel's exact terms, an *advance organizer* — a higher-level scaffold shown before the detail that activates prior knowledge and gives new material somewhere to attach. *(F2; Principle 2)*
- **"Your photos" → the self-reference effect.** Information encoded in relation to the self is remembered markedly better than the same information processed for meaning alone (Rogers, Kuiper & Kirker, 1977). Personalization is therefore not an engagement trick; it is a memory multiplier. The same fact lands harder attached to "the building you stood in" than to a textbook plate. *(Layer 2)*
- **"Where You Stood" → depth of processing + elaboration.** Memory durability tracks processing depth; connecting new material to existing knowledge ("elaborative encoding") builds stronger traces than shallow exposure (Craik & Lockhart, 1972). Passive photo-scrolling is shallow processing; surfacing contemporaries, threads, and anchor projections forces deep, elaborative connection. *(F4)*
- **The "Oh!" moment → the generation effect.** People remember information they generate themselves far better than information simply handed to them (Slamecka & Graf, 1978). Era Snapshot is designed so the user *discovers* the connection ("Hagia Sophia and the Yungang Grottoes — the same century?") rather than being told it. User corrections and Quests extend the same lever. *(F5, F8)*
- **"Connecting dots in your knowledge graph" → concept mapping.** Novak's concept maps (built directly on Ausubel) show that meaningful learning happens when concepts are assimilated into a connected structure rather than memorized in isolation, and that visualizing those links yields durable, transferable knowledge (Novak & Gowin, 1984). Atlas is, literally, a personal concept map of world history with the user's own experiences as nodes. *(Architecture, §9)*
- **Having physically been there → context-dependent memory.** Recall improves when the retrieval context matches the encoding context (Godden & Baddeley, 1975). The traveler encoded the memory *in situ*; the photo is a potent retrieval cue that reactivates that trace — an advantage no textbook has. *(Layer 2)*

**Theory → design, at a glance:**

| Learning principle | Source | Atlas design decision |
| :-- | :-- | :-- |
| Episodic → semantic consolidation | Tulving; systems-consolidation literature | The whole product: convert "I was there" into "I understand it" |
| Meaningful learning / advance organizers | Ausubel | Anchor Schema + base-layer timeline (F2) |
| Self-reference effect | Rogers, Kuiper & Kirker (1977) | Personal corpus overlay (Layer 2) |
| Levels of processing / elaboration | Craik & Lockhart (1972) | "Where You Stood" cross-references (F4) |
| Generation effect | Slamecka & Graf (1978) | Discovery-framed Era Snapshot, Quests (F5, F8) |
| Concept mapping | Novak & Gowin (1984) | Personal historical knowledge graph (§9) |
| Context-dependent memory | Godden & Baddeley (1975) | Photo-as-retrieval-cue for in-situ memories (Layer 2) |

**Net:** Atlas layers six independent, decades-validated learning effects, each carried by a specific feature, on top of a clear cognitive job — turning a traveler's latent episodic experience into connected historical knowledge.

*Key references: Ausubel, D. P. (1968), Educational Psychology: A Cognitive View; Craik, F. I. M. & Lockhart, R. S. (1972), "Levels of Processing," J. Verbal Learning & Verbal Behavior; Rogers, T. B., Kuiper, N. A. & Kirker, W. S. (1977), "Self-reference and the encoding of personal information," J. Personality & Social Psychology; Slamecka, N. J. & Graf, P. (1978), "The Generation Effect," J. Experimental Psychology: Human Learning & Memory; Godden, D. & Baddeley, A. (1975), context-dependent memory (land/underwater); Novak, J. D. & Gowin, D. B. (1984), Learning How to Learn.*

---

## 6. Success Metrics

Phase 0 targets are deliberately founder-scale; Phase 1+ targets are hypotheses to validate.

**North Star metric:** *Weekly Witnessed Connections* — the number of cross-civilizational or cross-corpus connections a user actively views per active week. It captures the core value (synthesis), rises with both corpus size and engagement, and is hard to game with vanity actions.

**Activation (defined):** a new user reaches **First Witnessed Connection** — they see at least one valid cross-civilizational contemporary drawn from their own photos — within their first session. Target (Phase 1 beta): **≥60% of users who grant photo access activate in session one.**

**Supporting metrics**

| Metric | Definition | Phase 0 (founder) | Phase 1 (beta) target |
| :-- | :-- | :-- | :-- |
| Identification hit-rate — famous | % of well-known objects correctly resolved to a KG entity | Measure baseline | ≥90% |
| Identification hit-rate — long tail | % of lesser-known objects correctly resolved | Measure baseline (the make-or-break number) | ≥55% |
| Time-to-first-wow | Minutes from photo grant to First Witnessed Connection | < 5 min on founder corpus | < 5 min |
| Correction rate | % of surfaced facts the user overrides | Track | < 10% (trust proxy) |
| 30-day retention | % active 30 days after activation | n/a | ≥35% |

> **Why long-tail hit-rate is the metric that matters.** Famous objects are easy and rare in a real corpus; the bulk of any traveler's photos are mid- and minor-tier works. If the system performs at 90% on the famous 200 objects and 30% on everything else, the product feels broken despite a great demo. We will report hit-rate **split by object fame**, never as a single blended number.

---

## 7. Riskiest Assumptions (must be tested before scaling)

Phase 0 exists to attack the top three.

| # | Assumption | If false, then… | How Phase 0 tests it |
| :-- | :-- | :-- | :-- |
| A1 | We can resolve long-tail cultural photos to the right KG entity at usable accuracy | The wow moment is unreliable; product thesis fails | Run the pipeline on the founder's full corpus; measure split hit-rate (§6) |
| A2 | The cross-civilizational "contemporaries" output produces genuine delight | We have accuracy but no hook | Founder + 5 hand-picked travelers react to real output; count unprompted "wow"s |
| A3 | Facts can be grounded tightly enough to keep correction rate low | Trust erodes; education positioning collapses | Measure correction rate on founder corpus; audit every surfaced date/attribution to source |
| A4 | The base layer is independently valuable (cold-start insurance) | New users with thin corpora churn immediately | Test base layer alone with "The Student" persona; does it hold attention with zero photos? |
| A5 | The placard-OCR path materially lifts long-tail accuracy | We over-invest in pure VLM identification | A/B identification with vs. without label OCR on founder corpus |

---

## 8. Scope

**In scope (v1)**

iOS native app (Mac later); PhotoKit local photo access; VLM + label-OCR identification of artworks, monuments, and sites; the base-layer multi-civilizational timeline; multi-anchor schema support (auto-detected default + user-configurable); the "Where You Stood" hero feature; Era Snapshot; Personal Coverage (against curated sets, see §11.3); thematic Threads; artist/artwork contemporaries within the corpus.

**Out of scope (v1)**

Natural/geological/deep-time history (v2); Android (iOS-first given Apple's permissive PhotoKit); native Google Photos sync (use Takeout import); social/sharing/community (v3); AR / in-museum live scanning; trip planning / itineraries; price intelligence / lifestyle analytics (separate product or later feature).

---

## 9. Architecture: Two-Layer Model

**Layer 1 — Base World-History KG (universal).** Sourced from Wikidata, museum open APIs (Met, Rijksmuseum, Smithsonian, Europeana), and curated art-history overlays. An interactive, scrollable, zoomable timeline (~4000 BCE → present) with multiple civilizational columns in parallel (Mediterranean, East Asia, Middle East, South Asia, Sub-Saharan Africa, Americas, Pacific). The user's chosen anchor schema is overlaid as a visual reference. **Has standalone value without user photos** — this is the cold-start solution.

**Layer 2 — Personal Corpus Overlay (user-specific).** PhotoKit access → app reads metadata + thumbnails locally → photos are mapped to KG entities via the identification pipeline (below) → the base layer is personalized with what the user has actually witnessed. The accumulated mappings are the lock-in: years of personal corpus enrichment cannot be migrated to a competitor.

**Identification pipeline (the technical crux).** Resolving a photo to a KG entity is the single hardest engineering problem and the biggest driver of perceived quality. The pipeline is a ranked cascade, cheapest and most reliable first:

1. **Label / placard OCR** — most museum photos include a wall label with title, artist, date, and accession number. OCR over the label (in the same photo or an adjacent one) is far more reliable than visually identifying the artwork, and is often a direct key into a museum API. *Highest-leverage path; tested as assumption A5.*
2. **EXIF + GPS geofencing** — narrows the candidate set to a specific museum or site.
3. **On-device VLM visual identification** — for objects without a legible label.
4. **Cross-reference + rank against the KG** — candidates scored against geofence, period plausibility, and source agreement.
5. **Selective cloud VLM** — only when on-device confidence is low; batched, opt-in.

Each step narrows candidates and raises confidence; uncertain results are surfaced as such, never as fact (§14).

**Proven-pattern analogy**

| Product | Base layer | Personal layer |
| :-- | :-- | :-- |
| Goodreads | Global book database | My shelves |
| Letterboxd | Global film database | My watched + ratings |
| Strava | Routes + segments | My activities |
| **Atlas** | **Global history KG** | **My personally witnessed civilizations** |

---

## 10. Prioritization & MVP

**Framework.** Features scored on *value to the core wow moment* × *effort*, with everything that doesn't directly serve the first Witnessed Connection pushed out of the MVP.

| Feature | Serves core wow? | Effort | v1 priority |
| :-- | :-- | :-- | :-- |
| F1 Photo ingestion & identification | Foundational | High | **Must** |
| F4 Where You Stood (hero) | Direct | Medium | **Must** |
| F5 Era Snapshot | Direct | Medium | **Must** |
| F2 Base layer | Cold-start + context | High | **Must** |
| F3 Coverage map | Indirect | Medium | Should |
| F6 Threads | Indirect | Medium | Should |
| F7 Artist/object retrospective | Delight, not core | Medium | Could |
| F8 Quests | Engagement layer | Medium | Could (v2) |

**MVP cut line (Phase 0 + early Phase 1) does exactly one job:** ingest the founder's photos and deliver **F4 "Where You Stood" + F5 "Era Snapshot"** — the cross-civilizational contemporaries moment — grounded by a minimal slice of F2. Everything else is supporting cast and explicitly deferred until that moment is proven delightful and accurate. If F4/F5 don't produce reliable "wow" on a real corpus, no other feature matters.

---

## 11. Core Features

### F1 — Photo Ingestion & Identification
PhotoKit access; local read of metadata + thumbnails. VLM classifies each photo (artwork / architecture / scene / menu / document / person / other). For cultural content, the pipeline (§9) extracts artist, title, period, location, and primary civilization. Confidence scores attached; low-confidence matches flagged for user confirmation.

### F2 — Base Layer (Universal History Chart)
Default first-open view. Multi-column civilizational timeline, scrollable + zoomable. User's anchor schema overlaid (e.g., Chinese-dynasty bars in a sidebar). Tap any era for a deep dive. Standalone value for the Student persona.

### F3 — Personal Coverage
Visualizes how much of each **curated set** the user has photo-witnessed (see §11.3 for why "set," not "% of the KG"). Surfaces patterns ("Italian Renaissance: 18 of 25 canonical sites") and frames the remainder as discovery, not deficiency.

### F4 — "Where You Stood" (Hero)
Tap any photo → immersive view showing nested context (site → civilization → era → globally), cross-corpus contemporaries across civilizations, anchor projection ("when this was built, in your anchor…"), the threads this photo belongs to, and a suggested next exploration. **Primary entry point and the core magic moment.**

### F5 — Era Snapshot
Tap any year/era on the timeline → see the global state at that moment plus which of the user's photos fall within it. Engine of "Oh!" moments ("Hagia Sophia and the Yungang Grottoes — same century?").

### F6 — Threads (Thematic Lenses)
Curated threads at launch (Roman Empire, Silk Road, Greek Colonization, Renaissance, WWII, Reformation, Mongol Empire, Age of Discovery, …). Activate a thread → corpus filtered/organized along that narrative. System auto-suggests threads from the user's photo patterns.

### F7 — Artist & Object Retrospective
For frequently encountered artists: "Van Gogh in 12 photos across 6 museums." Reconstructs creation chronology from scattered viewings; traces influence chains (Pissarro → Cézanne → Picasso, with the user's coverage marked); recommends where to see missing pieces.

### F8 — Quests (Gamified Active Learning)
Curated learning paths ("Cradles of Civilization," "Greek Colonies," "Roman Provinces"). Tracks progress through corpus + future travel, framed as invitations, not completion pressure. Deferred to v2.

### 11.3 — Defining "Coverage" (design note)
"Coverage" must have a finite, meaningful denominator. The KG is effectively unbounded, so "% of all history witnessed" is always ~0% and feels demoralizing. Instead, coverage is computed against **curated finite sets** — e.g., "the 25 canonical Byzantine sites," "the Met's 50 must-see European paintings." This makes coverage legible and motivating, and it quietly couples F3 (Coverage) with F8 (Quests): a quest *is* a curated set with a narrative. Building the first ~10 curated sets is a v1 content task, not just an engineering one.

---

## 12. Hero User Journey — "Where You Stood"

Open app → see base layer (your world-history atlas) → browse photos or get a discovery card → tap a photo (e.g., Hagia Sophia) → *"You stood here. Here's where that puts you in history."*

The view then shows: nested context (Byzantine → 6th century → 537 CE); anchor projection ("the Sui Dynasty was unifying China at this time"); contemporaries from your corpus ("you've also seen the Ravenna mosaics — same era"); the threads this photo belongs to (Byzantine Empire / Christian art / Constantinople); and a suggested next exploration ("to complete your 6th-century picture: Sasanian Persia"). The user explores threads, discovers connections, and starts planning the next trip.

---

## 13. Data Model (sketch)

**Photo** — filepath, timestamp, gps, camera_metadata; identified_entities[] → Entity; thread_tags[]; user_corrections[]; **identification_confidence**, **identification_method** (label_ocr | geofence | vlm | cloud_vlm).

**Entity** (artwork | monument | site | document) — wikidata_id; creation_period (start_year, end_year, precision); primary_civilization; primary_thread[]; secondary_threads[]; canonical_image; source_attributions[]; KG relations (artist, school, influences, contemporaries).

**Era** — start_year, end_year; label (per anchor schema); parent_era; anchor_translations{} (e.g., {chinese: "唐朝", japanese: "…", us: "…"}).

**Civilization** — name; arc_periods[]; geographic_anchor; parent / successor civilizations.

**Thread** — name; time_range; geographic_scope; key_entities[]; description.

**CuratedSet** (new in v0.2) — name; member_entities[]; narrative; the denominator for Coverage and the backbone of Quests.

---

## 14. Technical Stack

- **Platform:** iOS native (Swift / SwiftUI) for v1; Mac later.
- **Photo access:** PhotoKit (PHPhotoLibrary) — full local library access with permission.
- **On-device ML:** Apple Vision (incl. text recognition for label OCR) + an open-source VLM (Moondream, Qwen-VL, InternVL) for first-pass identification — zero API cost, full privacy.
- **Cloud VLM (selective):** Claude Haiku / Gemini Flash for high-stakes low-confidence cases (~$0.001/image, batched, opt-in).
- **KG:** Wikidata SPARQL + curated overlays for art history and museum data.
- **Backend:** minimal; user data stays local. Backend handles only KG queries and optional cloud-VLM proxying.
- **LLM:** Claude Sonnet for narrative synthesis with strict KG grounding via tool use / structured output.
- **Storage:** enriched corpus lives locally, with optional encrypted iCloud backup.

---

## 15. Anti-Hallucination Architecture (critical)

LLM hallucination is the single highest product risk for an education product. The architecture is built around it: every factual claim (dates, attributions, locations, eras) comes from a structured KG, never LLM memory; the LLM's role is strictly synthesis over retrieved facts; every assertion is clickable to its Wikidata source; high-stakes claims are checked against ≥2 independent sources and conflicts flagged "uncertain"; any inference is user-correctable, and corrections improve future ranking; uncertain identifications show explicit confidence indicators, never bare fact. The **correction rate** metric (§6) is the live proxy for whether this is working.

---

## 16. Competitive Landscape

| Cluster | Examples | Their approach | Our differentiation |
| :-- | :-- | :-- | :-- |
| AI artwork identifiers | ArtScan, MuseumAI, ArtworkID | Snap → identify → done (per-photo) | Cross-corpus synthesis |
| AI photo organizers | Excire, Mylio, LifeCache | Search and organize | Historical synthesis, not just storage |
| Travel timelines | Polarsteps, Globetrotter | Map-based, geography-first | Chronological + civilizational, history-first |
| Static history visualizations | Histomap (1931), Wikipedia timelines | Single-anchor (mostly Western), non-interactive | Multi-anchor, interactive, personal |

**White space:** nobody does cross-corpus personal historical synthesis with configurable cultural anchoring. Existing apps treat each photo in isolation. That isolation is exactly what we break — and the accumulated personal mappings are what make it defensible.

---

## 17. Risks & Mitigations

| Risk | Severity | Mitigation |
| :-- | :-- | :-- |
| Long-tail entity resolution is unreliable | **High** | Label-OCR-first cascade (§9); geofencing; measure split hit-rate (§6); make it Phase 0's gating metric |
| LLM hallucination undermines trust | **High** | KG-first architecture; provenance UI; cross-source verification (§15) |
| Cold start (empty corpus) | **High** | Standalone base layer; first-30-photo wow design; assumption A4 |
| Coverage feels demoralizing (bad denominator) | **Medium** | Curated finite sets, not "% of the KG" (§11.3) |
| Apple/Google ship something similar | **Medium** | Speed + corpus lock-in + structural incumbent constraints (privacy focus, narrow scope) |
| Google Photos users underserved | **Medium** | Takeout import path; iOS-first positioning |
| "Just for travelers" misperception | **Medium** | Multi-anchor positioning; Student persona via base layer |
| Cultural sensitivity in narratives | **Medium** | KG-sourced facts; user-selectable anchor; surface multiple perspectives where contested |

---

## 18. Phased Roadmap

**Phase 0 — Personal Prototype (Jun–Aug 2026).** Build for one user (the founder). Validate assumptions A1–A5: identification accuracy on a real corpus (split by fame), synthesis delight, KG-join feasibility, time-to-first-wow, and the placard-OCR lift. **Deliverable:** a working Python pipeline on the founder's photos + one published blog post documenting the build. *(Doubles as an AI-engineering portfolio artifact.)*

**Phase 1 — Closed Beta (Sep–Dec 2026).** Native iOS app; ~100 invited travelers + history enthusiasts; features F1, F2, F4, F5. **Measure:** activation rate (≥60% target) and 30-day retention.

**Phase 2 — Public Beta (Q1–Q2 2027).** Open access (waitlist); add F3, F6; content marketing via founder blog + social.

**Phase 3 — V1 Launch (Q3 2027).** Full feature set incl. F7, F8; pricing launched (freemium TBD — base layer free, personal layer subscription likely).

**Phase 4 — Expansion (2028).** Mac app; deep-time/geological dimension; multi-user (compare with friends/family corpus); educational-market exploration.

---

## 19. Open Decisions


| # | Decision | Tentative lean | Decide by |
| :-- | :-- | :-- | :-- |
| D1 | Pricing model | Freemium: base free, personal-layer subscription | After Phase 1 usage data |
| D2 | Storage: device-only vs. optional encrypted cloud backup | Device-first + opt-in encrypted iCloud backup | Phase 1 design |
| D3 | User-contributed KG corrections fed to a shared graph | Defer; local-only corrections in v1 | v2 |
| D4 | Launch anchor schemas | Chinese + U.S. + English-default at launch; more later | Phase 1 scoping |
| D5 | Minimum-friction onboarding to first wow | TBD — likely "scan most recent 200 photos first" | Phase 0 finding |
| D6 | Educational-market timing | Not v1; revisit Phase 4 | Phase 4 |
| D7 | Solo vs. founding team | Solo through Phase 0; reassess for Phase 1 | End of Phase 0 |

---

## 22. Extension — In-Museum Hunts ("Atlas Live")

**Status:** Concept. Post-v1 monetization extension — *not* a separate product.

**Thesis.** An engaged Atlas user has already acquired a taste for learning history through their own travels; that taste is the pre-qualification. On their *next* museum visit, a mystery-hunt-style guided experience — covering the museum's highlights, priced at or below that museum's audio guide — converts the latent appetite into a purchase. The hunt is the in-situ, real-time expression of the same learning thesis Atlas delivers at home. Atlas is the top of funnel; the hunt is the monetizable extension.

### 22.1 Why it fits (not a pivot)

- **Same learning science.** A hunt is the *generation effect* (§5.3) made physical: the visitor *discovers* a connection rather than being told it. Quests (F8) are the at-home version of this; the hunt is the in-museum version.
- **Same content backbone.** A hunt is a **CuratedSet** (§13) with a narrative path and clues — the exact structure already defined for Coverage (F3) and Quests (F8). No new core data model is required.
- **Warm audience.** Cold-selling an in-museum experience to a tourist is hard; upselling it to someone who already values Atlas's learning payoff is not. The engaged base is what makes the per-museum cold-start tractable.

### 22.2 The virtuous loop (core insight)

Atlas synthesis builds the taste → the user buys/plays an in-museum hunt on the next visit → the hunt is authored against KG entities, so **every photo taken during it resolves to the correct entity at high confidence** → that pre-labeled corpus flows back into Atlas → richer synthesis → more taste.

The hunt is therefore simultaneously **(a) a revenue line** and **(b) a corpus-acquisition engine**. Critically, because hunt content is pre-mapped to KG entities, hunt photos **sidestep the long-tail identification problem (A1 — the PRD's highest risk) entirely**: they arrive already labeled. The extension thus de-risks the core product rather than diluting it.

### 22.3 Monetization

- **Price anchor:** at or below the museum's audio guide (~$5–8 reference), positioned as a *substitute*, not an add-on.
- **Two routes:** **B2C direct** (sell hunts in-app to the engaged base) and **B2B white-label** (the museum offers it; their education / youth-engagement budget funds it). The engaged-base funnel makes B2C viable here in a way it is not for a cold standalone app.
- **Strongest single angle (both routes):** kids and school groups. Museum education departments are measured on youth engagement and field trips — that is the line item that funds a B2B deal and the use case that drives B2C family purchases.

### 22.4 Risks specific to this extension

| Risk | Severity | Mitigation |
| :-- | :-- | :-- |
| **Trigger timing** — the buy moment ("about to visit museum X") is intermittent, and trip planning is a current non-goal (§8) | **High** | A lightweight "museums near you / on your upcoming trip" surface — short of full itinerary planning — to fire the upsell at the right moment |
| **Coverage** — the upsell only fires if a hunt exists for the *exact* museum being visited; hand-authoring makes coverage thin and the trigger rarely fires | **High** | Semi-generate hunts from open museum collection APIs (Met, Rijksmuseum, Smithsonian — §9) with human-in-the-loop curation; seed the top ~25 most-visited museums that expose APIs first |
| **Quality bar** — a boring or inaccurate generated hunt damages the core brand's learning credibility | **Medium** | Human curation non-negotiable at launch; same anti-hallucination / KG-grounding discipline as §15 |

### 22.5 Sequencing

Post-v1. Atlas must first prove the at-home synthesis wow and build an engaged base (Phases 0–2). The hunt extension slots into **Phase 4** as a monetization expansion — but the KG and CuratedSet infrastructure it depends on is already being built in v1, so the marginal cost to launch it is content and a trigger surface, not new core architecture.

---

## 20. Appendix — Positioning

**Primary:** *"See where you stand in history."*
**Sub:** *"Your travels, on the timeline of the world."*
**Marketing:** *"You've been more places in history than you think."*
**Chinese:** *"你走过的，都站在历史里。"*

| We are NOT | We ARE |
| :-- | :-- |
| An AI museum companion | A personal world-history atlas |
| A photo identifier | A cross-corpus synthesis engine |
| A travel check-in app | A civilization-witnessing record |
| Shallow collection mechanics | A progressive personal learning map |

---

## 21. Appendix — Key Concepts

- **Anchor Schema** — the user's chosen historical framework for contextualizing the global timeline (Chinese dynasties, Japanese eras, U.S. milestones, …).
- **Civilizational Arc** — a single civilization tracked across centuries (Roman, Byzantine, Han, Tang, Mughal, Ottoman, …).
- **Contemporaries** — other photos in the corpus temporally adjacent to a given one, especially across civilizations.
- **Thread** — a thematic narrative spanning geography and time (Silk Road, WWII, Renaissance, …).
- **Curated Set** — a finite, named collection of entities used as the denominator for Coverage and the backbone of Quests.
- **Coverage** — the share of a curated set the user has personally witnessed via photos.
- **Where You Stood** — the hero feature: photo-initiated cross-civilizational exploration of a moment.
- **First Witnessed Connection** — the activation event: a user's first valid cross-civilizational contemporary surfaced from their own corpus.

---

*End of v0.2. A working draft, not a frozen spec.*
