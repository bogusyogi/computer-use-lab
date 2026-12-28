# Computer-use approaches worth testing (research, 2026-12-28)

## How to read this

- **Read** = I opened the page. **Snippet** = I saw only search-result text, so treat it as **unverified**.
- Pages were read through a fetch tool that returns a model-written summary. Long pages were cut at about 100,000 characters. Re-check any number on the source page before you decide on it.
- "not stated" = the page I read did not say. "not read" = I did not look.
- Nothing was installed or run. Every "how to test" is a proposal. Kill thresholds are my suggestions.
- "Baseline" = what you described: accessibility-tree acting with a held control and narrow re-check, saved menu maps, OCR and LFM3 for picture-only screens.

### Free runner facts

Source: [GitHub runner reference](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) (Read).

| Repo type | macos-latest | windows-latest | ubuntu-latest |
|---|---|---|---|
| Public (free, unlimited) | M1, 3 CPU, 7 GB | 4 CPU, 16 GB | 4 CPU, 16 GB |
| Private (included minutes, then paid) | M1, 3 CPU, 7 GB | 2 CPU, 8 GB | 2 CPU, 8 GB |

- macOS permissions: one project measured that macos-26 and macos-15 jobs run under a process already granted Accessibility, event posting and screen capture, and that a stray "Accessibility Access" alert can cover the app ([PR](https://github.com/ui-test-actions/ui-test-actions/pull/129), Read; one project, not GitHub documentation).
- Whether Metal/MLX works on the hosted macOS VM, and whether windows-latest gives an unlocked interactive desktop: **unverified**. Check both in a first diagnostic job. Microsoft's CLI fails with `no_interactive_desktop` when there is none.

---

## 1. Small GUI-grounding models

Scores are from different pages and protocols, so do not rank across rows. Latency on CPU was not published for any model below.

| Name and repo id | Link | Size | Output and scale | Runtime | Published scores | What it does that the baseline does not | How to test on a free runner | Licence | Evidence read |
|---|---|---|---|---|---|---|---|---|---|
| **Holo-3.1-0.8B** `Hcompany/Holo-3.1-0.8B` | [card](https://huggingface.co/Hcompany/Holo-3.1-0.8B), [quants](https://huggingface.co/models?other=base_model:quantized:Hcompany/Holo-3.1-0.8B) | 1B (Hub field) | Point, 0-1000 per [H docs](https://hub.hcompany.ai/element-localization.md) (docs examples use Holo4, not this size) | transformers, vLLM; community GGUF (`mradermacher/Holo-3.1-0.8B-GGUF`), ONNX (`onnx-community/Holo-3.1-0.8B`), MLX (`mlx-community/Holo-3.1-0.8B-4bit`) | None in page text (table is an image) | Instruction-to-point on icons with no text, in three CPU-capable formats | GGUF or ONNX on ubuntu and macos; hit rate and seconds per call on your picture-only set. Confirm the GGUF has a vision projector first | Apache-2.0 | Card, quant list, docs: Read |
| **GoClick-Base** `HongxinLi/GoClick-Base` | [card](https://huggingface.co/HongxinLi/GoClick-Base), [paper](https://arxiv.org/html/2604.23941), [repo](https://github.com/ZJULiHongxin/GoClick) | 0.2B (paper), 0.3B (card) | Centre point as `<loc_x>,<loc_y>`; scale not stated (likely Florence-2 style 0-999, unverified) | transformers 4.45.0, `trust_remote_code` | ScreenSpot 74.1, ScreenSpot-v2 75.2, MOTIF 76.8, RefExp 71.9. GPU only: TTFT 37.7 ms, 4.1 ms/token (NVIDIA L20) | Smallest real grounder found; encoder-decoder, takes function, intent or description prompts | CPU transformers on ubuntu; calibrate the loc scale on 10 known targets first. A third-party ONNX export returned HTTP 401 | MIT | Card, paper, repo: Read |
| **GoClick-Large** `HongxinLi/GoClick-Large` | [card](https://huggingface.co/HongxinLi/GoClick-Large) | 0.8B | As above | transformers | ScreenSpot 78.5, ScreenSpot-v2 81.1; TTFT 91.1 ms on L20 | Same, more accurate | Same | MIT | Card, paper: Read |
| **MAI-UI-2B** `Tongyi-MAI/MAI-UI-2B` | [card](https://huggingface.co/Tongyi-MAI/MAI-UI-2B), [repo](https://github.com/Tongyi-MAI/MAI-UI) | 2B | `bbox_2d` box per a [community Ollama page](https://ollama.com/ahmadwaqar/mai-ui:2b); scale not stated | transformers; community GGUF and MLX (projector unverified); Ollama F16 4.3 GB | ScreenSpot-Pro 57.4 (repo). OSWorld-G 52.0 (snippet). PointerBench 35.8 | Highest ScreenSpot-Pro seen at 2B | 16 GB ubuntu runner; too tight for the 7 GB mac at F16 | Apache-2.0 | Card, repo, Ollama: Read |
| **gui-assist-grounder** `patrickballou/gui-assist-grounder` | [card](https://huggingface.co/patrickballou/gui-assist-grounder) | 2.27B | `point_2d`, 0-1000 | transformers, PEFT adapter | ScreenSpot-v2 90.35 (base 86.25); icons 78.1 to 85.4; agent tasks within noise of base | Obscure LoRA on Qwen3.5-2B that publishes an honest end-to-end null result | ubuntu CPU after GGUF conversion | Apache-2.0 | Card: Read |
| **ZonUI-3B** `zonghanHZH/ZonUI-3B` | [card](https://huggingface.co/zonghanHZH/ZonUI-3B) | about 3B | Point `[x,y]` in pixels of the resized image (smart_resize, factor 28) | transformers; 3 quantizations (format not stated) | ScreenSpot 84.9, ScreenSpot-v2 86.4 | Cross-resolution training | ubuntu only; slow on CPU expected | Apache-2.0 | Card: Read |
| **GUI-Actor-2B** `microsoft/GUI-Actor-2B-Qwen2-VL` | [card](https://huggingface.co/microsoft/GUI-Actor-2B-Qwen2-VL) | 2B | Point normalised 0-1; returns top-k candidates | transformers (custom inference helper) | ScreenSpot-Pro 36.7, ScreenSpot 86.5, v2 88.6; with verifier 41.8 / 86.9 / 89.3 | **Ranked candidate list** plus verifier, useful for "no, the other one" | ubuntu CPU transformers | MIT | Card: Read |
| **Holo1.5-3B** `Hcompany/Holo1.5-3B` | [card](https://huggingface.co/Hcompany/Holo1.5-3B) | 3B | Format not stated | transformers | WebClick 81.45, ScreenSpot-v2 91.66, ScreenSpot-Pro 51.49, OSWorld-G 61.57, Ground-UI-1K 83.20 | Strong published web-click numbers | ubuntu only, research use | Qwen Research License | Card: Read |
| **Holo-3.1-4B** `Hcompany/Holo-3.1-4B` | [card](https://huggingface.co/Hcompany/Holo-3.1-4B), [blog](https://huggingface.co/blog/hcompany/holo31) | 5B (Hub field) | As 0.8B | transformers; community quantizations | AndroidWorld 58% to 72% (4B and 9B, blog) | Full agent, not only grounder | 16 GB ubuntu; probably too slow | Apache-2.0 | Card, blog: Read |
| **LocateAnything-3B** `nvidia/LocateAnything-3B` | [card](https://huggingface.co/nvidia/LocateAnything-3B), [GGUF](https://huggingface.co/yuuko-eth/LocateAnything-3B-GGUF) | 3B (card), 4B (metadata) | Box or point, 0-1000 | transformers on Linux GPU; GGUF needs a llama.cpp **fork** (Q4_K_M 2.1 GB + 0.87 GB projector) | ScreenSpot-Pro 60.3 | Box, point, text and layout in one model | Possible on ubuntu only by building the fork | **Non-commercial** | Both: Read |
| **Phi-Ground-Any** `microsoft/Phi-Ground-Any` | [card](https://huggingface.co/microsoft/Phi-Ground-Any) | 4B | Point `<x>..</x><y>..</y>`, 0-10000 on a padded 1680x1008 canvas | transformers | Image only on card. Family ScreenSpot-Pro 55.0 (snippet) | Permissive 4B | 16 GB ubuntu; likely too slow | MIT | Card: Read |
| **UI-Venus-2-9B** `inclusionAI/UI-Venus-2-9B` | [card](https://huggingface.co/inclusionAI/UI-Venus-2-9B), [repo](https://github.com/inclusionAI/UI-Venus) | 9B (nothing under 9B released) | Not stated | transformers; community quantizations | ScreenSpot-Pro 73.0, VenusBench-GD 77.1, OSWorld-G-R 78.5, UI-Vision 53.2; PointerBench 54.5 | Accuracy ceiling for open weights in this list | Not sensible on CPU | Card: pending. Repo: Apache-2.0 badge but "research and educational purposes only" | Both: Read |
| **GroundingPI** `GroundingPI/GroundingPI` | [repo](https://github.com/groundingpi/GroundingPI) | 4B | Point or box, 0-999; `None` when target is missing | vLLM 0.18 on Linux GPU | None for GUI on page | Can answer "not there" | **Impossible**: needs a GPU stack | Apache-2.0 plus Kimi K3 terms | Repo: Read |
| **WinDOM** (no repo id) | [paper](https://arxiv.org/html/2606.25964) | 2B | Point or box, 0-1000 | weights not released | ScreenSpot-v2 88.8, ScreenSpot-Pro 55.7, OSWorld-G 54.5 (base 83.0 / 52.2 / 47.5) | Training recipe for a Windows-style small grounder | **Impossible** until release | Paper CC BY 4.0 | Read |
| **GPA-GUI-Detector** `Salesforce/GPA-GUI-Detector` | [card](https://huggingface.co/Salesforce/GPA-GUI-Detector/blob/main/README.md) | size not stated | Boxes `[x1,y1,x2,y2]`; detector, takes no instruction | Ultralytics YOLO | None on card | Finds icon boxes that OCR cannot; pair with OCR and numbered marks | CPU on any runner | Card MIT; check Ultralytics/OmniParser upstream terms (AGPL claim is third-party, unverified) | Card: Read |
| **DeskForge RT-DETRv4-L** | [paper](https://arxiv.org/html/2610.02320), [project](https://saidgurbuz.github.io/deskforge/) | L detector | Boxes | weights location not confirmed | GroundCUA group F1 62.17, centre-hit F1 87.01 (OmniParser v2: 58.55, 86.24) | Desktop-trained detector | CPU if weights are published | not stated | Paper, project: Read |

Also seen, repos not opened: UGround V1-2B (PointerBench 27.2), SE-GUI-3B (25.3), FocusUI-2B (29.3); numbers from the [PointerBench paper](https://arxiv.org/html/2610.31274).

---

## 2. Unusual architectures

| Name | Link | What it does that the baseline does not | How to test on a free runner, or why not | Licence | Evidence read |
|---|---|---|---|---|---|
| **HCU: batched accessibility acts with guards** | [paper](https://arxiv.org/html/2610.41432v1) | Up to 64 ordered actions and wait steps per call; stops on first failure; rejects missing, ambiguous or replaced refs; blocks coordinates if layout changed. OSWorld 1.0 with GPT-5.4: 65.59% vs CUA Driver 62.30%, 28.60 vs 40.74 steps | Add a batch call to your own driver; replay scripted chains on macos and windows. No model needed for the mechanics | Paper CC BY 4.0; code link not found | Read |
| **AAPT: pre-armed policy trees** | [paper](https://arxiv.org/html/2607.28399) | While the screen is idle, compiles guard, action, deadline; an observer fires without new decoding. 33/42 vs 21/42 at 650 ms; 0 wrong actions. Tie (6 vs 7 of 39) on the external benchmark | Hand-written guards first, no model: inject dialogs on a test page. Their setup used two RTX 6000 Ada | not read | Read |
| **CommitJIT (OpenAdapt)** | [paper](https://arxiv.org/html/2611.39728), [repo](https://github.com/OpenAdaptAI/OpenAdapt) | Pre-commit deterministic guard, write-ahead log, read-back after save. Lost responses: duplicates 8/32 to 0/32. Remote desktop: 42.1% false rejects | Toy app that drops the save acknowledgement; works on any runner | MIT (repo) | Both: Read |
| **OpenAdapt compile-and-replay** | [repo](https://github.com/OpenAdaptAI/OpenAdapt) | Records a demonstration, compiles to a program or MCP tool with no per-step model calls | Browser backend on ubuntu; desktop (Windows) support unclear on the page | MIT | Read |
| **PACE: compile only when it pays** | [paper](https://arxiv.org/html/2610.02932) | Decides when a trace is worth compiling (payback about 2-16 uses). 9 of 20 compile attempts failed verification | Cost model only; reuse its interruption test | not read | Read |
| **SkillDroid** | [paper](https://arxiv.org/html/2604.14872) | Weighted multi-feature locators (id 0.40, text 0.20, description 0.15, class 0.10, parent 0.10, sibling 0.05) with replay threshold. 85.3% vs 62.0% over 150 rounds (Android) | Port the locator scoring to your saved menu maps; rename and reorder a test app | code promised, not released | Read |
| **Reuse, Rewrite, or Reject** | [paper](https://arxiv.org/html/2610.31712) | Each cached step is checked live: reuse, rebind a value, or hand back. Paper's figures are not fully consistent | Same harness as above | not read | Read |
| **DroidTool: self-generated, sequence-tested app tools** | [paper](https://arxiv.org/html/2609.06792) | Writes per-app functions, tests them as ordered create, read, delete chains. 79.20% vs 74.73%, about 20% fewer interactions (Android, Gemini-3.5-flash) | Desktop version from AppleScript dictionaries or CLI on macos runner; automation consent prompts are unverified | code not found | Read |
| **ComActor / COM-as-Action** | [paper](https://arxiv.org/html/2606.13239), weights `KnowledgeXLab/ComActor-9B` (from paper, page not opened) | Writes Python against Windows COM instead of clicking | **Impossible as published**: needs SolidWorks, Inventor or AutoCAD. The COM idea is testable only on apps present on the runner | not read | Read |
| **intents-mcp (App Intents as tools)** | [repo](https://github.com/VladUZH/intents-mcp) | Exposes actions Mac apps already declare, wrapped as Shortcuts | **Not on a hosted runner**: each tool needs a GUI click to add, signing needs an iCloud account. Test on a real Mac | MIT | Read |
| **WebMCP** (`navigator.modelContext`) | [Chrome thread](https://groups.google.com/a/chromium.org/g/blink-dev/c/gmYffo5WOE8) | Sites declare tools; an agent calls them instead of clicking. Origin trial M149-M156; no Firefox or WebKit signal | Demo page plus Chrome flag on ubuntu. Value depends on real sites adopting it | open web API | Snippet |
| **Safari MCP server** (`safaridriver --mcp`) | [Apple doc](https://developer.apple.com/documentation/safari-developer-tools/connecting-an-ai-agent-to-safari.md) | First-party DOM, network, console and interaction tools for Safari 27 | Needs Safari 27 and "Allow remote automation" set; whether a runner can set it is unverified. Visible window only | Apple terms | Read |
| **Ground-then-Judge** | [paper](https://arxiv.org/html/2612.11116), [repo](https://github.com/yoonsik-park/clickwise) | After proposing a point, asks "would this click work?"; refuses missing, covered or disabled targets. Mean score 56.1 to 75.7 over 15 models, no training | Run on the released dataset with a small model on CPU; no runner-specific needs | Code Apache-2.0, labels CC BY 4.0, screenshots research only | Both: Read |
| **GUI-Lens: model-chosen zoom** | [paper](https://arxiv.org/html/2608.03270), [repo](https://github.com/wangshirong123/GUI-Lens) (not opened) | Zoom, verify, restart. ScreenSpot-Pro: Gemma-4-31B 7.5% to 69.5%, GPT-5.5 74.8% to 87.9% | Apply crop rounds to a small local grounder on CPU | not read | Paper: Read |
| **LGWM: latent world model as verifier** | [paper](https://arxiv.org/html/2610.11942) | Predicts next-screen embedding; 17.1 ms per check on A100 (172.86M parameters at inference) | **Impossible**: no weights or code stated; mobile data | not stated | Read |
| **CUWM desktop world model** | [paper](https://arxiv.org/html/2602.17365) | Simulates candidate actions before acting. About 4-8% agent gains, Office apps only | **Impossible**: image generator, no weights stated | not stated | Read |
| **VeriGUI: expect-then-verify** | [paper](https://arxiv.org/html/2604.05477v1) | Each step states the expected effect, checked at the next step | Use the protocol with accessibility predicates; their models are Android-trained | weights not stated | Read |
| **EviGate / claim laundering** | [paper](https://arxiv.org/html/2610.25947v1) | A 9B summariser reported success for 39% of failed, screen-unchanged steps; the decider then declared "complete" | The fix to test is simpler than theirs: write history from measured state, not model prose | code not linked | Read |
| **Eidolon / MirrorDesk: speculate on a forked desktop** | [paper](https://arxiv.org/html/2612.21689v1) | Drafts next action while the policy thinks, rehearses in a copy-on-write fork (62 ms worst case). 1.23-1.28x mean speedup | **Impossible**: modified gVisor (Linux) and 8 H100s | code link not found | Read |
| **HybridSpec-CUA** | [paper](https://arxiv.org/html/2612.00870) | Weak model acts; strong model reviews at irreversible boundaries. 12.2% of strong-model tokens, score -2.24 | Needs two model APIs; testable with recorded tasks | not read | Read |
| **TaskVM** | [paper](https://arxiv.org/html/2610.20100v1) | Editable task contract; editing a goal bumps an epoch so stale proposals are dropped; actions labelled reversible, compensatable, irreversible. About 2.2x slower | Copy only the epoch counter and labels; unit test with scripted corrections | not stated | Read |
| **Reversibility classes** | [paper](https://arxiv.org/html/2611.22075v1) | Five-level declared undo scale, unknown defaults to irreversible. Closed-tab draft recovery fails for rich-text editors in three browsers | Table-driven test of your action list | not read | Read |

---

## 3. Lesser-known drivers and tools

None of these was run. "Installs headlessly" is judged from the README only.

| Name | Link | What it does that the baseline does not | How to test on a free runner, or why not | Licence | Evidence read |
|---|---|---|---|---|---|
| **winapp ui** (Microsoft, preview) | [doc](https://learn.microsoft.com/en-us/windows/apps/dev-tools/winapp-cli/ui-automation), [repo](https://github.com/microsoft/winappCli) | Stable slugs, `ambiguous_selector` failure, `wait-for`, a desktop turn lock across agents, `set-value` works in locked sessions | `winget install Microsoft.winappcli` on windows-latest (winget presence unverified) | MIT | Both: Read |
| **ui-agent** | [repo](https://github.com/lzx8922/ui-agent) | Delta tree reads (FULL, DELTA, SAME), control fingerprints with mandatory dry run, UIA event `watch`, multi-monitor yield to the user | git clone, pip, windows-latest; needs a desktop session | MIT | Read |
| **desk-agent** | [repo](https://github.com/ChoYugyeong/desk-agent) | MSAA, window messages and IE DOM, including elevated apps, no SendInput | Python on windows-latest; README is Korean; one-line installer pipes a remote script, so clone instead | MIT | Read |
| **cli-anything-desktop** | [repo](https://github.com/Skyline7321/cli-anything-desktop) | Reads state back after every write (`verified`), snapshot tokens that expire | pip on windows-latest. No Electron or canvas | MIT | Read |
| **DeskPilot** | [repo](https://github.com/wasbyy/deskpilot) | Batches with pre and post checks, write-ahead log that never retries irreversible steps. 0 stars, 6 commits | pip from clone on windows-latest; audit code first | MIT | Read |
| **chrome-agent** | [docs.rs](https://docs.rs/crate/chrome-agent/latest) | Each action returns `changed`, `navigated`, `intercepted` or `unknown`; says never repeat on `unknown`; diff since last inspect | `npm install -g chrome-agent` on any runner | MIT | Read |
| **axcli** | [README](https://raw.githubusercontent.com/andelf/axcli/HEAD/README.md) | CSS-like selectors over AX; background click via `CGEventPostToPid`; waits and watches notifications | macos runner; install is `cargo` | MIT or Apache-2.0 | Read |
| **peek** | [repo](https://github.com/alexmx/peek) | `action --verify diff` returns what an action changed; hit-test a screen point | `brew install alexmx/tools/peek` on macos (15+) | MIT | Read |
| **macbeth** | [repo](https://github.com/wende/macbeth) | Signed prebuilt daemon over a Unix socket, versioned per-app skills | `npx -y macbeth` on macos; its new binary may not inherit the runner's permission grant (unverified) | MIT | Read |
| **osaurus-macos-use** | [repo](https://github.com/osaurus-ai/osaurus-macos-use) | Snapshot-scoped ids; failures say `stale` or `removed` | swift build on macos, but it is an Osaurus plugin | MIT | Read |
| **agent-screen** | [repo](https://github.com/timerring/agent-screen) | One virtual Mac display per agent session, user can take over | Install by brew; needs Accessibility and Screen Recording grants to a new app, so likely **not** on a hosted runner (unverified). Uses private SkyLight | MIT | Read |
| **Peekaboo** (better known) | [repo](https://github.com/openclaw/Peekaboo) | Background input that demands an exact fresh snapshot, otherwise explicit foreground consent | `brew install openclaw/tap/peekaboo` (macOS 15+) | MIT | Read |
| **mcp-server-macos-use** | [repo](https://github.com/mediar-ai/mcp-server-macos-use) | Traversal diff returned with the action | swift build; depends on MacosUseSDK | LICENSE file not read | Read |

---

## 4. Reported failures

I found **no dedicated study of focus stealing or of user keystrokes landing in the wrong window** on desktop agents.

| Name | Link | Failure, and what your baseline may miss | How to test on a free runner, or why not | Licence | Evidence read |
|---|---|---|---|---|---|
| **Desktop TOCTOU / PUSV** | [paper](https://arxiv.org/abs/2604.18860) | 6.51 s mean look-to-act gap; focus manipulation redirected 100% with nothing visible at observation. Pre-action pixel and window check blocked 180/180 overlay and focus trials, about 0% of DOM injection | Script that raises a window or notification between resolve and act; all runners | not read | Abstract: Read |
| **Atomicity for browser agents** | [paper](https://arxiv.org/html/2603.00476) | All 10 agents and Codex violated TOCTOU. MutationObserver plus ResizeObserver abort: 14/14 to 0/14 vulnerable; window 10 s to 0.13 s. Mutation triggered by cursor movement still wins 51.1% | ubuntu plus headless Chrome; easiest of all to reproduce | not read | Read |
| **Action rebinding** | [paper](https://arxiv.org/html/2601.12349) | 100% tap redirection on six Android agents; verification dialogs are talked past with task-shaped text | Desktop analogue: swap the foreground app after a predictable click | not read | Read |
| **Duplicate side effects (harness study)** | [paper](https://arxiv.org/html/2609.29095) | Late commit: frontier models duplicate in 56% of episodes; agents still reported completion in 90% of duplicate episodes. Idempotency keys: 28% to 4%. GUI apps have no keys | Toy app with a delayed save | not read | Read |
| **Verified tool calls** | [paper](https://arxiv.org/html/2608.02645v1) | Blind retry duplicated in up to 72-76%; verify-before-retry cut it to 16-20%, not zero (simulator, not GUI) | Same toy app | not read | Read |
| **Compiled replay failures** | [paper](https://arxiv.org/html/2610.02932) | Many failures raise no error; notifications and dialogs broke 0.83-1.00 of previously passing runs | Inject a dialog during saved-menu-map replay | not read | Read |
| **Actionability (ClickWise)** | [paper](https://arxiv.org/html/2612.11116) | GUI grounders refuse at most 2% of blocked or disabled targets | Released dataset, CPU | see section 2 | Read |
| **Relational instructions (GUI-Perturbed)** | [summary](https://huggingface.co/papers/2604.14262) | "The one left of X" style drops hit rate by 27.1 (GTA1), 41.9 (Qwen2.5-VL), 56.0 (UI-TARS-1.5) points; more fine-tuning data did not fix it | Relational phrasing over your picture-only set; CPU | not read | Read |
| **Fine-grained targets (PointerBench)** | [paper](https://arxiv.org/html/2610.31274) | 2-3B specialists average about 25-36%; no specialist above 34.0% on text/caret targets; coordinate-convention mismatch alone drops scores to about 3% | Check each model's coordinate frame before judging it | not read | Read |
| **Box scoring undercounts** | [paper](https://arxiv.org/html/2610.36831) | ScreenSpot-v2 seed noise alone up to 1.3-2.6 points; median claimed gain 1.15 points | Score by effect, not box, in your own harness | not read | Read |
| **Weak recovery (ReTrace)** | [paper](https://arxiv.org/html/2610.27954v1) | Agents assume a restored state matches when it does not; extra recovery attempts can hurt | Scripted wrong turn, then check state equality | not read | Read |
| **Adaptive visual prompt injection** | [paper](https://arxiv.org/html/2611.29268) | Average compromise about 92% across adapted defences; the one that reached 0% false-alarmed on 38.9-76.7% of benign pop-ups | Needs a model API; static pages on ubuntu | not read | Read |
| **Voice Control overlay desync** | [Apple forum](https://developer.apple.com/forums/thread/844037) | Numbered labels stop matching targets after the UI changes: freeze label-to-element binding | Unit test your own numbering | n/a | Snippet (page returned 429) |
| **AXObserver silence** | no stable link | Some apps accept notification registration and send nothing; keep a polling fallback | Count events per app on macos | n/a | Snippet, **unverified** |

---

## 5. Always-on voice control with chained requests

| Name | Link | What it does that the baseline does not | How to test on a free runner, or why not | Licence | Evidence read |
|---|---|---|---|---|---|
| **MiniSkydive** | [paper](https://arxiv.org/html/2612.35593v1) | Acts while the user speaks; new speech cancels queued actions at once | Copy the cancel rule; test with timestamped transcripts, no audio. Full system needs a large VLM | repo licence not read | Read |
| **Skydive-Neo** | [paper](https://arxiv.org/html/2612.36607) | Audio straight into a 27B VLM; 65% on its 20 live flows including self-repair | **Impossible**: GPU. Code link in the paper returned 404 | not stated | Read |
| **Bud WaaV front model** | [paper](https://arxiv.org/html/2612.40634), [repo](https://github.com/BudEcosystem/WaaV) (not opened) | Each utterance becomes exactly one act (delegate, update, abort, follow_up, progress, control, social, wait) under a grammar limited to legal acts; Qwen3.5-2B Q4 | Grammar and act set are testable with llama.cpp on a runner, but the authors say CPU is too slow for their 1.5 s budget | Apache-2.0 | Paper: Read |
| **Full-Duplex-Bench-v3** | [summary](https://huggingface.co/papers/2604.04847) | Self-correction Pass@1 at most 0.588; cascade 0.176 because early transcripts commit before the correction; pre-emptive tool calls 10.8-41.6% | Borrow its self-correction scripts as text | not read | Read |
| **turn-1-mini** | [card](https://huggingface.co/p99lab/turn-1-mini) | 5.4M-parameter audio model for end-of-turn and interruption; about 2.63 ms per 160 ms step on one thread; interruption recall only 28.5%; English | CPU on any runner with recorded audio files (no microphone) | Apache-2.0 | Card: Read |
| **Other turn detectors** (Smart Turn v3, LiveKit, TurnSense) | [Smart Turn](https://github.com/pipecat-ai/smart-turn) | End-of-turn, not "was that meant for me" | CPU, audio files | varies, not checked | Snippet |
| **Device-directed speech** | [Apple paper](https://arxiv.org/html/2508.02801v1) | Telling commands from room talk. **I found no small open-weight model** | Not testable without weights or your own data | no weights | Snippet |

---

## Popular ideas that look weak

- **Choosing a grounder by ScreenSpot-v2.** 3B models score 86-91 there, yet 2-3B specialists average about 25-36% on PointerBench, and new-model gains are near seed noise.
- **Moving to a bigger "local" VLM (4B-9B).** Better scores, but no published CPU latency, and several need GPU stacks or are non-commercial.
- **Screenshot-diff as the only safety check.** It caught about 0% of DOM injection in the PUSV paper.
- **An LLM critic on every step.** CommitJIT reports 72.3% false aborts over 25 steps at a 5% per-step false-positive rate.
- **Prompt-injection classifiers as a boundary.** Adaptive attacks average about 92% compromise.
- **Pixel world models.** Small gains, heavy compute, no weights.
- **Record-and-replay as a drop-in.** Silent failures and interruptions; only worth it with per-step postconditions.
- **More fine-tuning data for robustness.** GUI-Perturbed found no augmentation that improved the average.
- **Private-API background drivers as a foundation.** They depend on SkyLight symbols that can change with any macOS update.

---

## Ranked: 12 experiments

Thresholds are proposals; set them against your baseline numbers first.

| # | Experiment | Hypothesis (one sentence) | Cheapest decisive test | Kill result |
|---|---|---|---|---|
| 1 | **Change sentinel on the commit path** | A held-target re-check misses overlays and focus moves that an "anything changed since I resolved?" flag (MutationObserver; UIA/AX events plus window order) catches. | Harness that injects overlay, focus steal, element swap at random offsets between resolve and act, 200 trials each, no model. | Baseline already has zero wrong-target hits, or the sentinel aborts more than 10% of clean trials. |
| 2 | **Resolve "the other one" and "left of X" from geometry** | Keeping the ranked candidate set of the last resolution and answering relational phrases with code beats asking any model again. | 100 scripted follow-ups over saved trees and screenshots; compare code against your current model path. | Code resolver is no more accurate than the model, or covers under half of the phrasings. |
| 3 | **Provisional versus committed steps** | Holding irreversible steps until the utterance settles, and cancelling queued steps on new speech, removes wrong effects from self-corrections at little latency cost. | Replay timestamped transcripts ("open X... no, Y") into the executor; no audio. | Median added delay over 500 ms, or your current flow already never commits a retracted step. |
| 4 | **Outcome ledger: typed verdict, never retry `unknown`** | Writing history from measured state (changed, navigated, intercepted, unknown) removes duplicate saves and false "done". | Toy app with lost acknowledgement, 10 s late commit and silent no-op. | Baseline shows no duplicates and no false success across 50 runs per fault. |
| 5 | **Batched acts with wait predicates** | One call carrying several accessibility actions and expected states cuts chained-request latency without more errors. | 20 fixed chains on TextEdit, Finder, a browser; batched versus one call per step. | Under 30% time saved, or any batch continues past a failed predicate. |
| 6 | **Pre-armed guards for the next step** | Compiling "when this appears, do that" during idle time beats look-then-decide for dialogs and page loads. | Hand-written guards first; random-delay dialogs on a test page at 500 to 3000 ms. | No gain over plain event waiting, or a single wrong fire. |
| 7 | **"Would this click work?" judge** | A second yes/no question to the same small model catches missing, covered and disabled targets on picture-only screens. | ClickWise subset on Holo-3.1-0.8B and GoClick, CPU. | Refuses over 10% of actionable targets, or catches under half of blocked ones. |
| 8 | **Sub-1B grounders against your OCR/VL stack** | Holo-3.1-0.8B or GoClick-Base finds textless icons that OCR and LFM3 miss. | Your existing picture-only button set on macos and ubuntu runners; add relational phrasings. | No new targets found on icons, or over 3 s per call on the mac runner. |
| 9 | **Model-chosen zoom for small grounders** | One or two crop rounds recover small targets more cheaply than a larger model. | Same set; full frame versus crop-then-ground, with OCR hits as coordinate hints. | Under 10-point gain at more than twice the latency. |
| 10 | **Generated, sequence-tested per-app tools** | Tools derived from AppleScript dictionaries or CLIs, accepted only after create-read-delete chains pass, replace many GUI steps. | Three apps on the macos runner; count tools that pass and tasks they cover. | Under a quarter of your sample tasks covered, or consent prompts block the runner. |
| 11 | **Guarded compiled replay** | Saved menu maps extended to whole tasks with weighted locators and postconditions survive renames and interruptions without silent failure. | Compile five tasks; rerun after renaming, reordering and injecting dialogs. | Any silent wrong result, or under 70% completion without model fallback. |
| 12 | **winapp ui bake-off on Windows** | Microsoft's UIA CLI, with slugs, `wait-for` and a desktop lock, matches or beats your Windows path for free. | Diagnostic job first (interactive desktop?), then your Windows task set. | Lower success than baseline, or it cannot run on windows-latest. |

**Order of work:** 1, 4, 2 and 3 need no model and no GPU. Do them first.
