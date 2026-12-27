# What smaller tools already solved

We searched for individual problems, including menu expansion, observer cleanup, foreground tracking, virtualized controls and broken locators. Selection depended on the implementation detail and a reproducible question. We included narrow utilities, sample programs and a few particularly useful modules from larger libraries. Star counts did not enter the selection or findings.

Each link points to inspected lines at a fixed revision. The last column describes a proposed design test. Source inspection alone cannot establish that another program works on our targets. No upstream project was executed or incorporated as a dependency. Recheck licensing and platform suitability before using code.

## macOS controls and windows

| Source | What the code does | Test or adaptation |
|---|---|---|
| [sunghyun-k/axkit](https://github.com/sunghyun-k/axkit/blob/408d7b6445b7f434144363494547cd7e3130223d/Sources/AXKit/AXElement.swift#L300-L303) · [detail](https://github.com/sunghyun-k/axkit/blob/408d7b6445b7f434144363494547cd7e3130223d/Sources/AXKit/AXElement.swift#L371-L418) | A convenient children accessor falls back to an empty array. Traversal has a depth limit. | Preserve read failure and depth exhaustion separately from a verified leaf. A target one level beyond the budget must stay unknown. |
| [DevilFinger/DFAXUIElement](https://github.com/DevilFinger/DFAXUIElement/blob/938003b3171c710e23c6d1c08da7e61b892f0ba9/Classes/DFAXObserverCenter.swift#L44-L63) · [detail](https://github.com/DevilFinger/DFAXUIElement/blob/938003b3171c710e23c6d1c08da7e61b892f0ba9/Classes/DFAXObserverCenter.swift#L65-L103) | One observer can serve multiple notification registrations for a process. | Key by process generation, deduplicate registration, count consumers and reject late events after app replacement. |
| [injaneity/pi-computer-use](https://github.com/injaneity/pi-computer-use/blob/67e9e2f77643f84605b738a3198048a88e92190e/native/macos/bridge.swift#L18-L62) | The bridge gives windows opaque references and reuses an entry when the AX elements compare equal. | Reuse within one lifetime. Close and reopen the same document and require earlier handles to expire. |
| [mrpulor-gh/nuphus](https://github.com/mrpulor-gh/nuphus/blob/cabe7d1038d2f6b872e13a1e81c399566621824e/src/desktop/macos_window.rs#L142-L241) | A bounded refresh limits the scan to 256 windows per application and retains handles seen in the live set. | Keep a coverage marker per provider. Test a stalled process alongside a responsive one. Never retire every window after a partial pass. |
| [sasheenmusic/WindowTiler](https://github.com/sasheenmusic/WindowTiler/blob/5a93abff51406ca767f1c7f27d7071d7a28d8613/Sources/WindowTilerApp/PresetWindowService.swift#L100-L180) · [detail](https://github.com/sasheenmusic/WindowTiler/blob/5a93abff51406ca767f1c7f27d7071d7a28d8613/Sources/WindowTilerApp/PresetWindowService.swift#L180-L280) | Layout presets separate capture of display-relative slots from restoration work. | Use display-relative positions as hints. Swap two documents in identical windows and verify that neither inherits the other's authority. |

## Windows controls and windows

| Source | What the code does | Test or adaptation |
|---|---|---|
| [jacking75/DesktopTestDriver](https://github.com/jacking75/DesktopTestDriver/blob/64ae9fd2a0b411f0fcef2caf64add35257c4fb23/src/Core/UiaAutomation.cs#L409-L429) · [detail](https://github.com/jacking75/DesktopTestDriver/blob/64ae9fd2a0b411f0fcef2caf64add35257c4fb23/src/Core/UiaAutomation.cs#L626-L628) · [detail](https://github.com/jacking75/DesktopTestDriver/blob/64ae9fd2a0b411f0fcef2caf64add35257c4fb23/src/Core/UiaAutomation.cs#L39-L51) | The driver finds an item through its container, gives it a virtual ID and exposes a separate realization operation. It selects cached properties by task. | Use three states. Located, realization requested, independently rebound. Recycle the row during realization. |
| [Jeomon/Windows-Use](https://github.com/Jeomon/Windows-Use/blob/979be6c32b7ac2ef448f01539b95aa36bbd204a7/windows_use/uia/patterns.py#L518-L530) · [detail](https://github.com/Jeomon/Windows-Use/blob/979be6c32b7ac2ef448f01539b95aa36bbd204a7/windows_use/uia/patterns.py#L1971-L1985) | A thin pattern wrapper waits a configured interval after Realize. | Delay the provider past the wait. Require fresh matching identity and availability before continuing. |
| [amnweb/icon-extractor](https://github.com/amnweb/icon-extractor/blob/ca387069e03f6cf1e8f50fada271f1d90c1b2bc2/main.py#L35-L48) · [detail](https://github.com/amnweb/icon-extractor/blob/ca387069e03f6cf1e8f50fada271f1d90c1b2bc2/main.py#L54-L70) | A foreground callback reads current foreground state. The hook registration spans a broad range of events. | Resize another window without changing focus. Count callback volume separately from actual foreground changes. |
| [go-vgo/robotgo](https://github.com/go-vgo/robotgo/blob/5b29aa8af18be44f1d64dfe3ee8265fb535b7ac7/win/window.go#L37-L63) · [detail](https://github.com/go-vgo/robotgo/blob/5b29aa8af18be44f1d64dfe3ee8265fb535b7ac7/win/window.go#L153-L169) | The helper shares its enumeration callback and restores an iconic window before requesting foreground activation. | Report restore and activation separately. Reject first-window-by-PID selection if there are two document candidates. |


## Desktop menus and foreign windows

| Source | What the code does | Test or adaptation |
|---|---|---|
| [hardpixel/gnome-hud](https://github.com/hardpixel/gnome-hud/blob/e9a1f87373ff7a8fb5b3b358679ac51b4f9b4e16/gnomehud/utils/menu.py#L45-L65) | GTK exports separate app and window action paths. The HUD routes by prefix. | Keep action group, owner and argument type. Our Mousepad test found eight parameterized actions. A name alone cannot invoke those correctly. |
| [sixrapid/rofi-hud](https://github.com/sixrapid/rofi-hud/blob/a0c4d6fead6a7cf00ac819a1000b8cc07fe095f9/rofi-hud.py#L223-L231) | The walker sends an opened event or calls AboutToShow to populate certain empty branches. | Separate passive enumeration from interaction. Represent lazy menus as unresolved until authorized. |
| [mrlotfi/kde-appmenu-hud](https://github.com/mrlotfi/kde-appmenu-hud/blob/49d219e83d122308f2f94b4c36ab2f382fbe5816/appmenurunner.cpp#L155-L163) · [detail](https://github.com/mrlotfi/kde-appmenu-hud/blob/49d219e83d122308f2f94b4c36ab2f382fbe5816/appmenurunner.cpp#L479-L485) | The runner retains the previous menu when the newly active window lacks one. It can request menu population. | An overlay may need the previous app for search. Revalidate the recipient before sending anything after the overlay closes. |
| [ifreund/ltoplevels](https://github.com/ifreund/ltoplevels/blob/015b1e785df82b903323c79ada08df30338f1f04/ltoplevels.zig#L81-L96) | A short Wayland listing client collects state flags. It ignores done and closed in this handler. | A continuous observer must replace old flags, fence completed batches and retire closed objects. Test minimize followed by restore. |
| [mfxbe/ToplevelIt](https://github.com/mfxbe/ToplevelIt/blob/b9754815e7ab4655d73373269a2c53a2b05b1bbe/src/toplevelit_manager.c#L102-L121) | A manager forwards opened, changed and closed signals for registered windows. | Disconnect per-window subscriptions on removal. Inject close during initial enumeration and reject a late change. |

Three reports explain why the tests matter. A [GTK submenu report](https://github.com/mrlotfi/kde-appmenu-hud/issues/1) describes a top-level File menu with no descendants. A [Qt report](https://github.com/sixrapid/rofi-hud/issues/1) describes a lookup failure. A [request for actions outside a menubar](https://github.com/hardpixel/gnome-hud/issues/5) argues for querying commands directly. These are historical reports. They establish neither current defects nor rates.

## Partial trees and recovery

| Source | What the code does | Test or adaptation |
|---|---|---|
| [jf2048/spinspector](https://github.com/jf2048/spinspector/blob/655a3bd6e02a995e9f20208b24e7a3239a01facd/src/overview.rs#L90-L103) | A small Rust inspector builds child proxies using both bus destination and object path. | Do not key by object path alone. Cap depth and work. Cross a provider boundary where both peers reuse the same path. |
| [Borodin-Atamanov/atspi-tree-dump](https://github.com/Borodin-Atamanov/atspi-tree-dump/blob/fb722b637992560cfdff460531af2cd67adce0a6/atspi_dump_json.py#L122-L143) | The dumper marks truncation on deadline but can continue over individual child failures. | Record a hole at each failed child. Check absence only over the successfully covered region. |
| [nishimotz/atspi-thread](https://github.com/nishimotz/atspi-thread/blob/3584a885e9b1076fb6098cf0b304a505119fae8e/scripts/06_check.py#L17-L39) | A diagnostic checks names, placeholders and generic roles with actions that cannot be focused. | Keep action support and focusability independent. Verify which relation actually labels an element. |
| [StarShadow606/atspi-watcher](https://github.com/StarShadow606/atspi-watcher/blob/f24d14876bafe48a73463673ff49150668755d3e/linux/atspi_watcher.py#L164-L180) | A watcher checks nearby markers to suggest a card or image needs vision. | Treat an image placeholder as a clue about missing evidence. Keep capture permission independent. Include a nearby unrelated image to measure over-triggering. |
| [CromFr/gtk-hud](https://github.com/CromFr/gtk-hud/blob/4ae5740a19ce0a340f286e5f2a5064010470a289/source/search.d#L44-L62) | A small search routine gives consecutive letters and capitals explicit weight. | Test abbreviations against translated, punctuation-heavy labels. Expose the matched pieces and never treat a score as authorization. |
| [AxeForging/playwright-smart-locators](https://github.com/AxeForging/playwright-smart-locators/blob/8769135a1073d6812d70a7e71e50ac9452019731/src/index.ts#L45-L67) | A locator helper caches a pre-action DOM under a normalized URL following a successful call. | Test two accounts on the same URL. Keep approved structural landmarks under separate scopes. A successful call alone cannot validate the business outcome. |


## Command retrieval

| Source | What the code does | Test or adaptation |
|---|---|---|
| [oNaiPs/dmenu-mac](https://github.com/oNaiPs/dmenu-mac/blob/06738ecd86a65e95d19afaaebf24bca942b08b40/src/Aliases.swift#L20-L58) · [detail](https://github.com/oNaiPs/dmenu-mac/blob/06738ecd86a65e95d19afaaebf24bca942b08b40/src/Aliases.swift#L144-L173) | Aliases bind to a target identity. Exact aliases are promoted and duplicates suppressed. | An approved alias should resolve to a capability and scoped target, never an unvalidated command string. Change the label and then change the underlying owner. Only the former can retain the mapping. |
| [uwuexdeemeow/Kairo](https://github.com/uwuexdeemeow/Kairo/blob/bd9e59ea3589e165747aee678f7afe94f09d72b8/src-tauri/src/palette/search.rs#L61-L96) · [detail](https://github.com/uwuexdeemeow/Kairo/blob/bd9e59ea3589e165747aee678f7afe94f09d72b8/src-tauri/src/palette/search.rs#L1109-L1171) | The palette scores word boundaries and matching runs and breaks certain ties by age. | Show why a suggestion matched. Require clarification for two equal consequential candidates even if one is older. |
| [devmobasa/CommandDeck__OLD](https://github.com/devmobasa/CommandDeck__OLD/blob/e138e97693740a0d6384d2b5d241c1e58bb1d406/src/CommandDeck.Infrastructure/Storage/SqliteCatalog.FuzzySearch.cs#L7-L71) · [detail](https://github.com/devmobasa/CommandDeck__OLD/blob/e138e97693740a0d6384d2b5d241c1e58bb1d406/src/CommandDeck.Infrastructure/Storage/SqliteCatalog.FuzzySearch.cs#L132-L180) | A local SQLite catalog limits fuzzy candidates and scores title, metadata and path before an adaptive boost. | Measure shortlist recall before reranking. Put a relevant action beyond the bound and verify a truncated search cannot claim absence. |

## What changed in the design

- Preserve partial coverage down to failed child ranges. A provider error cannot silently become a complete, empty answer.
- Keep passive queries separate from activation that populates a lazy menu. A scheduled task must never expand it on its own.
- Bind every command to its provider, owner generation, group, recipient, action and argument type. The last active app may be a useful search scope while an overlay is open. Its previous authorization cannot follow the overlay.
- Separate shell visibility, activation, keyboard focus and effective subject. A newly foreground window never automatically becomes the target.
- Treat a learned alias as a pointer to a capability. Do not store raw UI text or entire pages to repair locators.

The [local rules](tests/map_rules.py) and [regression cases](tests/test_map_rules.py) exercise partial reads, cycles, overlapping provider paths, missing fields and changes to live command scope. The native trials and retrieval comparisons remain separate evidence from these source-derived tests.

