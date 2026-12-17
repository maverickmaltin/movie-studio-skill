---
name: movie-poster
description: "Make the movie poster for the user's trailer: key art of the star (or the whole cast) from their photos, then the real poster laid out on it at print size, with the names across the top, the tagline, the title, the release line, the stretched-out credits block at the bottom like a real one-sheet, and Made with AI. Can use a frame from the trailer instead, for free. Use for /movie-poster, \"make the poster\", \"movie poster\", \"one-sheet\", \"poster for my trailer\"."
argument-hint: "[an idea for the poster picture, or a scene to take it from]"
---

# /movie-poster

Every movie gets a poster. This skill makes the user's: a picture of the star or the whole cast, made
from their photos, with the poster laid out on it the way real one-sheets are, at 1800 by 2700 pixels
(2:3). With key art made for it, that's sharp enough to print at 12 by 18 inches.

## The tool

```bash
python3 "${CLAUDE_SKILL_DIR}/../movie-trailer/studio.py" poster
```

It's the `/movie-trailer` tool. If `${CLAUDE_SKILL_DIR}` isn't filled in, it's
`~/.claude/skills/movie-trailer/studio.py`. It works on the movie they're on: the title, tagline,
genre, cast and release line come from `trailer.json` and `cast.json`. No movie yet? Start with
`/movie-trailer` or `/casting-director`.

## 1. The picture

Two ways:

- **Key art made for the poster** (best). The prompt is the `poster` part of `shots.json` (run
  `studio.py shots` if it's not there): the star, or the whole cast together, heroic, in the genre's
  look, with the top and bottom kept dark and empty for the words. Want a different picture? Put it
  in `trailer.json` as `"poster": "the cast on a rooftop at dawn, the city burning behind them"` and
  run `shots` again. Make it with Higgsfield (about a credit: price it and ask), following step 10 in
  `filming.md`, or in ChatGPT or Gemini with the cast photos attached. Save it in the movie folder as
  `poster-art.png`.
- **A frame from the trailer, free:** `studio.py poster --frame 4` takes the middle of scene 4, or
  `--frame 4@1.5` the moment 1.5 seconds in. The scene has to be filmed (or have its still). A tall
  trailer (9:16) works best for this. A wide one loses its sides, and the tool says so. A video
  frame is small, so this poster is for phones: the tool says when a print would look soft.

Any other picture works too: `studio.py poster --art ~/Desktop/photo.jpg`. The tool remembers it
(`"poster_art"` in `trailer.json`), so after that plain `poster` uses it.

## 2. Make it

Run `poster`. On the picture it puts:

- the cast's names across the top, the way real posters bill the stars;
- the tagline;
- the title, as big as it fits, on one, two or three lines, in the genre's font;
- the release line in the genre's colour (`"release"` in `trailer.json`: "COMING SOON" unless they
  change it, say to "DECEMBER 25" or "IN THEATERS NEVER");
- the credits block, the tall squeezed-up lettering at the bottom of every real poster, with the
  cast, "Casting by Claude" and their name as the director (`"director"` in `trailer.json`);
- "Made with AI" at the very bottom.

It darkens the top and bottom of the picture so the words read on anything. It saves `poster.jpg` in
the movie folder.

## 3. Check it

Open it with the `OPEN IT` line, and look at it yourself first:

- every name spelled right;
- the title clear of faces (if a face sits under the title, make new key art with the faces higher,
  or pick another frame);
- nothing important cut off at the sides;
- every face is the person it should be.

Then show them. To change the words, edit `trailer.json` (`tagline`, `release`, `director`, `studio`)
or `cast.json` and run `poster` again. It takes a second, and it doesn't cost anything.

## The lines it won't cross

- **Only faces with a yes**, adults only, never a celebrity (see `filming.md`).
- **"Made with AI" stays on.**
- **Their own movie:** no real film's title, artwork, logo or studio name.

The last line is the question: **want any of the words changed, or a different picture?**
