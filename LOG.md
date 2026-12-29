# Where to look, 29 December 2026
Newest results: [review/STATUS.md](review/STATUS.md), counted in [review/TABLES.md](review/TABLES.md). The service: [journey/README.md](journey/README.md). Rival tools: [review/Rivals.md](review/Rivals.md). Saved maps: [review/Map.md](review/Map.md).

Open, in order: send a changing request once inside the library (nothing written yet), the approval claim inside the library, NOCA restore, three Mac map tasks, focus and a second desktop application, real speech, and the rows still marked Missing in [review/Coverage.md](review/Coverage.md).

What follows is the older log, kept as it was.

# State, 28 December 2026
Finished and filed under results/final: record, point, guard, tabs (Intel), front, winfocus, requests.
NOCA on Windows: results/final/noca. Rounds 2 and 3 under pilots chose the wrong window entry.
## Next, in this order
1. Pointing: split by risk done (results/final/point3). Untrained models under 2B filling in a form or a clue list do not beat code alone (results/pilots/translate, seen sets 2 and 3): they leave clues out or invent them. Acting only where code and the 0.8B agree: 1 to 4 of 120 wrong, 68 to 71 needless questions. Next: train the clue list. The fourth unseen set stays sealed until then.
2. NOCA restore and snapshot test. Run the spoken chains in a real browser.
3. Checks between keys, and a slow last look. The approval claim inside the library.
4. The experiments in research/. Peekaboo, Terminator, Playwright MCP, Browser Use on the same faults.
5. The map with replay off, closed apps, unseen apps, Electron. The pointer.

## Small models: memory and speed (results/final/memory, 28 December)
Six GitHub machines, four processor types, llama.cpp b13741, Q4_K_M, one slot, 2,048 context, stock weights.
- At Q4 llama.cpp keeps a rearranged second copy on every processor tried, more on Intel AMX. `--no-repack` removes it. At Q8 only AMX does so.
- Peak MB, default (AMX in brackets) / no-repack: Qwen3.5-0.8B 935 (1,275) / 774. LFM2.5-1.2B 1,304 (1,529) / 831. LFM3-1.7B 1,900 (2,276) / 1,227. Qwen3.5-2B 1,976 (2,711) / 1,486.
- LFM2.5-1.2B rereads the whole prompt on every call (1.4 to 6.2 s); the others only on the first call. Cause not found.
- Reading about 2,000 words takes 7 to 37 s on these processors before anything is written.
- Caution: the untrained scores in results/final/requests, point, point2, point3 and pilots/translate mix file sizes. Qwen3.5-0.8B and LFM3-1.7B ran at Q8_0, Qwen3.5-2B and 4B at Q4_K_M, so they do not rank the models. The final test of trained models uses Q4_K_M for all.
- These timings are processor only. HeardRight timed Qwen3.5-0.8B Q4 on an RTX 4070: 307 ms median, 1,802 ms at the 95th percentile, 905 MB, 30 real requests, llama.cpp b10068 (its brief of 19 July; reported by the Legion chat, not checked here).

## First call after a restart (results/final/cold, 28 December)
Four GitHub machines, processor only, Q4_K_M, disk cache dropped, untrained models. The disk cache is dropped, so loading is the slow case.
- Reading the fixed part of the prompt once and saving it to disk (`--slot-save-path`, 8 to 68 MB) makes the length of the prompt almost free, for all four, LFM2.5 included. Load it back before every call.
- With that, loading the weights is the larger part of the wait.
- Restored answers are not always the same as those from a prompt read in one go. The cause is reading it in two parts, not the disk (results/final/same, 2 machines, 40 requests each): the plain case repeats exactly (320 of 320), and split without disk equals restored for Qwen3.5-0.8B, 2B and LFM2.5-1.2B (240 of 240), LFM3-1.7B 76 of 80. Split differs from whole in 38 of 320 answers. So the final scores must be taken the way it ships: fixed part read first or restored. Repeat with trained add-ons.
- The one-line prompt was read quickly, but untrained models then write long wrong answers, so its times say little.
