# Which one does the person mean?

One JSON object per line:

```json
{"id":"p001","screen":[{"n":1,"kind":"link","text":"Moon landing","colour":"blue","x":40,"y":100,"w":300,"h":24}],"before":[{"did":"click","n":1}],"said":"No, the other one.","want":2}
```

- `screen` lists 2 to 8 things in reading order. `kind` is one of link, button, image, video, email, tab, file. `colour` is one of red, orange, yellow, green, blue, purple, pink, brown, black, white, grey. `x`, `y`, `w`, `h` are pixels on a 1200 by 800 page, from the top left. Things do not overlap.
- `before` is what was just done, oldest first: `{"did":"click","n":2}` or `{"did":"undo"}`. It may be empty.
- `said` is what the person says, as speech recognition writes it.
- `want` is the `n` of the thing meant, or `"ask"` when a careful assistant could not be sure and should ask back.

Optional: `"undo"` is `false` when the press is one that cannot be taken back (send, delete, pay, submit, sign out without saving), else `true`.
