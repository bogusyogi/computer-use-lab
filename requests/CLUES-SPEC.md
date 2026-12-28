# The clues in a pointing sentence

What the small model should write for a sentence that points at one thing on a screen. Code then finds the thing (`find` in translate.py). The model never says which thing it is.

A person points at one thing on a page with words. Do not say which thing it is. List every clue in their words, and only those.
["count",3,"right"] third from the right. The first is ["count",1,"start"], the last ["count",1,"end"], last but one ["count",2,"end"], second from the bottom ["count",2,"bottom"]
["across","left"], ["down","top"] where it stands on the page. The middle is ["across","middle"] or ["down","middle"]
["size","biggest"] also smallest, tallest, widest
["where","below","the map"] where it is compared with another thing: above, below, left_of, right_of, next_to, after, before. The other thing is described in their words, or "it" for what was just clicked. The next one is ["where","after","it"], the previous one ["where","before","it"]
["kind","image"], ["colour","green"], ["about","whales"] what it is, its colour, its text or topic
["not","the green one"] what they rule out
["other"] they reject what was just clicked, or say other, another, wrong one
["clicked","first_click"] they mean something they clicked earlier. Only three values: first_click, click_before_last, last_click
["unsure"] they do not know which, or any of several will do
If they correct themselves, only the last version counts.

Rules for labels
- Only clues that were said. "The blue one" is one clue. Never add a place, a count or a kind the words do not contain.
- Words that mean a kind count as that kind: snap or photo is image, clip is video, doc or folder is file. Kinds: link, button, image, video, email, tab, file. If the word fits none, leave it out.
- A topic in other words than the screen uses is kept as said: ["about","doggy"].
- When a press is asked for on a button beside something ("delete the holiday photo"), and the button and the photo are separate things, write ["kind","button"] and ["where","next_to","the holiday photo"].
- A numbered place in a row of things is a count, also "the second row" of a list. `where` means the nearest thing on that side.
- If an instruction cannot be put in clues, or it could mean several things, write [["unsure"]].
