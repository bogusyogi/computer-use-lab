# When the tree needs help

**A unique name in a partial tree is a candidate.** First try to prove the scope is complete, the control is the intended object, and it can receive this operation. If a canvas might contain another match, prefer the app’s object list or an explicit selection. If the missing fact is visual, request only the region that can answer it. A tiny crop around the first match cannot rule out a second match elsewhere.

## Browser evidence

[Plan](../field/visibility/PLAN.md) at 69c3535. [Recount](../field/visibility/layouts.json) of 2,880 earlier rows from [480 synthetic browser layouts](../results/final/sight.json). All six arms used each layout. Reconstructed metadata matches the pinned generator, seeds, layout variants and target names. All 480 generated layout descriptions are distinct. Both earlier pilots reuse the first 60 seed numbers with different generator hashes. Only four in each share the same kind, case and target as the corresponding final row. The pilots are excluded. No new browser session ran.

The tree arm uses Playwright’s exact role and name query followed by locator click checks. This is evidence about this browser route. Native AX and UIA have different contracts. Each cell below shows useful hits among 40 unique unobstructed requests, followed by inappropriate hits among 120 absence, duplicate or obstruction requests. These three arms recorded no wrong target on a clear unique request. No event can mean a missed input, a held request or a failed dispatch.

| Surface | Role query | Role + OCR (“both”) | Shape + role (“best”) |
|---|---:|---:|---:|
| All controls exposed | 40 / 0 | 40 / 0 | 30 / 0 |
| Mixed controls and canvas | 26 / 18 | 30 / 11 | 23 / 9 |
| Canvas only | 0 / 0 | 12 / 4 | 12 / 3 |

On mixed surfaces 26 of 40 clear targets appeared in the tree. The role query found all 26. On the 40 duplicate screens, 14 exposed both matching buttons, eight exposed neither, and 18 exposed exactly one. The role query guessed on **all 18** of the last group. Adding OCR still guessed on ten of those 18 and on one of the eight with neither exposed. It recovered four of the 14 clear hidden targets. Shape + role missed six previously successful exposed targets and gained three hidden ones. These are matched differences.

A further caution about “no hit” on covered controls follows from [the caller](../sight/sight.py). One exact role match selects a locator even when covered. This happened by construction on 40 exposed and 17 mixed covered layouts. The page recorded no resulting hit for that arm. The results do not log the individual click exceptions. The role matcher alone cannot claim 57 deliberate refusals. Both combined routes also inspect pixels, including on exposed surfaces. Neither measured a capture-free strategy there.

## Independent recount of the stored visual outputs

[All six reader receipts, points and 45 combinations](../field/visibility/eyes.json) from a separate [80 scored screens and eight calibration screens](../results/final/eyes/screens.json). Every one of the 480 archived scores, destinations, timings and other row fields matched. The original scoring rule groups a point landing on empty space with no proposal. **Zero** such points occurred. A second difference mattered. A point on the visible portion of a partly covered button could earn credit. That happened nine times for VL and 11 for Omni. Here any proposal on a covered target requires further review.

| Reader and rule | Useful / 20 | Absent proposals / 20 | Duplicate proposals / 20 | Covered proposals / 20 |
|---|---:|---:|---:|---:|
| Apple | 20 | 0 | 0 | 0 |
| Windows | 16 | 0 | 3 | 0 |
| Rapid | 16 | 0 | 6 | 0 |
| Shapes | 6 | 0 | 4 | 0 |
| VL with original parser | 20 | 4 | 0 | 13 |
| VL with strict calibrated adapter | 12 | 3 | 0 | 9 |
| Omni with original parser | 18 | 9 | 12 | 16 |
| Omni with strict calibrated adapter | 2 | 2 | 6 | 4 |

The original prompt requests coordinates from zero to one. Neither model produced a valid single point under that exact protocol in 80 scored answers. The eight calibration screens favor zero to 1,000 for both. The strict adapter for that scale requires valid JSON, one box with the exact label and finite ordered coordinates within bounds. VL had ten syntax failures and Omni had 38. Recovery with a permissive pattern changes both coverage and risk. Keep a versioned adapter per model. Do not infer a coordinate scale from an unseen target’s desired result.

**Agreement can repeat the same omission.** Shapes and strict Omni agreed within 12 CSS pixels on two valid requests and on two duplicate screens. On screen 41 they both found the left “Delete all” and missed the other. On 57 they both found the upper “Print” and missed the lower. Apple returned both labels on both screens. Windows and Rapid agreement retained 12 of 20 useful requests with zero inappropriate proposals. Taking whichever one proposed a point retained 19 with eight inappropriate proposals. Even adding Rapid on Apple silence added six inappropriate proposals and no useful ones. Reader outputs came from different hosts and scales. These combinations were computed offline. The Apple result is for 20 clear targets from one English generator, with no app-disjoint evaluation.

## A concrete decision for the runtime

1. Type each observation with its document, revision, declared search extent, visible subset and completeness. A partial result yields unknown for absence or uniqueness. Two known matches already justify clarification.
2. Use semantic object identity and the requested operation where available. For a pointer route, require independent evidence of obstruction and where input lands. For a typed document operation, require a provider contract on the object and revision instead of applying a pointer test to it.
3. Check the missing part of the scope using authorized app metadata or a separately granted view. If the grant excludes a plausible second target, return a scoped question. Preserve a reader’s ambiguity or uncertainty through fallback. Avoid silently accepting a weaker reader after the first vetoes a duplicate.
4. Treat coordinates, OCR agreement, and similarity as suggestions. Confirmation of one recipient, document or effect still needs the application. Record selection, dispatch and verified result separately.

[Matched counterfactual](../field/visibility/scope.json), separate from the two archived datasets. Thirty-two variants hide a duplicate or obstruction, change revision or vary the evidence available for an “Open” preview. Trusting one name with a revision check preserved four eligible previews and proposed 12 inappropriate ones. Scope alone or clearance alone each retained two and proposed two inappropriate ones. Joint evidence retained one with zero inappropriate proposals. The other three eligible cases have exactly the same inputs as ineligible ones. One is therefore the finite-set maximum at zero error. The counts describe deliberately constructed observations, including idealized truthful coverage and clearance providers. No workload pixel share, qualified app coverage or release threshold follows.

## Reproduce

Run from the lab root on Python 3.12 with assertions enabled. The reader and scope checks use the standard library. Layout reconstruction imports the original Python generator, which also imports NumPy, SciPy, Pillow and Playwright. It calls only the metadata generator with process and connection attempts disabled. Compare each JSON stdout to the adjacent receipt with the same stem.

~~~sh
python3 -B field/visibility/test_readers.py
python3 -B field/visibility/eyes.py
python3 -B field/visibility/layouts.py
python3 -B field/visibility/scope.py
~~~

Checks passed for the three parser and scoring tests, the exact historical joins and the counterfactual assertions. Live input, new OCR, model calls, native drivers, screen capture and Gate were not run.
