# Command retrieval: three small focused implementations

Public source only, pinned to commits. Selection is based on useful narrow mechanics, not stars. No clones or execution.

## dmenu-mac — user-defined aliases and query shortcuts
Repo: [oNaiPs/dmenu-mac](https://github.com/oNaiPs/dmenu-mac) (about 0.6 MB).
- [Alias identity + alias model](https://github.com/oNaiPs/dmenu-mac/blob/06738ecd86a65e95d19afaaebf24bca942b08b40/src/Aliases.swift#L20-L58) uses stable target identity (file path, command line, or item name), so a keyword can point at a concrete listed item.
- [AliasSearchService.search](https://github.com/oNaiPs/dmenu-mac/blob/06738ecd86a65e95d19afaaebf24bca942b08b40/src/Aliases.swift#L144-L173) promotes exact alias hits ahead of normal results, then appends targets for fuzzy alias-keyword matches using Fuse, de-duplicating by target identity. [SearchShortcutProvider](https://github.com/oNaiPs/dmenu-mac/blob/06738ecd86a65e95d19afaaebf24bca942b08b40/src/SearchShortcutProvider.swift#L19-L82) handles `keyword query` shortcuts and routes URL vs terminal actions.
- Limitation: fuzzy alias hits are appended after ordinary matches, so they can be buried in a long result list; matching only happens over user-created aliases, not inferred desktop intent.

## Kairo — hand-written fuzzy scoring for palette actions
Repo: [uwuexdeemeow/Kairo](https://github.com/uwuexdeemeow/Kairo) (about 5 MB).
- [search.rs fuzzy matcher](https://github.com/uwuexdeemeow/Kairo/blob/bd9e59ea3589e165747aee678f7afe94f09d72b8/src-tauri/src/palette/search.rs#L61-L96) scores contiguous substring hits higher (word-start and beginning bonuses), then falls back to ordered-subsequence matching; it returns matched character positions for result highlighting.
- [Task title matching / action rows](https://github.com/uwuexdeemeow/Kairo/blob/bd9e59ea3589e165747aee678f7afe94f09d72b8/src-tauri/src/palette/search.rs#L1109-L1171) reuses that matcher to pick a task for focus actions and to rank matching tasks.
- Limitation: the subsequence fallback is character-order based, not typo distance or semantic similarity; arbitrary paraphrases do not match unless they happen to share ordered characters.

## CommandDeck — bounded catalog retrieval plus fuzzy reranking
Repo: [devmobasa/CommandDeck__OLD](https://github.com/devmobasa/CommandDeck__OLD) (about 17 MB; code is split into a small catalog-search component).
- [AddFuzzyCandidatesAsync](https://github.com/devmobasa/CommandDeck__OLD/blob/e138e97693740a0d6384d2b5d241c1e58bb1d406/src/CommandDeck.Infrastructure/Storage/SqliteCatalog.FuzzySearch.cs#L7-L71) asks SQLite for candidates, scores title, searchable subtitle/metadata and path, combines lexical score with an adaptive frequency/recency boost, applies a 0.50 lexical floor, and records score contributions for explanation.
- [bounded candidate SQL](https://github.com/devmobasa/CommandDeck__OLD/blob/e138e97693740a0d6384d2b5d241c1e58bb1d406/src/CommandDeck.Infrastructure/Storage/SqliteCatalog.FuzzySearch.cs#L132-L180) limits fallback candidates to 512.
- Limitation: it is lexical retrieval with frecency, not embedding or intent matching; a relevant action with no useful title/metadata/path terms can be missed before reranking.

## Implementation leads
- Stable IDs matter: alias targets should bind to item identity, not just mutable display text.
- A useful hybrid is explicit aliases/keywords + bounded lexical candidate generation + transparent score contributions and recency.
- Keep a separate “no lexical match”/intent path if paraphrase discovery is desired; none of these three demonstrates embedding-assisted semantic action invocation.
