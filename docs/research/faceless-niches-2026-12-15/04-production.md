# 04 - Production cost and feasibility on a free stack (as of 15 Dec 2026)

Setup assumed: Windows laptop, NVIDIA GPU with 6-8 GB VRAM, 16-32 GB system RAM, India-based solo creator, no paid services.
Existing stack: Kokoro TTS, faster-whisper, FFmpeg, MoviePy 2, pycaps, HyperFrames, Pexels/Pixabay APIs, Gemini Flash free + Groq free.

Labels:
- VERIFIED = read on the official license / terms / repo page (URL given), via search excerpts dated Oct-Dec 2026.
- SECONDARY = consistent across several dated third-party write-ups (Oct-Dec 2026), not read on the official page.
- UNVERIFIED = single source, my estimate, or from general knowledge not re-checked this session.

Not legal advice. Re-read each license before shipping; licenses changed often in 2026.

---

## 0. Two policy constraints that shape every format

1. YouTube "inauthentic content" (renamed from "repetitious content" 15 Jul 2025; clarified 16 Jul 2026). Not monetizable: "Image slideshows, templated storylines, or scrolling text with minimal or no narrative, commentary, or educational value" and "AI-generated content made with generic or unoriginal templates giving the impression of mass production without adding the creator's original, authentic insights or perspective". July 2026 clarification adds a bucket for AI personas discussing finance/health/legal topics, and "off-putting" distress-bait content. Spam policy also bans "automated or synthetic mass-production". VERIFIED: https://support.google.com/youtube/answer/2801973 (Spam policy), https://support.google.com/youtube/blog/356734251 (July 2025 note); TechCrunch 20 Jul 2026 for the July 2026 clarification (SECONDARY).
   - Implication: the bottleneck is not render time but per-video originality (research, scripting, unique visuals). Production estimates below include human review time for that reason.
2. AI disclosure. Realistic AI scenes, altered footage of real events/places, and AI music that is the focus must be disclosed in Studio. Since May 2026 YouTube auto-detects photorealistic AI and labels it; for photoreal content the label sits under the player. Disclosure alone does not affect monetization. VERIFIED: https://blog.youtube/news-and-events/improving-ai-labels-viewers-creators (27 May 2026); help page answer/14328491 (SECONDARY via several Dec 2026 write-ups).
   - Implication: AI-video "reconstructions" of real disasters/crimes require the label and carry the "alters footage of a real event" risk; prefer diagrammatic/animated reconstructions (no label needed for clearly unrealistic/animated content).

---

## 1. Free visual sources and licenses (monetized YouTube)

| Source | License / rule | Commercial YouTube OK? | Credit | Status |
|---|---|---|---|---|
| Pexels | Pexels License: free, commercial, modify. No standalone resale, no showing identifiable people in a bad light (incl. criminal activity, illness), no implied endorsement. API/ToS bans scraping for ML datasets. | Yes | Not required | VERIFIED https://www.pexels.com/license/ , help article 13 Dec 2026. Note: "bad light" rule matters for true crime/horror - don't use identifiable stock people as criminals/victims. One source (vidgenn, Nov 2026) says new Pexels API keys were paused - UNVERIFIED. |
| Pixabay (video/images) | Pixabay Content License (terms updated 20 Oct 2026). No standalone redistribution; brands/logos not for commercial goods. API: 100 req/60 s, results must be cached 24 h, no permanent hotlinking, no systematic mass downloads. | Yes | Not required | VERIFIED https://pixabay.com/service/terms , https://pixabay.com/api/docs |
| Mixkit (Envato) | Two licenses per clip: "Stock Video Free License" (commercial incl. YouTube) vs "Restricted License" (personal social only). Terms ban scripted/bot mass downloads. | Only Free-License clips | No | VERIFIED https://mixkit.co/license/ , https://mixkit.co/terms/ - code must check the license per clip; manual download only. |
| Coverr | Free, irrevocable, commercial (license updated 4 Nov 2026). Must not register/claim clips via Content ID; no bulk downloading via API; some clips are AI-generated (flag `is_ai_generated`). | Yes | No | VERIFIED https://coverr.co/license |
| NASA | "Generally not subject to copyright in the United States." No NASA insignia/logos, no implied endorsement; identifiable persons may need consent for commercial use; some hosted items are third-party. Acknowledge NASA. | Yes (editorial/informational) | Requested | VERIFIED https://www.nasa.gov/nasa-brand-center/images-and-media (updated Oct 2026) |
| ESA | Default ESA website media: educational/editorial/informational only; "shall not be used for a commercial purpose, such as ... entertainment". Only items expressly marked CC BY-SA 3.0 IGO are open (credit + license link + note changes + ShareAlike). | Only CC BY-SA IGO items; default items = risky | Required | VERIFIED https://www.esa.int/ESA_Multimedia/Terms_and_Conditions , https://open.esa.int/image-usage-creative-commons . Note: the esa.int terms page labels the CC licence "CC-BY-SA-NC-3.0-IGO" while open.esa.int says CC BY-SA 3.0 IGO - inconsistent; treat ESA as low-priority for monetized videos. |
| ESO | CC BY 4.0 for images, videos, music unless noted. Credit must be "clear and visible", unaltered wording. No implied endorsement; identifiable persons not for commercial use; must state if AI modified the content. | Yes | Required, visible on screen | VERIFIED https://www.eso.org/public/copyright/ - excellent free space footage + music. |
| Wikimedia Commons | Per-file license (PD, CC0, CC BY, CC BY-SA). Credit the author (not the uploader), license name + link. BY-SA share-alike scope for whole video is debated. | Yes, per file | For CC BY/BY-SA | SECONDARY (Commons reuse page quoted in several Nov 2026 guides) |
| Library of Congress | LoC "generally do[es] not own the rights"; check each item's Rights & Access. "Free to Use and Reuse" sets incl. PD National Film Registry films. | Per item | Good practice | SECONDARY |
| US National Archives / US gov works (incl. NOAA, USGS, NTSB, FAA) | Federal works not copyrightable in the US (17 USC 105); NARA's own works offered CC0; donated material may be restricted; status may differ outside US. | Generally yes | Good practice | SECONDARY (law) / NOAA specifically UNVERIFIED this session |
| Internet Archive / Prelinger | IA grants no rights itself; per-item. Prelinger: "Many ... are in the public domain. Some are. Many are not." Use only films carrying the CC Public Domain Dedication/Mark; derivative works yours to sell. Mute and re-score (PD films can contain copyrighted music). | Only PD-marked films | Requested, not required | VERIFIED https://help.archive.org/help/prelinger-archive/ , http://www.prelinger.com/prelarch.html |
| Smithsonian Open Access | CC0 items: commercial use, no attribution/permission; non-CC0 items need written permission. Third-party rights (trademark, publicity) still apply. | Yes (CC0 only) | No | VERIFIED https://www.si.edu/openaccess/faq |
| The Met Open Access | 406,000+ OA images of PD artworks, "for any purpose, including commercial". | Yes (OA icon only) | No | VERIFIED https://www.metmuseum.org/policies/frequently-asked-questions-image-and-data-resources |
| Natural Earth | Public domain; credit unnecessary. | Yes | No | VERIFIED https://www.naturalearthdata.com/about/terms-of-use/ |
| OpenStreetMap | ODbL. Produced works (rendered maps in video) need attribution "© OpenStreetMap" / "Map data from OpenStreetMap"; if the map is a major component, on-screen in a corner long enough to read PLUS credits/description with URL openstreetmap.org/copyright. | Yes | Required | VERIFIED https://osmfoundation.org/wiki/Licence/Attribution_Guidelines |
| Our World in Data | OWID's own charts/data CC BY 4.0; most underlying data is third-party with its own license - credit both OWID and the original provider. | Yes, with credit | Required | VERIFIED https://ourworldindata.org/faqs |
| World Bank | CC BY 4.0 default (+ arbitration clause); credit "The World Bank: Dataset name: Data source". Some datasets other licenses. | Yes | Required | VERIFIED https://datacatalog.worldbank.org/public-licenses |
| FRED | Three statuses: "Copyrighted: Pre-approval required" (non-commercial only without owner permission), "Copyrighted: Citation required", "Public Domain: Citation requested". Many market series (e.g., some indices) are pre-approval. | Only the latter two | Required ("Source: BLS via FRED") | VERIFIED https://fred.stlouisfed.org/legal/terms_of_use - code should read the copyright tag per series and reject pre-approval series. |
| Google Earth Studio | Attribution "Google Earth" + imagery providers must be visible on screen whenever shown (auto-watermarked). FAQ: "We currently do not offer a license to use Google Earth imagery for commercial applications." Permission guidelines allow attributed use broadly; monetized YouTube is a grey zone. Access by request form. | Grey (attributed use widely practiced; not a clear commercial license) | Required on-screen | VERIFIED https://www.google.com/earth/studio/faq , https://earth.google.com/studio/docs/attribution/ |
| Google Photorealistic 3D Tiles (via CesiumJS/API) | Map Tiles API policy only permits promotional videos <=30 s about your app. Not usable for documentary B-roll. Also needs billing account. | No | - | VERIFIED https://developers.google.com/maps/documentation/tile/policies |
| Cesium ion assets | Renderings/videos allowed; attribution must be visible (end credits OK); third-party data restrictions apply; ion "Cesium ion" logo requirement. Commercial use may need paid plan. | Check plan | Required | VERIFIED https://cesium.com/learn/ion/content-usage-and-attribution-guide |

Practical rule for the agent: store a `license.json` per asset (source URL, license, credit line, date, file hash). This is the evidence for Content ID disputes and the auto-generated description credits.

---

## 2. Code-made visuals

| Tool | License | Best for | Notes | Status |
|---|---|---|---|---|
| HyperFrames (HeyGen) | Apache 2.0; local rendering free, no per-render fees or commercial thresholds | Titles, lower thirds, kinetic text, data cards, map overlays (with GSAP/Three.js/Lottie inside) | Already in stack. v0.10.27 on 9 Dec 2026. Agent-friendly (plain HTML). | VERIFIED https://github.com/heygen-com/hyperframes , https://hyperframes.heygen.com/faq |
| Manim Community | MIT (outputs free, no attribution needed; avoid 3b1b Pi creatures) | Math/finance/science explainers, equations, graphs | v0.22.1 Oct 2026; Python, fits the app. | VERIFIED https://docs.manim.community/en/stable/ |
| Motion Canvas | MIT | Vector explainers synced to voice-over | Last release Dec 2024 - slow-moving. | SECONDARY |
| Revideo | MIT | Headless TS rendering | Team focused on Midrender; engine changes not all upstreamed; telemetry on by default (DISABLE_TELEMETRY=true). | SECONDARY |
| Remotion | Remotion License: free for individuals and orgs up to 3 people, commercial and automation allowed | React-based templated video | Free for this creator; must buy Company License at 4+ headcount. Not needed given HyperFrames. | VERIFIED https://github.com/remotion-dev/remotion/blob/main/LICENSE.md |
| matplotlib / Plotly / D3 | PSF-style / MIT / ISC | Bar-chart races, line races, animated comparisons | Render frames -> FFmpeg. D3 inside HyperFrames is the most polished route. | UNVERIFIED (well-known licenses, not re-checked) |
| geopandas + Natural Earth / OSM | BSD; data PD / ODbL | Choropleths, border changes, route maps | Render with matplotlib or export GeoJSON to D3/MapLibre in HyperFrames. | UNVERIFIED (licenses well-known) |
| pydeck / kepler.gl / deck.gl | Apache / MIT | 3D arcs (flight paths, trade flows), hexbin density | Base map tiles carry their own terms (avoid Google/Mapbox tiles; use OSM-derived or Natural Earth). | UNVERIFIED |
| CesiumJS | Apache 2.0 (library) | 3D globe flyovers, flight paths with terrain | Library free; content sources (ion terrain, Google 3D tiles) have restrictions above. Use with Natural Earth/NASA Blue Marble imagery for clean rights. | VERIFIED https://github.com/CesiumGS/cesium |
| three.js | MIT | Space scenes, orbits, simple 3D | Embeddable in HyperFrames. | UNVERIFIED |
| Blender (Python API) | GPL (outputs are yours) | Higher-end 3D, aircraft/ship reconstructions with free models | Steep; slower render on laptop GPU; CC0 models from Poly Haven etc. | UNVERIFIED |

Best tool per format:
- Map animations (geography, history borders, wars): HyperFrames + D3/MapLibre with Natural Earth (PD) shapes; CesiumJS globe for "zoom from space" shots with NASA imagery.
- Data-viz / bar races: Python (pandas) -> D3 in HyperFrames, or Plotly/matplotlib frames. Data from OWID/World Bank (CC BY), FRED public-domain series.
- Finance explainers: Manim (equations, compounding curves) + HyperFrames charts; FRED/World Bank data.
- Science/space: Manim + ESO (CC BY) + NASA footage + three.js orbits.
- History timelines: HyperFrames timeline templates + Met/Smithsonian CC0 art + Wikimedia + LoC/NARA.
- Flight-path / disaster reconstructions: CesiumJS or deck.gl arcs over Natural Earth; NTSB/FAA public docs; diagrammatic animation rather than photoreal AI (avoids "alters real event" disclosure issue).

---

## 3. Free local AI image/video on 6-8 GB VRAM (Dec 2026)

### Image models

| Model | License | Commercial | Fits 8 GB? | Speed (laptop-class) | Status |
|---|---|---|---|---|---|
| Z-Image Turbo (Tongyi-MAI, 6B) | Apache 2.0 (tag) | Yes | Yes with int8 (~6-9 GB), text encoder offloaded | ~8 s at 1152x896 on RTX 4060 (aggregated user data); ~28 s on RTX 5060 Laptop int8 | SECONDARY (license tag only per money-lab; speeds UNVERIFIED single sources) |
| FLUX.2 [klein] 4B | Apache 2.0 | Yes | Yes in fp8 (~4-7 GB); BFL says ~13 GB full | Sub-second to a few seconds on 40-series; ~1-1.3 min for edits on 4060 Laptop | VERIFIED https://bfl.ai/models/flux-2-klein (Apache 2.0) |
| FLUX.1 [schnell] (12B) | Apache 2.0 | Yes | Only quantized + offload (~10-15 GB) - slow on 8 GB | Tens of seconds | SECONDARY |
| FLUX.1 [dev], FLUX.2 [dev], FLUX.2 [klein] 9B | FLUX Non-Commercial | Avoid (model use for revenue counts as commercial) | - | - | SECONDARY (several Nov-Dec 2026 license tables) |
| FLUX 3 Image Klein (5.6B, Oct 2026) | FLUX Kommunity License: outputs commercial if org revenue < US$5M; output filtering + AI disclosure | Yes for this creator, with conditions | INT8 ~8 GB (BFL) | <9 s per 1 MP on RTX 4070 (BFL claim) | SECONDARY - read license before use |
| Qwen-Image / 2512 / Edit-2511 (20B) | Apache 2.0 | Yes | Only GGUF + heavy offload; 1-2 min per image on 4060 Laptop | ~1 min 55 s per edit (user data) | SECONDARY |
| Qwen-Image 2.1 (Sep 2026) | Qwen Research License | NO (research only) | - | - | SECONDARY (eurokommerz quotes license) |
| HiDream-I1 / O1 | MIT (I1's Llama 3.1 encoder has Llama terms) | Yes | O1 ~8-11 GB | slow | SECONDARY |
| SDXL (+ Lightning/DMD2 finetunes) | CreativeML OpenRAIL++-M (use restrictions) | Yes | Yes, 5.6 GB peak | ~16-19 s at 1024 px, 20-25 steps on 4060/4070 Laptop | SECONDARY (aipicks.jp measured 19 s on RTX 4070 Laptop) |
| SD 3.5 Medium/Large | Stability Community License: free < US$1M revenue, register | Yes for now | Medium yes | - | VERIFIED https://stability.ai/license |
| HunyuanImage 2.1/3.0 | Tencent Hunyuan Community (excludes EU/UK/S.Korea) | Yes in India | Too large | - | SECONDARY |

Pick: Z-Image Turbo (photoreal, text rendering) + FLUX.2 klein 4B (fast, editing/reference) as the Apache-licensed default pair. SDXL finetunes for stylised/cartoon (check each finetune's license on Civitai/HF).

### Video models

| Model | License | Commercial in India | 8 GB reality | Status |
|---|---|---|---|---|
| Wan 2.2 (TI2V-5B, T2V/I2V-A14B) | Apache 2.0; authors claim no rights over output | Yes | 5B GGUF Q6 Turbo 4-step: ~2 min 45 s - 4 min 40 s per 5 s 1280x704 clip (RTX 2080S 8 GB, 32 GB RAM); 5B Q8 14-step: ~10 min 20 s. 14B Rapid 4-step distill with --lowvram: 111 s for 33 frames 480x480 on RTX 4060 8 GB. Aggregated: Wan 2.2 14B I2V 6 s at 544x736 ~7 min on RTX 4060 Laptop. | License VERIFIED via multiple reads of HF card (SECONDARY quotes); speeds SECONDARY (hamutetublog 8 Dec 2026, lilting.ch Mar 2026, simpligen aggregate) |
| LTX-2 / 2.3 / 2.5 (Lightricks) | Code Apache 2.0; weights LTX-2.x Community License: free for any purpose if entity revenue < US$10M; must keep watermark/provenance features; no competing products | Yes for this creator | LTX-2.5 GGUF Q2: ~9.5 min per 5 s with audio on 8 GB (uses ~all 32 GB RAM); aggregated RTX 4060 data claims ~2.5-4.5 min for I2V presets | VERIFIED https://ltx.io/model/license , https://github.com/Lightricks/LTX-2/blob/main/LICENSE-2_x ; speeds SECONDARY |
| HunyuanVideo / 1.5 | Tencent Hunyuan Community: not licensed in EU/UK/S.Korea; >100M MAU needs license; outputs may not train other models (1.5) | Licensed in India; but outputs viewed in EU/UK is an open question the license doesn't answer | 1.5 needs 14 GB with offload | SECONDARY (several Dec 2026 license reads) - avoid; Wan 2.2 is cleaner |
| MiniMax H3 (open weights) | Community license excludes US, EU, UK, S.Korea | Risky for a global YouTube audience | 14-28 min per clip on 4060 | SECONDARY - avoid |
| CogVideoX-5B | CogVideoX License (register; 1M visits/month cap) | Possible | ~5 GB with optimisations | SECONDARY - obsolete quality |
| Mochi 1, LongCat-Video, Kandinsky 6 | Apache / MIT | Yes | Mostly 24 GB+ | SECONDARY |

Realistic throughput on a 6-8 GB laptop (my estimate from the above, UNVERIFIED): 8-15 usable 5-second AI clips per hour (480p-720p, with 1-in-3 rejects), i.e. one minute of finished AI-video b-roll costs roughly 1-2.5 hours of GPU time. On 6 GB, halve it or drop to Wan 5B Q4 at 480p. AI video is therefore viable only as an accent (5-15 % of runtime), with the rest built from stills (Ken Burns via FFmpeg/HyperFrames), stock, and code-made motion graphics. Laptop thermals will throttle long batches - run overnight queues.

Image budget estimate (UNVERIFIED): Z-Image Turbo / FLUX.2 klein at 8-30 s per image => 100-300 images/hour. A 10-minute documentary needing 60-90 stills costs ~20-45 min of GPU time including rerolls.

### Character consistency options (local, free)
1. Reference-image editing (no training): FLUX.2 klein 4B edit (Apache), Qwen-Image-Edit-2511 (Apache, "improved character consistency", but 20B = 1-2 min/image on 8 GB), FLUX 3 Image Klein (up to 10 references; revenue-capped license). SECONDARY.
2. LoRA training on 8 GB: FLUX.2 klein base 4B LoRA trained on an RTX 4070 Laptop 8 GB in ~4 h (3000 steps) with ai-toolkit (MIT), cached text embeddings, quantized model. SECONDARY (alikhallad.com, Jul 2026). Best for a recurring mascot/narrator character (kids, "what if" series).
3. Workflow: fixed "cast sheet" reference on white background + first still per location reused as room reference + explicit negatives ("only these two people"). SECONDARY.
4. Kids animation consistency is still the hardest - prefer 2D rigged/vector characters (SVG + GSAP in HyperFrames, or Blender grease pencil) over diffusion video.

ComfyUI: GPL-3.0 app (outputs yours) - UNVERIFIED license re-check; it is the de-facto runner for all of the above. Run a separate install for video vs image. Use `--fast`, tiled VAE decode; 32 GB system RAM strongly recommended (several sources).

---

## 4. Free TTS for 10-20 minute narration

| Model | License | Commercial | VRAM / speed | Quality notes | Status |
|---|---|---|---|---|---|
| Kokoro-82M v1.0 | Apache 2.0 | Yes | CPU fine; ~4x real time on CPU (ONNX), 35-100x on RTX 4060 Ti | Best "free fixed-voice" narrator; tops open TTS leaderboard WER; no cloning, no emotion control; flat for horror/drama. Repo frozen since 2025. | VERIFIED license (HF card via multiple sources). Security note (UNVERIFIED, single source ma-no.org): Nov 2026 researchers showed they could take over Kokoro's HF account and alter weights - pin version and verify SHA-256. |
| Qwen3-TTS 0.6B / 1.7B | Apache 2.0 (code + weights) | Yes | 1.7B ~6 GB; ~4x real time on RTX 4090 with faster-qwen3-tts; slower on laptop | Voice design from text description, 3 s cloning, natural-language style control (whisper, tense, calm). 10 languages (no Hindi). Best pick for horror/true crime emotion. | VERIFIED https://github.com/QwenLM/Qwen3-TTS |
| VoxCPM2 (OpenBMB, 2B) | Apache 2.0 | Yes | ~8 GB VRAM; RTF ~0.3 on RTX 4090 (expect ~1x real time on 8 GB laptop) | 48 kHz, 30 languages, voice design + cloning; "best quality you can ship commercially" per several reviews. Documentary/sleep pick if it fits VRAM. | SECONDARY |
| Chatterbox (Resemble) | MIT | Yes, output watermarked (PerTh) | 0.5B | Retired Aug 2026, no maintenance. | VERIFIED https://github.com/resemble-ai/chatterbox |
| Dia / Dia2 (Nari Labs) | Apache 2.0 | Yes by license; README says research/educational use, forbids impersonation | 1.6B / 1-2B | Dialogue/podcast style, nonverbals; English only; inactive since Nov 2025. | VERIFIED https://github.com/nari-labs/dia |
| Orpheus 3B | Apache 2.0 (gated, Llama 3.2 base) | Yes (Llama terms footnote) | 3B, heavy for 8 GB | Expressive English; last commit Dec 2025. | SECONDARY |
| IndexTTS2 / 2.5 (bilibili) | bilibili Model Use License: royalty-free; license needed >100M MAU or RMB 1B revenue; outputs can't improve other AI models | Yes | - | Good emotion/duration control. | SECONDARY |
| Higgs Audio v2 / v3 (Boson) | v2: Boson community, commercial up to 100k annual users + credit line; v3: Research & Non-Commercial with a "creator grant" | v2 yes with credit; v3 risky | v3 4B | | VERIFIED (v3 license) https://github.com/boson-ai/higgs-audio ; v2 terms SECONDARY |
| VibeVoice (Microsoft) | MIT but card says research only; TTS code removed 5 Sep 2025; 1.5B playground disabled | Not recommended | - | Was the best long-form multi-speaker. | VERIFIED https://github.com/microsoft/VibeVoice |
| Kyutai TTS 1.6B / Pocket TTS | CC BY 4.0 (credit Kyutai) | Yes with credit | Pocket runs on 2 CPU cores ~6x RT | Clean, consent rules for cloning. | SECONDARY |
| F5-TTS | Code MIT, weights CC BY-NC 4.0 | NO | - | | VERIFIED https://github.com/SWivid/F5-TTS |
| XTTS-v2, Fish S2 Pro, OmniVoice, Breeze TTS 2 | Non-commercial | NO | | | SECONDARY |
| Fish Audio Drama 3 | Commercial < US$500k revenue + "Built with Fish Audio" | Conditional | 35B MoE - too big | | SECONDARY |

Ranking for 10-20 min narration on this laptop (my judgement, UNVERIFIED listening):
1. Documentary / history / finance / science: Kokoro (fast, consistent) -> upgrade to VoxCPM2 or Qwen3-TTS 1.7B for a distinctive channel voice.
2. Horror / true crime: Qwen3-TTS 1.7B VoiceDesign/CustomVoice with style instructions (slow, low, tense). Kokoro sounds too neutral.
3. Sleep / ambient: Kokoro slow-rate soft voices (af_* / bf_*), or Qwen3-TTS "calm whisper" design; post-process with FFmpeg (rate 0.9, gentle EQ, reverb).
4. Hindi/Indian-language channels: Kokoro has a Hindi voice set; one source suggests Maya2 (Apache, 11 Indian languages) - UNVERIFIED.

Pipeline must-haves (SECONDARY - claytonharbour.com, balazscsorba.com): sentence-chunking <=400 chars with 80 ms gaps; number/abbreviation normaliser; run faster-whisper on every TTS output to catch dropped sentences (already in stack - make it a QA gate, compare WER vs script).

---

## 5. Free music

| Source | Status for monetized YouTube | Status |
|---|---|---|
| YouTube Audio Library | Only source YouTube calls copyright-safe; "won't be claimed ... through Content ID"; some tracks CC BY need credit. Manual download in Studio only (no API). | VERIFIED https://support.google.com/youtube/answer/3376882 , answer/15577610 |
| Pixabay Music | License allows commercial use, no credit. But Pixabay itself says some contributors register tracks with Content ID, so legal use can still get claims. Claims are not strikes; dispute with Pixabay license certificate (issued only for Content-ID-registered tracks). Claims can divert revenue for 30 days during dispute. | VERIFIED https://pixabay.com/service/faq/ |
| Mixkit music | Stock Music Free License | VERIFIED exists (https://mixkit.co/license/); terms per item not read |
| ESO music | CC BY 4.0, visible credit | VERIFIED https://www.eso.org/public/copyright/ |
| ACE-Step 1.5 | MIT; songs 10 s-10 min, lyrics, 50+ languages; <4 GB VRAM (XL needs 12 GB+); README asks to check originality and disclose AI | Yes | SECONDARY (money-lab 11 Dec 2026); ACE-Step v1 Apache 2.0 VERIFIED https://github.com/ace-step/ACE-Step/blob/main/LICENSE |
| YuE, HeartMuLa-oss-3B | Apache 2.0 | Yes | SECONDARY |
| Stable Audio Open 1.0 / Small | Stability Community License: free < US$1M revenue, register; Small = 11 s clips (SFX, loops) | Yes for now | VERIFIED https://stability.ai/license |
| DiffRhythm | Apache code, but decoder under Stability Community License (< US$1M) | Yes for now | SECONDARY |
| MusicGen (all sizes) | Weights CC BY-NC 4.0 | NO | SECONDARY |

Safety notes: (a) AI music as the main focus of a video (e.g., sleep/ambient channel) needs YouTube AI disclosure (VERIFIED, see section 0). (b) Generated music has no Content ID registration so it won't be claimed, but also gives no Content ID protection - others can reupload. (c) Sleep/ambient channels built purely on generated loops are the textbook "repetitive/mass-produced" pattern - need varied, curated, long-form compositions and visual variety. (d) Recommended default: YouTube Audio Library for long-form beds; ACE-Step 1.5 (MIT) for unique themes/ambient; keep Pixabay as fallback with license certificate saved.

---

## 6. Free LLM scripting at volume (Dec 2026)

| Provider | Free limits | Status |
|---|---|---|
| Gemini API free tier | Google no longer publishes free-tier numbers; shown per project in AI Studio. Community readings (Sep-Oct 2026): Gemini 3.8/3.6 Flash = 5 RPM, 20 requests/day; 3.5/3.1 Flash-Lite = 15 RPM, 500 RPD, 250k input TPM. Gemini 2.5 Pro/Flash and Gemma 4 still listed free. Free-tier content is used to improve Google products; no Search grounding on free tier. Pro/Gemini 4 Carbon/Argon not free. Flash pricing doubles 1 Jan 2027 (one source). | Official structure VERIFIED (ai.google.dev pricing/rate-limits as quoted by several Dec 2026 trackers); numbers UNVERIFIED (community readings) |
| Groq free plan | gpt-oss-120b, gpt-oss-20b, Qwen3.8 27B: 30 RPM, 1,000 RPD, 8k TPM, 200k tokens/day each model. Whisper large-v3: 2,000 RPD, 28,800 audio-s/day. | SECONDARY (several trackers quoting console.groq.com/docs/rate-limits, 6-11 Dec 2026) |
| OpenRouter `:free` models | 20 RPM; 50 requests/day (1,000/day after a one-time US$10 credit purchase - not "free"). ~10-11 free models (Gemma 4 31B, Nemotron 3 Ultra...). Failed requests count; list changes without notice. | VERIFIED https://openrouter.ai/docs/api_reference/limits , https://openrouter.ai/pricing |
| Cloudflare Workers AI | 10,000 Neurons/day | SECONDARY |
| GitHub Models | Free tier retired 30 Jul 2026 | SECONDARY |
| Local on 8 GB (Ollama/llama.cpp) | Fits fully: Qwen3.5 9B Q4 (~6.6-6.9 GB, Apache 2.0), Qwen3 8B, Gemma 4 E4B. With 32 GB RAM offload: gpt-oss-20b MXFP4 (~44 tok/s on RTX 5070 Laptop 8 GB), Gemma 4 26B-A4B (~41 tok/s). Can't run local LLM while ComfyUI/TTS holds the GPU - schedule stages. | SECONDARY (kingy.ai 30 Nov 2026 measured; tecadmin, ai-fukugyo) |

Token budget sketch (UNVERIFIED estimate): a 15-min script is ~2,200 words (~3k tokens out). A research -> outline -> draft -> critique -> fact-check chain is ~8-12 calls and ~40-60k tokens. Groq's 200k tokens/day/model = ~3-4 long scripts/day per model (x3 models). Gemini Flash's 20 RPD is enough for ~2 videos/day; Flash-Lite 500 RPD for bulk tasks (titles, tags, chapter splits). Local gpt-oss-20b/Qwen3.5 9B covers overflow and drafting at zero quota. Volume is not the constraint for 1-2 videos/day.

Fact-checking approach for history/finance:
1. Retrieval-first: fetch primary sources before writing (Wikipedia REST API + its cited sources, Library of Congress / NARA catalogue APIs, World Bank / OWID / FRED APIs for numbers). Free tier Gemini has no Search grounding, so do retrieval in code.
2. Claim ledger: have the LLM output a JSON list of atomic claims (date, number, name) with source URL for each; reject any claim with no source.
3. Cross-model verification: verify each claim with a different model family (e.g., draft on Gemini, verify on Groq gpt-oss-120b) against the fetched source text only ("answer SUPPORTED/CONTRADICTED/NOT FOUND").
4. Numbers come from data APIs, never from the LLM; charts are generated from the same dataframe the script quotes.
5. Finance: no personalised advice, no AI persona posing as an expert (explicitly non-monetizable since July 2026); add "educational, not financial advice"; date-stamp all figures.
6. Human 10-15 min skim of the claim ledger per video (this is also your "original insight" evidence for YPP).

---

## 7. Format feasibility: production minutes per finished video and quality ceiling

Assumptions (all UNVERIFIED estimates built from the speeds above): pipeline already automated; "human" = review/fix minutes by the creator; "machine" = unattended laptop time (can run overnight). Quality ceiling 1-5 = best achievable with this free stack vs. top channels in the niche.

| Format | Typical length | Visual source mix | Human min | Machine min | Quality ceiling | Main risk |
|---|---|---|---|---|---|---|
| Long-form history documentary | 15-25 min | Wikimedia/Met/Smithsonian/LoC/NARA stills + Natural Earth maps + some Z-Image period stills + Prelinger PD film | 90-150 | 60-120 | 4 | Fact errors; archival rights per item; needs strong script |
| True crime narration | 20-40 min | Public court docs/maps, stock moods, AI non-identifying stills | 90-120 | 40-90 | 3 | Defamation/privacy (real people), Pexels "bad light" rule, YT violent-content limits, disclosure if realistic AI scenes |
| Horror narration (fiction) | 15-60 min | AI stills (Z-Image/SDXL dark styles) + slow zooms + grain; few Wan clips | 45-75 | 60-150 | 4 | Crowded; Kokoro too flat - needs Qwen3-TTS; "templated storyline" risk if formula repeats |
| Finance explainer | 8-15 min | Manim + HyperFrames charts from FRED/World Bank + stock B-roll | 60-120 | 20-40 | 4 | Accuracy; AI-persona advice rule; FRED pre-approval series |
| Geography map animation | 8-15 min | Natural Earth/OSM maps in D3/HyperFrames, Cesium globe, NASA imagery | 90-180 (first ones), 60 later | 20-60 | 4-5 | Labour of map templating; OSM on-screen credit |
| Data-viz comparison / bar race | 3-10 min (+Shorts) | OWID/World Bank data -> D3/Plotly | 30-60 | 10-20 | 4 | Oversaturated; "minimal narrative" inauthentic risk if no commentary |
| Space/science explainer | 10-20 min | ESO (CC BY) + NASA + Manim + three.js | 60-120 | 30-60 | 4 | ESA default media not commercial; credit ESO visibly |
| Sleep / ambient long video | 1-10 h | Looping stock/AI scenes + generated or Audio Library music + soft narration | 20-40 | 60-240 (long render/encode) | 3 | Repetitive/mass-produced policy; AI music disclosure; low RPM |
| Kids nursery animation | 2-4 min (comp. 30-60 min) | Needs consistent characters + lip-sync + songs | 180-360 | 120-300 | 2 | Character consistency, quality bar (Cocomelon), Made-for-Kids = low RPM/no comments; ACE-Step songs okay |
| Quiz / trivia Shorts | 30-60 s | HyperFrames templates + stock/AI image | 5-10 each | 2-5 each | 3 | Template sameness = inauthentic risk; needs varied formats |
| "What if" AI-visual explainers | 8-15 min | Z-Image/FLUX stills + 10-20 Wan clips + HyperFrames | 60-90 | 120-300 | 3 | GPU time for AI video; realistic-scene disclosure; "AI slop" perception |
| Aviation / disaster breakdowns | 12-25 min | NTSB/FAA/NASA public docs, deck.gl/Cesium flight paths, diagram animation, cockpit transcripts | 120-240 | 40-90 | 4 | Accuracy, respectful tone for victims; avoid photoreal AI recreations (disclosure, "alters real event") |
| Motivational quotes | 30 s-10 min | Stock + quote text + music | 5-15 | 5-10 | 2 | Textbook "scrolling text / templated" non-monetizable content; quote attribution errors |
| Top-10 listicles | 8-15 min | Stock + Wikimedia + AI stills + HyperFrames counters | 45-75 | 20-40 | 3 | Generic; low differentiation |

Best value on this stack (originality per laptop-minute): geography maps, data-viz with commentary, finance explainers, space/science, history documentaries, aviation breakdowns - they lean on free CC0/PD/CC BY data and code-made visuals, which are cheap on a laptop and clearly "original". Avoid as main channels: motivational quotes, generic listicles, quiz Shorts-only, pure AI sleep loops (policy risk), kids animation (quality + consistency ceiling).

---

## 8. Recommended free stack (licenses)

- Images: Z-Image Turbo (Apache 2.0) + FLUX.2 klein 4B (Apache 2.0) in ComfyUI; SDXL finetunes for stylised.
- Video: Wan 2.2 5B GGUF Turbo / 14B Rapid distill (Apache 2.0) for short accents; LTX-2.x (free < US$10M revenue) only if audio-with-video is needed. Avoid HunyuanVideo, MiniMax H3, FLUX dev models, Qwen-Image 2.1, MusicGen, F5-TTS, XTTS.
- Motion graphics: HyperFrames (Apache 2.0) primary; Manim (MIT) for math/finance; CesiumJS (Apache 2.0) + Natural Earth (PD) for globes; D3 for charts.
- TTS: Kokoro (Apache 2.0, pin hash) default; Qwen3-TTS 1.7B (Apache 2.0) for emotive genres; VoxCPM2 (Apache 2.0) if 8 GB.
- Music: YouTube Audio Library; ACE-Step 1.5 (MIT); ESO music (CC BY); Pixabay with saved certificate.
- Footage/data: Pexels, Pixabay, Coverr, Mixkit-Free, NASA, ESO, Smithsonian/Met CC0, NARA, Prelinger PD-marked only, OWID/World Bank (CC BY), FRED non-pre-approval series, OSM (ODbL, on-screen credit).
- LLMs: Gemini Flash-Lite/Flash free + Groq (gpt-oss-120b, Qwen3.8 27B) + local gpt-oss-20b / Qwen3.5 9B via Ollama; cross-model claim verification.

## Sources (main)
- https://ltx.io/model/license ; https://github.com/Lightricks/LTX-2/blob/main/LICENSE-2_x
- https://money-lab.app/blog/open-source-ai-video-models-commercial-use-wan-hunyuan-ltx-cogvideox-licence-2026 (4 Dec 2026)
- https://money-lab.app/blog/open-source-ai-image-models-commercial-use-flux-sdxl-qwen-hidream-licence-2026 (9 Dec 2026)
- https://money-lab.app/blog/open-source-ai-music-models-commercial-use-ace-step-yue-diffrhythm-musicgen-licence-2026 (11 Dec 2026)
- https://bfl.ai/models/flux-2-klein ; https://stability.ai/license
- https://hamutetublog.com/en/local-ai-video-generation-8gb-vram-comfyui/ (8 Dec 2026); https://lilting.ch/en/articles/wan22-comfyui-rtx4060-i2v ; https://www.simpligen.io/gpu/rtx-4060-laptop-gpu-8gb ; https://heiss-ui.vercel.app/hardware/8gb-vram ; https://aipicks.jp/mag/local-image-generation-comfyui-vram-8gb
- https://alikhallad.com/how-to-train-a-flux-2-klein-lora-on-8gb-vram-windows-three-failures-and-the-working-config ; https://www.rakibulinux.com/blogs/qwen-image-edit-2511-consistent-characters-local
- https://github.com/QwenLM/Qwen3-TTS ; https://github.com/resemble-ai/chatterbox ; https://github.com/microsoft/VibeVoice ; https://github.com/SWivid/F5-TTS ; https://github.com/nari-labs/dia ; https://github.com/boson-ai/higgs-audio ; https://gpuwerk.com/blog/open-source-tts-models ; https://www.cartesia.ai/learn/open-source-tts ; https://www.ma-no.org/en/software/mastering-local-text-to-speech-models-the-best-choices-in-2026
- https://support.google.com/youtube/answer/3376882 ; https://pixabay.com/service/faq/ ; https://github.com/ace-step/ACE-Step/blob/main/LICENSE
- https://openrouter.ai/docs/api_reference/limits ; https://gravity.fast/data/free-llm-api-tiers/ ; https://www.aifreeapi.com/en/posts/gemini-api-rate-limits-per-tier ; https://kingy.ai/blog/best-local-ai-models-8gb-vram/
- https://www.pexels.com/license/ ; https://pixabay.com/api/docs ; https://coverr.co/license ; https://mixkit.co/license/ ; https://www.nasa.gov/nasa-brand-center/images-and-media ; https://www.esa.int/ESA_Multimedia/Terms_and_Conditions ; https://open.esa.int/image-usage-creative-commons ; https://www.eso.org/public/copyright/ ; https://www.si.edu/openaccess/faq ; https://www.metmuseum.org/policies/frequently-asked-questions-image-and-data-resources ; https://help.archive.org/help/prelinger-archive/ ; http://www.prelinger.com/prelarch.html
- https://ourworldindata.org/faqs ; https://datacatalog.worldbank.org/public-licenses ; https://fred.stlouisfed.org/legal/terms_of_use ; https://www.naturalearthdata.com/about/terms-of-use/ ; https://osmfoundation.org/wiki/Licence/Attribution_Guidelines
- https://www.google.com/earth/studio/faq ; https://earth.google.com/studio/docs/attribution/ ; https://developers.google.com/maps/documentation/tile/policies ; https://cesium.com/learn/ion/content-usage-and-attribution-guide ; https://github.com/CesiumGS/cesium
- https://github.com/heygen-com/hyperframes ; https://hyperframes.heygen.com/faq ; https://docs.manim.community/en/stable/ ; https://github.com/remotion-dev/remotion/blob/main/LICENSE.md ; https://getkeyframes.com/blogs/guides/remotion-alternatives
- https://support.google.com/youtube/answer/2801973 ; https://blog.youtube/news-and-events/improving-ai-labels-viewers-creators ; https://techcrunch.com/2026/07/20/youtube-clarifies-policies-around-ai-slop-and-upsetting-videos/
