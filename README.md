# The Movie Studio skill

**Turn Claude into your own movie studio. It makes you the star of your own movie trailer from one
selfie.** It's completely free, and it's not just one skill. It's 5 of them, and every one does a
different job:

- **It writes the whole trailer, scene by scene.** Your idea becomes a real trailer, timed to the
  second: every shot, the narrator's lines, the title cards, the beat drop and the big hit on the
  title, with a storyboard to see it.
- **It films every scene with your face in it.** Each shot is made from your photos, checked face by
  face, then turned into a real video clip with Seedance 2.5, with the action, the camera move, the
  sound and your spoken line.
- **It adds the music and the voiceover.** A deep trailer narrator, music written to the cut, the
  music dropping under the voice, and the whole thing cut together into one finished trailer.
- **It makes the movie poster.** Your face, the title, the names across the top and the tall
  squeezed-up credits at the bottom, like a real one-sheet, at print size.
- **The casting director.** Upload photos of your friends and it casts every one of them in the
  movie, from who they really are (the one who's always late is the getaway driver). Your whole group
  chat becomes the cast of an action movie, and it makes the full trailer starring all of them.

Free and MIT, no API key. **Your photos stay in your chat, and no credits get spent, until you say
yes.** Filming the scenes uses AI video credits (on Higgsfield, or the video app you like): it tells
you the cost first. Everything else is free.

## Install in 30 seconds

1. Open the **Claude desktop app** and choose **Code**. Under the message box, keep **Local** picked
   and choose a folder.
2. Paste this in and press Enter:

```
https://github.com/maverickmaltin/movie-studio-skill
Install this skill, then confirm /casting-director works.
```

Just the link and "install this skill" works too. Then start a new Code chat and type
`/movie-trailer`.

You need a paid Claude plan (Pro or higher), because the Code tab isn't on the Free plan. It has to
be **Code**: pasting the link into a normal chat doesn't install anything.

### What "install this skill" does

It puts the 5 skill folders in `~/.claude/skills/`, where Claude Code finds your skills in every
session. On a Mac, Linux, or Windows with Git Bash, that's one command, and it doesn't need Git:

```bash
mkdir -p ~/.claude/skills && cd ~/.claude/skills && curl -fsSL https://github.com/maverickmaltin/movie-studio-skill/archive/refs/heads/main.tar.gz | tar -xz && cp -R movie-studio-skill-main/skills/* . && rm -rf movie-studio-skill-main && ls -d movie-trailer film-scenes trailer-sound movie-poster casting-director
```

It downloads this repo, copies the 5 skill folders across, deletes the download and lists what's
installed: `movie-trailer`, `film-scenes`, `trailer-sound`, `movie-poster` and `casting-director`.
To check the tools work:

```bash
python3 ~/.claude/skills/movie-trailer/studio.py doctor
```

It lists what your computer has, and ends with `READY` when everything's there. If it says ffmpeg is
missing, it gives the one command to install it (below). Claude, if you're installing this for
someone: first check whether `~/.claude/skills/` already has a folder with one of those 5 names
that isn't from this pack, and ask before replacing it. Then run those two commands, install ffmpeg
if `doctor` asks for it (tell them first), and tell them to type `/movie-trailer` in a new Code chat,
or `/reload-skills` in this one.

After that:

- **New skills show up in a new Code chat.** If typing `/mov` shows nothing, start one, or type
  `/reload-skills`.
- **Python 3 runs the tools.** Check with `python3 --version`. On a Mac, if it's missing, a box from
  Apple offers to install it for free. Click Install, wait, and try again.
- **ffmpeg cuts the trailer and makes the poster.** It's free. On a Mac with Homebrew:
  `brew install ffmpeg` (no Homebrew? Get it at [brew.sh](https://brew.sh) first: its installer asks
  for your Mac password in Terminal). On Windows: `winget install --id Gyan.FFmpeg`. On Linux:
  `sudo apt install ffmpeg`. Writing the trailer, the cast sheet and the shot list work without it.
- **To update**, run the same command again. Your movies, in `~/Movies/Movie Studio/`, are left alone.
- **To remove it all**, say "remove the movie studio skills", or run
  `rm -rf ~/.claude/skills/{movie-trailer,film-scenes,trailer-sound,movie-poster,casting-director}`.
  Your movies stay in `~/Movies/Movie Studio/` until you delete them.

## The 5 skills

| Command | What it does |
| --- | --- |
| `/movie-trailer` | Writes your trailer from one selfie and an idea, in any of 8 genres (action, heist, spy, sci-fi, horror, comedy, romcom, epic): every shot, the voiceover, the cards, the drop and the title hit, timed to the second. It checks the timing (a line too long for its scene, a missing title card), makes a storyboard page and the music brief, then takes you through filming it, the sound and the poster. |
| `/film-scenes` | Films every scene with your face. A still of each shot from your photos first (about a credit each, and where you catch a face that's wrong), then each shot as a real clip with Seedance 2.5, starting from the still with your photos as references, with its sound and any spoken line. Then it checks every clip and makes a contact sheet. Works with other AI video apps, or your own phone footage, too. |
| `/trailer-sound` | Adds a deep trailer narrator (a Higgsfield voice, your own recording, or a free robot draft on a Mac), music made to the cut or a track you own, and cuts it all into `trailer.mp4`: name cards, the music dropping under the voice and cutting out on the hush, at streaming loudness. |
| `/movie-poster` | Makes the poster: key art of you or the whole cast, then the names across the top, the tagline, the title, the release line, the credits block and "Made with AI", at 1800 by 2700. Or free, from a frame of your trailer. |
| `/casting-director` | Casts your friends from their photos and one thing about each: a role that fits who they are (never how they look), a character name, a signature line and a costume, as a cast sheet. Then the full action trailer starring all of them, every friend with a hero shot and their name on screen, and the poster. |

See it work first: [a sample `/casting-director` run](examples/casting-director-sample.md).

## Your first 15 minutes

1. **Install it** (above). One minute.
2. **Make yourself the star.** In a new Code chat, type `/movie-trailer`, attach a selfie and say what
   kind of movie you'd love to be in. Or bring your friends: `/casting-director` with a photo of each
   and one thing about them.
3. **Read the script.** It writes the trailer scene by scene and opens the storyboard. Change anything.
4. **Check the timing, free.** Ask for a preview: it cuts the trailer with cards where the shots will
   go and, on a Mac, a free robot narrator.
5. **Film it.** Connect Higgsfield (below), and it films every scene with your face, after telling you
   the cost. Then the narrator and the music, and you've got `trailer.mp4`. Then `/movie-poster`.

## Connect Higgsfield (once)

Writing the trailer, the cast sheet, the preview and the poster layout all work without it. With it,
every scene gets filmed right inside Claude with Seedance 2.5, and the narrator, the music and the
poster art get made there too. Without it, you get the exact prompt for every shot to use in the AI
video app you like.

To connect it, go to [higgsfield.ai/mcp](https://higgsfield.ai/mcp) and click **Add Higgsfield to
Claude**. It opens Claude's add-connector form already filled in: click **Add**, then **Connect**,
and sign in to Higgsfield. (Or add it by hand: click **Plugins** in Claude's left sidebar, then
**Add**, then **Add custom connector**. Name it **Higgsfield**, paste `https://mcp.higgsfield.ai/mcp`
as the URL, click **Continue**, then **Add**, and sign in. On some accounts it's **Customize**, then
**Connectors**, then **+ Add**.) Test it by asking "What is my Higgsfield credit balance?" It needs a
paid Higgsfield plan.

**What it costs** (December 2026; the skills always check the real price first): a still is about 1
credit, video is about 7 credits a second at 720p (about 3 at 480p), the music about 9 credits a
minute, and a voice line under 1. A one-minute trailer with 10 filmed shots comes to about 300
credits at 720p, or about 150 as a 480p draft. It asks before spending any.

## The fine print

**It's AI.** Faces are made from your photos, and they can drift a little from shot to shot. The
skills check every face, and redo the one shot that's off rather than the whole trailer (after you
say yes to the cost).

**Only people who said yes.** Use your own face, and friends who agreed to be in it. Faces of adults
only. Never a celebrity, a public figure, or anyone who didn't agree. Share it with everyone in it
before it goes anywhere public, and take out anyone who wants out.

**Obviously a movie.** It keeps everything PG-13, with no gore or nudity, no real brands, and nothing
that could pass as real footage of a real person. "Made with AI" stays on the end card and the poster.

**Cast from who they are.** The casting director picks roles from what you say about each friend,
never from how they look.

**Your photos stay yours.** Claude reads them in your chat, like any photo you send it. They only go
to Higgsfield if you say yes to filming. Your movies are saved in `~/Movies/Movie Studio/` on your
computer.

**Music you're allowed to use.** Music made with Higgsfield, or a track you have the rights to. A song
you don't own can get your trailer muted or taken down.

**Nothing happens without you.** It never posts or sends anything, and no credits get spent until you
say yes to the cost.

**Not made by them.** This isn't affiliated with any film studio, or with Higgsfield, ByteDance
(Seedance), ElevenLabs, OpenAI or Google.

## For power users

- **As a plugin**, inside Claude Code:
  `/plugin marketplace add maverickmaltin/movie-studio-skill`, then
  `/plugin install movie-studio@movie-studio-skill`. Plugin commands get a prefix:
  `/movie-studio:casting-director`.
- **For one project only:** copy the `skills/` folders into that project's `.claude/skills/`.
- **No Claude Code?** Paste any single `SKILL.md` at the top of a chat and it runs as a mode. You lose
  the Python tool, and with it the cut and the poster.
- **Your movies somewhere else:** set `STUDIO_HOME` to a folder, or `studio.py new "Title" --folder
  ~/Desktop/my-movie`.

The tool runs on plain Python 3.9 or newer with nothing else to install, plus ffmpeg for the cut and
the poster (on Windows, type `python` instead of `python3`). It reads HEIC photos from an iPhone on a
Mac.

```bash
python3 skills/movie-trailer/studio.py doctor                 # ffmpeg, the fonts and the free voice
python3 skills/movie-trailer/studio.py genres                 # the 8 genres: look, cards, music, roles
python3 skills/movie-trailer/studio.py new "Last Call" --genre action --format 16:9
python3 skills/movie-trailer/studio.py cast                   # the photos in cast.json, and the cast sheet
python3 skills/movie-trailer/studio.py script                 # the timeline, the music brief, the storyboard
python3 skills/movie-trailer/studio.py shots                  # every still, clip, voice line and song: shots.json
python3 skills/movie-trailer/studio.py check                  # what's filmed, what's missing, a contact sheet
python3 skills/movie-trailer/studio.py voice --say            # a free draft narrator on a Mac
python3 skills/movie-trailer/studio.py cut                    # the trailer (a preview until every shot is filmed)
python3 skills/movie-trailer/studio.py poster --frame 4       # the poster, from scene 4
python3 skills/movie-trailer/studio.py status                 # the movie you're on, and what's next
```

## License

MIT. Use it, change it, share it.
