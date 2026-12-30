# A translated label needs a command identity

**Treat a local translation as a search aid.** Keep a canonical operation, command namespace, application build, active document and current control relationship separate from its displayed label. Use a shortcut only as another hint unless its target and actual behavior are established.

[Design](../field/locale/PLAN.md) · [input pins](../field/locale/inputs.sha256) · [frozen projections](https://github.com/bogusyogi/computer-use-lab/commit/1a8f0b658c1c87062711d285f173fb3d43e7a58d) · [recorded decisions](../field/locale/raw/summary.json) · [contrast plan](../field/locale/CONTRAST.md) · [174 paired cases](../field/locale/contrast.json)

## Translated menus and recorded Save results

I checked the earlier lab's 60 recorded menu arrangements. For each of five editors there were 12 language settings. For the File menu in each observation, the top-level menu count and sequence of direct item roles agreed with the English counterpart. That lets us ask if a candidate corresponds to the English Save **position**. Reordering within the same roles can still invalidate that proxy. The position was used to evaluate decisions, never given to the resolver.

| Reading | Matched proxy out of 60 | Held | No source for that method | Matched on 43 shared cases |
|---|---:|---:|---:|---:|
| Literal English | 6 | 54 | 0 | 0 |
| Other apps, same locale | 47 | 7 | 6 | 38 |
| Own catalogue, strict | 39 | 4 | 17 | 39 |
| Own catalogue, allow any matching meaning | 40 | 3 | 17 | 40 |

Neither dictionary selected a wrong position on the observed menu sample. Only 43 had coverage from both. Six English Save labels include the five English controls and FeatherPad in ar_EG. The lookup uses available resources, which can differ from those used in the original deployment. Pluma is present in the menu records but has no local language archive here.

Separately, both file observations were available on 45 earlier disposable Save jobs. The first pass saved the intended file in 39 and held six. The six follow-ups had matching app and locale, an ambiguous label and the expected shortcut metadata. All six had the expected saved file. The sibling was unchanged across 51 records. This is a targeted historical repair, without a new press, unseen language, changed keyboard layout or simultaneous focus switch. It does not prove a portable keyboard binding.

## A new static catalogue test

Read translation resources in the existing Debian archives using `dpkg-deb`, Python gettext and Qt's `lconvert`. No installation or application launch. The packages were Mousepad 0.5.10-2, Geany Common 2.0-2, L3afpad 0.8.18.1.11-4, FeatherPad translations 1.6.1-1, Kate data 4:25.04.3-2 and KTextEditor data 6.13.0-1. A matching KTextEditor resource supplements Kate where available. These are application translations, not an enumeration of active UI commands.

Each simulated palette contains one card per available English source category among 18 commands. Other commands are absent from this deliberately closed palette. Query all 18 in every one of 266 app/locale pairs across 98 distinct locale identifiers. This makes **4,788** lookups, 3,125 present and 1,663 absent. The upstream source ID supplies the key. Text readers see only normalized display labels. The exact-ID reading is an information ceiling. Every method held all 1,663 absent queries. No method chose a different displayed command on this restricted set.

| Application | Present | English | Other apps | Local strict | Local inclusive |
|---|---:|---:|---:|---:|---:|
| Mousepad | 715 | 24 | 468 | 692 | 715 |
| Geany | 820 | 39 | 503 | 737 | 814 |
| L3afpad | 507 | 1 | 353 | 485 | 507 |
| FeatherPad | 454 | 1 | 307 | 427 | 454 |
| Kate | 629 | 10 | 342 | 604 | 629 |
| **Total** | **3,125** | **75** | **1,973** | **2,945** | **3,119** |

In language families outside the 11 earlier non-English menu families, strict local lookup found 2,143/2,255 entries. The cross-application dictionary found 1,344/2,255. These are resource counts. They do not establish an installed language, a working shortcut or a successful native action. Telling the reader that the palette was closed produced the same results as the inclusive lookup. The ID ceiling found all 3,125.

### What the 174 extra matches cost

A second calculation reconstructed all six sets of scores from the raw decisions. Every one of the 174 additional local matches, including four Save examples, shared its label with an English source outside the 18 command categories.

Pair each of those successes with an alternative meaning of the same visible label. The positive and negative views are deliberately identical for the text readers. The inclusive rule chose 174/174 correct positives and **174/174 wrong negatives**. Strict lookup held all 348. Other-app lookup selected 54 positives and the same 54 negatives. A current typed control ID selected 174 positives and zero negatives. With a changed ID revision it held both sides. The accelerator control supplies the same hint to both worlds. These artificial alternatives demonstrate an information limit. They do not measure the incidence of collisions or actual accelerator reuse.

## Kate still needs live evidence

The [reduced archive](../field/locale/archived.json) has a 992-node Kate observation. Eleven labels start with Save. Three are exactly Save. One is a menu item under a menu bar. **Two** are push buttons inside toolbars. Restricting the toolbar to a direct child of the frame leaves one. A synthetic second sibling toolbar, incomplete coverage and changed revision each stopped that rule. It has no evidence of enabled state or the intended file. The menu-versus-toolbar trial still needs a live disposable Kate target, active draft identity, matched saved files and focus observations.

## Reproduction

The projection files retain numeric label equivalences, source-category relationships and categorical file checks. No personal text, translations, packages or desktop images are included. From the lab root with Python 3.12, create a new directory of decisions and compare the full outputs.

~~~sh
sha256sum -c field/locale/frozen.sha256
python3 -B field/locale/evaluate.py fresh-locale
diff -r field/locale/raw fresh-locale
python3 -B field/locale/contrast.py field/locale/raw | cmp - field/locale/contrast.json
~~~

To verify the projections themselves, the original authorized input layout is required. The command `python3 -B field/locale/extract.py ..` verifies all ten digests before reading the six packages and four earlier lab JSON files. The paired command study stores the five text outputs then the ID control in each `choices-N.json` file. Each query result is a zero-based row, or −1 for a hold. In the catalogue mapping −1 denotes a source meaning outside the goal set. In the contrast projection the fields are app, locale, requested command index, matched position, shared label code and per-method positive/negative choices. The [extractor](../field/locale/extract.py), [scorer](../field/locale/evaluate.py) and [second reader](../field/locale/contrast.py) are separate.

## Exclude both the target editor and its language

Across the same 266 palettes, remove all dictionary entries from the target app and all entries sharing the leading language code, including regional variants. Require exactly one label with exactly one known meaning. This left **385/3,125 present commands** resolved, down from 1,973 with other apps in the same locale. The remaining 2,740 present and 1,663 absent queries held. No wrong selection appeared. The corpus shares normalized strings, and related languages or editors may share translations. This measures dictionary coverage on existing palettes. It cannot establish the identity or effect of a live shortcut.

[Decisions](../field/locale/cross.jsonl) store app, locale and zero-based palette picks in source command order, with −1 for hold. [Counts](../field/locale/cross.json) include each editor. Run from the root with `python3 -B field/locale/cross.py > fresh-cross.jsonl 2> fresh-cross.json`.
