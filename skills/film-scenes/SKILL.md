---
name: film-scenes
description: "Film every scene of the user's movie trailer with their face in it (and their friends'): a still of each shot from their photos first, checked face by face, then each shot as a real video clip with Seedance 2.5, with the action, the camera move, the sound and any spoken line, ready to cut. Works with Higgsfield, with other AI apps, or with their own phone footage. Use for /film-scenes, \"film the scenes\", \"make the shots\", \"film my trailer\", \"make the video clips\"."
argument-hint: "[which scenes, or all of them]"
---

# /film-scenes

Every shot in the trailer, filmed with the cast's real faces. A shot starts as a still made from
their photos, because a still costs about a credit and it's where you catch a face that's wrong.
Then the still becomes the first frame of a video clip, with the cast's photos as references, so
the face holds through the motion.

## The tool

```bash
python3 "${CLAUDE_SKILL_DIR}/../movie-trailer/studio.py" shots
```

It's the `/movie-trailer` tool. If `${CLAUDE_SKILL_DIR}` isn't filled in, it's
`~/.claude/skills/movie-trailer/studio.py`. It works on the movie they're on (`studio.py status`
says which). No trailer written yet? Start with `/movie-trailer`, or `/casting-director` for a cast
of friends.

Read `filming.md` in the movie-trailer folder before you film anything: it has the exact steps, the
reference photo order, the checks and the prices.

## 1. The shot list

Run `shots`. For every shot it writes, into `shots.json` in the movie folder:

- **a still**: the prompt (the action, the place, the camera, each person by reference photo number,
  their costume, the genre's look), the photos, the shape, and the file name;
- **a clip**: Seedance 2.5 settings (starting from the still, the photos as references, the length,
  the resolution, sound on), the prompt with the motion, the sound and the spoken line, and the file
  name;
- the voice lines, the music and the poster picture, for `/trailer-sound` and `/movie-poster`.

Each `SHOT` line says the clip length, how much of it is used, and who's in it. Clips are made at
least 4 seconds long and trimmed in the cut. `--no-stills` skips the stills and films straight from
the photos: cheaper, but the faces are less exact.

## 2. Price it and ask

Run the estimates in `filming.md`, add them up and ask once, with the number: "Film all 7 scenes with
Higgsfield? It costs about 200 credits." Give the cheaper way too: a 480p draft (`"resolution":
"480p"` in `trailer.json`, then `shots` again) is less than half the price. Nothing gets made until
they say yes.

No Higgsfield? Give them the plain steps in `filming.md` for ChatGPT or Gemini and their video app,
one scene at a time, or let them film some shots for real on their phone.

## 3. The stills, then the clips

Make all the stills first (step 4 in `filming.md`), and check every one before anything else:

- **every face is clearly the same person as their photo.** This is the check that matters. A face
  that's off gets redone now, for a credit, not later as a clip;
- the right people in it, in the costume and the place the scene asks for;
- no text, logos or watermarks, no extra fingers, nothing melted;
- it looks like the moment in the scene.

Show the stills side by side with a line on each, and ask before redoing any. Then make the clips
from the stills (step 6), all at once with the batch tool, and save each as `scenes/scene-02.mp4`
and so on.

## 4. Check the footage

Run `check`. For every scene it says the clip's length, shape and sound, and what's wrong:

- a clip shorter than the scene needs: its last frame freezes at the end;
- the wrong shape: it gets cropped to fit;
- a talking scene with no sound: the line won't be heard, so remake it with sound or record the line.

It makes `contact.jpg`, a frame from every scene in one picture. Look at it, and watch the hero shots
and the talking ones. Redo a clip when a face drifts away from the person, the action doesn't happen,
a line comes out wrong or garbled, or there's text on screen. Ask before each redo.

It also updates `storyboard.html`, now with the clips in it.

## 5. Next

When every scene is in, it's on to the sound: `/trailer-sound` adds the voiceover and the music, and
cuts the trailer. Want to see it now? `studio.py cut` cuts it with whatever sound is there.

## The lines it won't cross

- **Only faces with a yes**, adults only, never a celebrity. See "Whose faces" in `filming.md`.
- **PG-13 and obviously a movie:** no gore or nudity, no real brands, no footage that could pass as
  real.
- **No credits without a yes** to the cost, and a new yes for every redo.

The last line is the question: **want me to redo any shot, or shall we add the music and the
voiceover?**
