---
name: casting-director
description: "Turn the user's friends into the cast of an action movie: from their photos and one thing about each of them, it casts every one in a role that fits who they really are (the getaway driver who's always late, the hacker who fixes everyone's Wi-Fi), with a character name, a signature line and a costume, as a cast sheet. Then it makes a full action movie trailer starring all of them, every friend with a hero shot and a name card, plus the poster. Use for /casting-director, \"cast my friends\", \"put my friends in a movie\", \"group chat movie\", \"trailer with my friends\"."
argument-hint: "[photos of your friends, and one thing about each of them]"
---

# /casting-director

The user's whole group chat becomes the cast of an action movie. This skill reads who each friend
is, from what the user says about them, and casts them in the role they were born to play. Then it
writes and makes a full action trailer starring all of them, with every friend getting their own hero
shot and name card, and the poster to go with it.

## The tool

```bash
python3 "${CLAUDE_SKILL_DIR}/../movie-trailer/studio.py" cast
```

It's the `/movie-trailer` tool. If `${CLAUDE_SKILL_DIR}` isn't filled in, it's
`~/.claude/skills/movie-trailer/studio.py`. How the scenes get filmed, and whose faces can be used,
is in `filming.md` in the movie-trailer folder. Read it before you film anything.

## 1. The cast list

Ask for what you don't have, in one message:

- **A photo of each friend**: one clear face each, in good light, no sunglasses. Group photos don't
  work: one person a photo (crop them out if you have to).
- **Their names**, as they'd want them on a poster.
- **One thing about each**: what they're like, what they're always doing, the running joke about
  them. This is what the casting is built on. "Always late." "Has a spreadsheet for everything."
  "Will fight a goose." The more specific, the better the role.
- **Who's the star?** Usually the user. Are they in it themselves? Then their photo too.
- **Did everyone say yes** to being in it? Ask once. Anyone who hasn't stays out of the pictures.

Two to eight people works best. More than eight: pick the eight for this movie, or make a sequel. The
genre is action, unless they ask for another (`studio.py genres` lists eight).

## 2. Cast them

Start the movie: `studio.py new "Title" --genre action` (make up a title from the group's joke if
they don't have one: short, punchy, a movie title). Add `--format 9:16` if it's for Reels, TikTok or
Shorts; 16:9 is the default. Then cast each person.

**Cast from who they are, never from how they look.** The role comes from what the user said about
them and the jokes, not from their photo. Nothing about weight, height, skin, race, age, attractiveness,
disability, or anything else about their body, ever, even as a joke. The photo is only so their face
is in the movie.

For each person, decide:

- **`role`**: the part they play. `studio.py genres action` lists the classic ones (the Leader, the
  Getaway Driver, the Hacker, the Muscle, the Wildcard, the Inside Man, the Rookie, the Mentor, the
  Double Agent, the Villain), or invent one that fits better. One person, one role: no two the same.
  The friend everyone suspects of something makes a perfect Double Agent.
- **`character`**: their movie name, a twist on their real one or their joke ("Vic 'Wheels' Moreno").
  Keep their real name with a nickname in quotes (`Maya \"Wheels\" Chen`) and the name card reads
  MAYA CHEN, as "WHEELS".
- **`why`**: one line on why it's them, from the joke ("Always late, drives like the floor is lava").
  This is what makes the group chat lose it.
- **`line`**: their one-liner, in character, under 8 words.
- **`costume`**: what the role wears (a leather jacket, a tweed suit with a clipboard), chosen by the
  role, never to make fun of them.
- **`star`**: true for the lead.

Write it all into `cast.json` in the movie folder:

```json
{"people": [
  {"name": "Maya Chen", "photo": "~/Desktop/maya.jpg", "star": true, "character": "Vic \"Wheels\" Moreno",
   "role": "The Getaway Driver", "why": "Always late, drives like the floor is lava",
   "line": "Seatbelts. Now.", "costume": "a black leather racing jacket"},
  {"name": "Sam Patel", "photo": "~/Desktop/sam.jpg", "character": "Doc Ledger", "role": "The Mastermind",
   "why": "Plans every group trip down to the minute", "line": "I had a spreadsheet for this.",
   "costume": "a rumpled tweed suit with a clipboard"}
]}
```

Run `cast`. It copies every photo into `photos/` (iPhone photos too), warns about small ones, and
makes `cast.html`: the cast sheet, every friend's photo with their name, character, role, the reason
and their line. Look at each photo in `photos/` yourself first (one clear face, the right person).
Open the sheet with the `OPEN IT` line, then show it to them as the big reveal: "Here's your cast."
Recast anyone they want and run `cast` again.

Each person's id is their first name in lowercase (`maya`, `sam`): that's what goes in a scene's
`"cast"`, or `"all"` for everyone. If two people share a first name, the second one's id is their
full name (`sam-patel`): the `CAST` line shows it.

## 3. The trailer

Write `trailer.json`, following "Write the trailer" in the movie-trailer `SKILL.md` (the shape, the
shots, the voiceover and the keys), with the whole cast in it:

- **Every friend gets a hero shot**: them alone, doing the thing their role does, with
  `"name_card": true`, so their name and character come up on screen like a real trailer.
- **The crew shot**: the cast walking toward the camera in slow motion as something explodes behind
  them. Faces come out best with four or fewer in a shot, so with more than four, make two crew shots
  (or one wide one). The tool warns when a shot has too many.
- **Their jokes on screen**: a card, a line, a shot built on the thing the user said about them.
- **One spoken line** in the hush before the title, from their `line`.
- **The star** gets the big moments: their own reveal, and the last word (the line in the hush, or
  the button after the title).
- About 45 to 75 seconds for a group of four (30 to 45 for phones).

Run `script`. Fix the `WARN` lines you agree with: it flags anyone who isn't in a shot, a star in
fewer than two, voiceover lines that won't fit, and shots with too many people. Open the storyboard,
show them the script, and change anything they want.

## 4. Make it

Then take them through the rest, in order, saying each step's cost and waiting for a yes:

1. **Film it** (`/film-scenes`): the stills, checked face by face (with a cast, check that nobody's
   face went onto someone else), then the clips.
2. **The sound and the cut** (`/trailer-sound`): the narrator, the music, then `trailer.mp4`.
3. **The poster** (`/movie-poster`): the whole cast, with every name across the top.

The finished trailer is `trailer.mp4` in the movie folder, with `poster.jpg` and `cast.html` next to
it. (Until every shot is filmed, the cut is `trailer-preview.mp4`, with a card where each missing
shot goes.) Remind them to send it to the group before it goes anywhere else: everyone in it should see it
first, and anyone who wants out comes out.

## The lines it won't cross

- **Everyone in it said yes.** Adults only in the pictures and the clips. Never a celebrity or anyone
  who didn't agree.
- **Roles from personality, never looks.** No jokes about anyone's body, race, age, disability or
  appearance, in the casting, the lines, the costumes or the cards.
- **Funny, not cruel.** The jokes are the kind the person would laugh at too. Nothing that could
  embarrass someone outside the group, or get them in trouble: no real crimes, no real workplaces or
  exes, nothing that could pass as real.
- **PG-13**, and "Made with AI" stays on.

The last line is the question: **want to recast anyone, or shall we write the trailer?**
