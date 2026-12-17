---
name: movie-trailer
description: "Write a whole movie trailer starring the user, scene by scene, from one selfie and an idea: the title, the genre, every shot, the voiceover, the title cards and the music cues, timed to the second, with a storyboard page to see it. Then it takes them through filming it, the sound and the poster, to a finished trailer. Use for /movie-trailer, \"make me a movie trailer\", \"I want to be in a movie\", \"trailer starring me\", \"write a trailer\", \"turn my selfie into a movie\"."
argument-hint: "[a selfie, and an idea: the kind of movie, or just a vibe]"
---

# /movie-trailer

The user's own movie trailer, with them as the star, from one selfie. This skill is the writer: it
turns their idea into a real trailer, scene by scene, timed to the second, the way studios cut them.
Then it walks them through the rest, with the other skills in this pack, to a finished `trailer.mp4`
and a poster.

## The tool

```bash
python3 "${CLAUDE_SKILL_DIR}/studio.py" new "Last Call" --genre action
```

If `${CLAUDE_SKILL_DIR}` isn't filled in, it's `~/.claude/skills/movie-trailer/studio.py`. All five
skills use this tool. It remembers the movie they're on, so the other skills pick it up without
asking. Each movie gets its own folder in `~/Movies/Movie Studio/` (the `FOLDER` line), holding
`cast.json`, `trailer.json` and everything that gets made.

How the scenes get filmed, and whose faces can be used, is in `filming.md` in this folder. Read it
before you film anything.

## 1. The idea

Ask for what you don't have, in one message:

- **A selfie.** One clear photo of their face, in good light, no sunglasses. A second from a slight
  angle and a full-length one make it more exact (up to 3).
- **The kind of movie.** `studio.py genres` lists eight, each with its own look, cards, music and
  voice: action, heist, spy, sci-fi, horror (PG-13), comedy, romcom and epic. Not sure? Ask what
  they'd love to see themselves in, and pick.
- **Something about them**, to make it theirs: their job, a thing they're always doing, a running
  joke, their dog, their car. The best trailers are built on one real detail.
- **Where it's going:** 16:9 (YouTube, a TV) or 9:16 (Reels, TikTok, Shorts).

Friends in it too? That's `/casting-director`: hand over to it.

## 2. Set it up

Run `new` with a title (make one up if they haven't: short, punchy, a movie title), the genre and
the format: `--format 9:16` for Reels, TikTok and Shorts (16:9 is the default). Then write
`cast.json` in the movie folder, with them as the star:

```json
{"people": [
  {"name": "Maya Chen", "photo": "~/Desktop/maya.jpg", "star": true,
   "character": "Vic \"Wheels\" Moreno", "role": "The Getaway Driver",
   "why": "Always late, drives like the floor is lava", "costume": "a black leather racing jacket"}
]}
```

Run `cast`. It copies the photos into `photos/`, converts iPhone photos, and warns about small ones.
Look at each photo in `photos/` yourself: one clear face, in good light. Each person's id is their
first name in lowercase (`maya`): that's what goes in a scene's `"cast"` (or `"all"`).

## 3. Write the trailer

Write `trailer.json` in the movie folder. A trailer is about 45 to 75 seconds (30 to 45 for phones),
in this shape:

1. **The studio logo** (`logo`, 3 s).
2. **Their world**: two or three calm shots that show who they are, with the first voiceover lines.
3. **The turn**: a card ("THIS SUMMER") where the beat drops (`"beat": "drop"`).
4. **It escalates**: four to six fast shots, 2 to 3 seconds each, getting bigger, with cards between.
   The star gets a hero shot with a name card (`"name_card": true`).
5. **The hush**: the music cuts out (`"hush": true`) for one spoken line: funny, or chilling.
6. **The title** (`title`), on the biggest hit.
7. **The button**: one last short shot after the title, the laugh or the scare.
8. **The end card** (`end`): the title again, the release line and the credits.

```json
{"title": "Last Call", "tagline": "The bar closes at two. They don't.", "genre": "action",
 "format": "16:9",
 "scenes": [
  {"type": "logo"},
  {"type": "shot", "cast": ["maya"], "action": "Maya stares out of a rain-streaked bar window as the clock hits 1:59",
   "place": "a neon-lit dive bar at night", "camera": "slow push-in on her face", "seconds": 3,
   "vo": "Every night, the bar closes at two."},
  {"type": "card", "text": "This summer", "beat": "drop"},
  {"type": "shot", "cast": ["maya"], "action": "Maya drifts a vintage muscle car around a corner, sparks flying",
   "seconds": 2.5, "name_card": true},
  {"type": "shot", "cast": ["maya"], "action": "Maya turns to camera, covered in dust", "hush": true,
   "line": "Who ordered the explosion?"},
  {"type": "title"},
  {"type": "end"}
 ]}
```

How to write the scenes:

- **One clear action a shot**, in one sentence: who does what, where. AI video does one strong action
  well and three at once badly. Add `place` and `camera` (a slow push-in, a tracking shot, a low
  angle) to make it look like a film.
- **Voiceover** (`vo`): short narrator lines, 4 to 10 words, in the genre's voice, about 2.5 words a
  second. The tool warns when a line won't finish before the next line, a spoken line, the quiet
  moment or the title, and when it's over 14 words.
- **Spoken lines** (`line`): one or two in the whole trailer, under 8 words. The person in the shot
  says it, with their lips moving.
- **Cards** (`card`): 2 to 5 words each, from the genre's cards or their own joke.
- **Their detail**: put it in a shot, a card or the line. That's what makes them share it.
- More keys, if they want them:
  - **The look:** `"release"` ("IN THEATERS NEVER"), `"studio"`, `"director"`, `"bars"` (letterbox
    bars), `"look"` (extra look words), `"accent"` (a colour like `"#F0A53C"`), `"resolution"`
    (`480p` for a cheap draft).
  - **Their own footage** (a shot): `"clip"` (a video file) and `"from"` (the second to start at).
    See `filming.md`.
  - **The sound:** `"sfx"` and `"sound"` (a shot's sound, and its level from 0 to 1), and for the
    whole trailer `"music"`, `"music_from"`, `"music_volume"`, `"music_by"`, `"scene_sound"` and a
    scene's `"vo_at"`. See `/trailer-sound`.
  - **The poster:** `"poster"` (what the poster art shows) and `"poster_art"` (the picture to use).
    See `/movie-poster`.

Run `script`. It checks everything, adds an `id` to each scene, prints the trailer as a timeline and
the music brief with timestamps, and makes `storyboard.html`. Fix every `WARN` you agree with. Open the
storyboard with the `OPEN IT` line, then show them the trailer as a short script: the scenes, the
voiceover and the cards. Change anything they want and run `script` again.

"Scene 13" in any message means the scene marked `#13` in the timeline: its id, not its place in the
list. A new scene gets the next free number, so the numbers needn't be in order. Never renumber
scenes once anything is made: the files are named after them (`scene-13.mp4`, `vo-13.wav`).

## 4. Make it

When they're happy with the script, take them through the rest in order, saying each step's cost
before it's made:

1. **Film it** with `/film-scenes`: the stills, then the clips, from `shots.json`.
2. **The sound** with `/trailer-sound`: the voiceover and the music, then the cut. It's saved as
   `trailer.mp4` once every shot is filmed; until then it's `trailer-preview.mp4`, with a card where
   each missing shot goes. To finish without a shot, take it out of `trailer.json`.
3. **The poster** with `/movie-poster`.

Want to check the timing first, for free? `studio.py voice --say` (on a Mac) and `studio.py cut` make
`trailer-preview.mp4` with cards where the shots will go.

## The lines it won't cross

- **Real faces only with a yes.** Their own face, or friends who agreed. Never a celebrity or public
  figure. Adults only in the pictures and the clips.
- **PG-13.** Action, chases, explosions, scares and jokes; no gore, no blood, no nudity, nothing
  hateful, and no real brands, logos or real-world events.
- **Obviously a movie.** Nothing that could pass as real footage of a real person doing something
  real. "Made with AI" stays on the end card and the poster.
- **Original.** Their own movie, not a remake of a real film, its characters or its title.

The last line is the question: **want to change anything in the script, or shall we film it?**
