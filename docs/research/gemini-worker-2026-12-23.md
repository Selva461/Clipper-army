# Gemini as the worker, Claude as the brain (23 Dec 2026)

Asked by Avles, 23 Dec: Gemini does the bulk work, Claude decides, checks and fixes.

## What the numbers say (public YouTube pages, read 23 Dec about 03:30 UTC)
| Channel | Shorts on the page | Views |
|---|---|---|
| Emperors at War | 3 | 460, 100, 2 (the last was about 30 minutes old) |
| Plot Twist Daily | 12 | 0 on every one |
| Peak Stream | 14 | 0 on every one |
| ChatClipIt | 20 read | 0 to 2 each |

Instagram after 24 h (our ledger): Emperors/002 had 1,387 views, 51 likes and 46.6 s average watch time. Peak Stream
stories_b/012 had 107 views and 3.7 s. One post each, so this is a strong hint, not proof.
Decision: Gemini's first work went to Emperors at War. More story scripts would not help while they get no views.

## How to run Gemini
- Laptop's built-in browser (Claude app open) -> gemini.google.com -> notebook "Battle Shorts worker"
  (/notebook/560f2a59-5eec-4de2-97d5-96cf38b4e997). The house rules are saved in it, so a job prompt is only the job.
- That notebook is on the free Avles one. Only the "Auto" model is open; the stronger ones are locked.
- Since 23 Dec 03:57 UTC the Pro account is signed in too: use gemini.google.com/u/1 and its own notebook "Battle Shorts
  worker" (/u/1/notebook/636ab8ad-9241-4e3d-9a03-38033e3c2031), model "Neon". About 70 seconds a job. Click Send; Return
  did not send there.
- Ask for `id|lang|text` lines in one code block. The JSON answer came back as a collapsible tree that is long to read.
- Read a big answer at almost no token cost: run JavaScript that returns the last `<code>` text plus 150,000 `#`
  characters. The result is too big to show, so it is saved to a file that scripts can read.
- One browser tab: jobs run one after another, 30-50 seconds each.

## How good it was
| Job | Result |
|---|---|
| Titles for 24 Shorts | Weak. Wrong years (Alps "216 BC", really 218), tags glued on without punctuation. Claude wrote the final titles. |
| 38 titles in 10 languages | Good. 380 lines in about 90 seconds. 25 lines needed a fix: Gemini redid 18 after a review prompt that named the known problems, and Claude rewrote 10 (3 of them again). |
| 40 new ideas with sources | Mostly weak. 19 of 40 gave UNSURE as the source, and 12 of those were still marked SOLID. 6 kept after checking. |
| Pro account: 10 claims to check, 6 of them wrong | All 10 judged correctly, each with book and chapter. One chapter was slightly off (Zama's elephants: Polybius 15.11, not 15.9). |

Use Gemini for translation and bulk variants. Never use its "SOLID" label as a fact check.

## Six new Emperors ideas that passed the check
1. **Why Did Hannibal Tie Torches to the Horns of 2,000 Oxen? Italy, 217 BC.** At night the lights looked like an army
   on the hill; the guards left the pass and Hannibal walked out. Polybius 3.93-94; Livy 22.16-17.
2. **Caesar Built a Giant Bridge in 10 Days. Why Did He Destroy It 18 Days Later? The Rhine, 55 BC.** The point was to
   show he could cross whenever he liked. Caesar, Gallic War 4.17-19.
3. **How Did a Navy Sail Across Farm Fields to Save a City? Leiden, 1574.** The Dutch cut their own dikes and flooded the
   land; a storm raised the water for the flat boats. Tiegs, Can. J. of Netherlandic Studies 35.2 (2014).
4. **Why Did a Blind Man of Over 80 Lead the Attack on the Strongest Walls in the World? Constantinople, 1203.** Doge
   Dandolo had himself put ashore first, so his men followed. Villehardouin; Britannica. (Gemini said 1204: wrong attack.
   His exact age and how blind he was are uncertain.)
5. **How Do You Beat 133 Warships With 13? Myeongnyang, 1597.** Admiral Yi used a narrow strait where the tide turns.
   Yi's war diary; Encyclopedia of Korean Culture. (Accounts differ: 12 or 13 ships, and how fast the water was.)
6. **Why Were Soldiers Afraid of Painted Logs? Virginia, 1862.** Logs painted as cannons held up a bigger army.
   Civil War Monitor; Metropolitan Museum photograph.

Corrected on the way: Cortés did not burn his ships, he had them holed and sunk (UNAM Noticonquista).

## Translated titles (runbook R12A.4) - what was missing
The runbook asks for translated titles on every upload, but the uploader never sent any. The change in
`v2/updates/translated-titles-2026-12-23/` reads `titles.json` from a video's folder and sends the titles with the upload.
- `videos.insert` accepts `localizations` with our current sign-in (youtube.upload). It needs `snippet.defaultLanguage`.
- Videos already uploaded need a wider YouTube permission, so their 13 title sets are stored but cannot be applied yet.
- Descriptions stay in English under every translated title.
