# What a spoken request should turn into

One line per request, tab separated: `id`, `talk`, `said`, `steps`. Lines with the same `talk` are said one after another by one person.
`steps` is a JSON list. Each step is `[verb]` or `[verb, argument]`.

| Verb | Argument | Example |
|---|---|---|
| open_app | name of the app, lower case | `["open_app","notes"]` |
| open_browser | none. For "the browser", "a browser", "the internet" | `["open_browser"]` |
| go | web address without https or www | `["go","wikipedia.org"]` |
| search | what to look for, lower case | `["search","moon landing"]` |
| click | which one: a number, or -1 for the last | `["click",1]` |
| back, forward, reload | none | `["back"]` |
| new_tab, close_tab | none | `["new_tab"]` |
| switch_tab | a number, or -1 for the last | `["switch_tab",2]` |
| scroll | up or down | `["scroll","down"]` |
| type | the text | `["type","hello"]` |
| copy, paste, undo, screenshot, new_item | none. new_item is a new note, document or message | `["copy"]` |
| volume | up, down or mute | `["volume","down"]` |
| agent | none. The request needs understanding, knowledge or a look at the screen | `["agent"]` |
| nothing | none. Ordinary talk, or an instruction not to act | `["nothing"]` |

If a person corrects themselves, only the corrected request counts. If any part of a request needs the agent, the whole request is `[["agent"]]`.
