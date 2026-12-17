---
name: trailer-sound
description: "Add the music and the voiceover to the user's movie trailer and cut it together: a deep trailer narrator for every voiceover line, trailer music written to the cut (the build, the drop, the silence, the big hit on the title), the shots' own sound and spoken lines, the music dropping under the voice, and the whole mix at streaming loudness, as one finished trailer.mp4. Use for /trailer-sound, \"add the music\", \"add the voiceover\", \"trailer voice\", \"cut the trailer\", \"put it together\"."
argument-hint: "[narrator voice or music ideas, or your own track]"
---

# /trailer-sound

Half of a trailer is the sound: the narrator, the music building to the drop, the hard silence before
the last line, and the hit on the title. This skill makes the voiceover and the music for the user's
trailer, then cuts every scene, card and sound together into `trailer.mp4`.

## The tool

```bash
python3 "${CLAUDE_SKILL_DIR}/../movie-trailer/studio.py" cut
```

It's the `/movie-trailer` tool. If `${CLAUDE_SKILL_DIR}` isn't filled in, it's
`~/.claude/skills/movie-trailer/studio.py`. It works on the movie they're on. The ways to make the
voice and the music, with Higgsfield or without, are in `filming.md` in the movie-trailer folder
(steps 8 and 9).

## 1. The voiceover

Every scene with `"vo"` in `trailer.json` gets a line, saved as `sound/vo-02` plus any audio ending
(`.mp3`, `.m4a`, `.wav`), where 02 is the scene's id. Three ways, best first:

- **A real narrator voice with Higgsfield.** Pick a deep, gravelly trailer voice with `list_voices`,
  then make every line from the `voice` part of `shots.json` (run `studio.py shots` if it's not
  there). Under a credit a line: price them and ask.
- **Their own voice.** They record each line on their phone, in their best trailer voice, and save it
  as `sound/vo-02.m4a` and so on. Often the funniest option.
- **A free draft:** `studio.py voice --say` on a Mac reads every line in the Mac's own voice, made
  deeper and slowed to the genre's narrator pace, as `sound/vo-02.wav`. It sounds robotic, so it's
  for checking the timing, not for the final cut. `--voice` picks another Mac voice, `--rate` the
  pace in words a minute, `--redo` makes the lines again. It says `TOO LONG` when a line runs into
  the next thing.

`studio.py voice` lists which lines are done. The newest file for a line wins, so a better take just
goes in on top.

**Spoken lines** (`"line"` in a shot) come from the clip itself: Seedance makes the person say it. If
it comes out wrong, they can record it as `sound/line-08.m4a` (the scene's id), and the cut uses the
recording instead.

## 2. The music

`studio.py script` printed the music brief: the genre's sound, and the timestamps for the build, the
drop, the silence and the final hit on the title, to the second. Three ways:

- **Made to the cut with Higgsfield:** the `music` part of `shots.json` (model
  `elevenlabs_music_v2_5`, the brief, the length, instrumental). About 9 credits a minute: price it and
  ask. Save it as `sound/music.mp3`.
- **A track they have the rights to** (their own, or from a library they pay for or a free one):
  set `"music": "~/Music/track.mp3"` in `trailer.json`. `"music_from": 12` starts it 12 seconds in,
  to line its drop up with the trailer's.
- **Any AI music app**, with the brief.

Never use a song they don't have the rights to if the trailer's going online: it can get the video
muted or taken down.

The end card credits it: "MUSIC BY AI" for music made for the trailer, and nothing for their own
track. Set `"music_by"` to the artist ("music_by": "The Midnight Owls") to credit them, or to `""`
to leave the credit out.

## 3. Cut it

Run `check` first: it lists any missing voice line, and whether the music is long enough. Then `cut`.
It:

- cuts every shot to its length, with name cards on the hero shots, and makes the cards in the
  genre's fonts;
- puts each voice line at its scene, and the spoken lines;
- sets every sound to a standard loudness first, so nothing's too quiet or too loud;
- drops the music under the voice and brings it back between lines, cuts it out on the `"hush"`
  scenes, and fades it out at the end;
- brings the whole mix to streaming loudness (-14 LUFS) without clipping.

It saves `trailer.mp4`, and `trailer-frames.jpg`, a frame from every scene. While some shots aren't
filmed yet it's `trailer-preview.mp4` instead, with a card where each one goes: film them, or take
them out of `trailer.json`, and cut again for the finished `trailer.mp4`. Look at the frames, then
watch it with sound before you show it. The `SOUND` line lists what's in the mix (the voice lines,
the scene sound and its level, the music and where it starts) and how loud it came out.

Change the mix in `trailer.json` and cut again (it takes seconds):

- `"scene_sound"`: how loud the shots' own sound is under everything, 0 to 1 (0.5 to start);
- `"sound"` on a single shot: that shot's own sound, 0 to 1 (1 for a big explosion);
- `"music_volume"`: the music, 0 to 2 (1 to start);
- `"vo_at"` on a scene: when its voiceover starts, in seconds from the start of the scene (0.25).

## 4. Next

The trailer's done. Then `/movie-poster` for the poster. Share it with everyone in it before it goes
anywhere public.

## The lines it won't cross

- **No credits without a yes** to the cost.
- **Only music they have the rights to.**
- **No real person's voice** cloned or copied, unless it's their own and they said yes. The narrator is
  a stock voice.

The last line is the question: **how does it sound: want anything louder, quieter or re-voiced, or
shall we make the poster?**
