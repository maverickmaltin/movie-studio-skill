# Filming the movie

`studio.py shots` writes `shots.json` in the movie folder: every still, clip, voice line, song and
poster picture the trailer needs, each with its exact prompt, settings and file name. This is how to
turn them into the real thing, with Higgsfield or without it, and how to check them.

## Whose faces

- **Only people who said yes.** Everyone whose face goes in has agreed to be in it. If it isn't clear,
  ask once: "Is everyone in this OK with being in it?" Anyone who isn't comes out of `cast.json`.
- **Adults only.** If someone looks or says they're under 18, leave them out of the pictures and the
  clips. They can still get a credit on the poster.
- **Never a celebrity** or public figure, and nobody who didn't say yes.
- **Nothing that could pass as real.** Keep it obviously a movie: no fake news clips, no real crimes,
  no real brands or logos, no one shown doing something that could get them in trouble if it got out
  of the group chat. PG-13: action, chases, explosions and comedy, but no gore, no blood, no nudity.
- **"Made with AI" stays on.** The end card and the poster carry it. Don't take it off.

## Photos that work

One clear face per photo: front-on or a little turned, eyes open, in good light, no sunglasses, no
hat pulled low, no heavy filter, shoulders up or more, at least 1000 pixels on the short side. A
second photo from a slight angle, and a third full-length one, make the face and the body more
exact: up to 3 per person, in `"photos"` in `cast.json`. Group photos don't work: crop each person
out on their own.

`studio.py cast` copies them into `photos/` as `name-1.jpg` (iPhone HEIC photos too, on a Mac) and
warns about small ones.

## With Higgsfield

Use this when the Higgsfield connector is connected (its tools include `generate_video`,
`generate_image`, `media_upload` and `estimate_video_cost`). Everything is made in this order:
stills first, because they're cheap and they're where you catch a face that's wrong; then the clips,
which start from the stills.

1. **Check the models.** Run `models_explore` with action `get` for `seedance_2_5` (type video) and
   `auto` (type image), to confirm the modes, durations, resolutions and reference roles below.
   Seedance 2.5 is the video model: it keeps faces from reference photos, starts from a picture, and
   makes the sound and the spoken lines in the same clip.
2. **Price it, then ask.** Run the estimates for what `shots.json` lists:
   - `estimate_image_cost` for the stills and the poster art (model `auto`, the count);
   - `estimate_video_cost` for each clip with its own `params` (Seedance 2.5, `omni_reference`, its
     duration, resolution and aspect ratio). Clips with the same length cost the same: price one and
     multiply;
   - `estimate_audio_cost` for the voice lines and the music, if you're making them here.

   Add it up and ask once: **"Film all N scenes with Higgsfield? It costs about X credits."** Say what
   a cheaper draft costs too: `"resolution": "480p"` in `trailer.json` is less than half the price.
   Seedance 2.5 makes every 480p clip as a draft: to finish one they like at 1080p, within seven
   days, make it again with `draft_job_id` set to the draft's job id (it's billed at the 1080p price),
   or make the keepers again at 720p. Nothing is uploaded or spent until they say yes. If Higgsfield
   asks which balance to pay from, ask them that too.
3. **Upload the cast photos, once.** For each file in `photos/`, run `media_upload` with the filename,
   then `curl -X PUT -T photos/maya-1.jpg "<upload_url>"` with the content type it gives, then
   `media_confirm`. Write the ids into `photos/higgsfield.json` (`{"maya-1.jpg": "<id>"}`) so a later
   chat doesn't upload them again.
4. **The stills.** For each item in `stills`, call `generate_image` with its `params` exactly (the
   prompt, `model` `auto`, `use_case` `film_story`, the aspect ratio), and `medias`: the photos in its
   `refs`, in that order, each with the role `image_references`. The prompt names them by number
   ("the person in reference photo 2"), so the order matters. For more than one still, use
   `generate_image_batch` (up to 12 at a time), then `jobs_wait`. Download each into the movie folder
   as its `save_as`: `curl -fsSL "<image url>" -o stills/scene-02.png`. Keep each still's job id: the
   clip starts from it.
5. **Check every still before you film it.** Look at each one:
   - each face is clearly the same person as their photo (this is the one that matters most);
   - the right people, the right number of them, and the costume and place the scene asks for;
   - no text, captions, logos or watermarks; no extra fingers or melted faces;
   - it reads as the moment in the scene.

   Show them the stills side by side and say which ones you'd redo. Ask before spending on a redo.
6. **The clips.** For each item in `clips`, call `generate_video` with its `params` exactly (model
   `seedance_2_5`, `mode` `omni_reference`, duration, resolution, aspect ratio, `generate_audio` true,
   the prompt), and `medias`:
   - the still for that scene as `start_image` (its job id works as the value, or upload the file);
   - the photos in its `refs` as `image_references`, in that order.

   Use `generate_video_batch` for several (up to 12 at a time), then `jobs_wait`, and download each as
   its `save_as`: `curl -fsSL "<video url>" -o scenes/scene-02.mp4`. A clip that `"talks"` has the
   person say their line, with their lips moving, in the clip's own sound.
7. **Check the clips.** Run `studio.py check`. It reads every clip (length, shape, sound) and makes
   `contact.jpg`, a frame from every scene: look at it. Then watch the clips that matter most (the
   hero shots and the talking ones). Redo a clip when a face drifts away from the person, the action
   doesn't happen, a line comes out wrong, or there's text on screen. Ask before each redo.
8. **The voiceover** (`voice` in `shots.json`). Run `list_voices` and pick a deep, gravelly narrator
   voice (play the preview if there is one). Put its `voice_id` in each line's params, then
   `generate_audio` (or `generate_audio_batch`) with model `seed_audio`, and download each as its
   `save_as`: `sound/vo-02.mp3`. A line that's too fast or too slow: change `speech_rate` (-50 to 100).
   Higgsfield's voice lines come with silence before and after the words: `check` and the cut go by
   the words, so it starts on its cue and the silence doesn't count.
9. **The music** (`music`). `generate_audio` with model `elevenlabs_music_v2_5`, the brief as the
   prompt, its `duration` and `force_instrumental` true. Download it as `sound/music.mp3`. The brief
   has the timestamps: where the beat drops, where it goes silent, and the big hit for the title.
10. **The poster art** (`poster`). `generate_image` with its params (2:3, `use_case` `ads_social`) and
    its `refs` as `image_references`. Save it as `poster-art.png` in the movie folder. Check every
    face, and that the top and bottom are dark and empty enough for the title and the credits.

Then run `studio.py check` once more, `studio.py cut` and `studio.py poster`.

### What it costs (December 2026)

Always run the estimates: prices change. As a guide, on Higgsfield in December 2026:

- a still: about 1 credit;
- Seedance 2.5 video: about 7 credits a second at 720p (a 4-second clip is about 28), about 3 a second
  at 480p, about 16 a second at 1080p;
- the music: about 9 credits a minute; a voice line: under 1 credit.

A one-minute trailer with 10 filmed shots comes to about 300 credits at 720p, or about 150 at 480p.

## Without Higgsfield

Every step works with other apps, or for free. Hand them plain steps, one thing at a time, and
save everything into the movie folder with the file names in `shots.json`. The cut doesn't care
where a clip came from.

**The stills** (ChatGPT, Gemini or any image app that takes reference photos):

1. Start a new chat.
2. Attach the photos the still lists, in order: name each file and its folder in plain words ("1:
   maya-1.jpg in Movies/Movie Studio/last-call/photos").
3. Paste the still's `prompt` exactly, in a code block, and send.
4. Save the picture as its `save_as` (`stills/scene-02.png`). Next still: a new chat.

**The clips** (any AI video app that starts from a picture: image-to-video):

1. Upload the still as the first frame (some apps call it the start image).
2. Add the cast photos as references if the app takes them.
3. Paste the clip's `prompt`, set the length to at least its `duration` and the shape to the trailer's
   (16:9 or 9:16), and make it.
4. Save it as its `save_as` (`scenes/scene-02.mp4`).

**Or film it for real.** Any clip from a phone works: save it as `scenes/scene-02.mp4`, or point the
scene at it with `"clip": "~/Desktop/jump.mov"` in `trailer.json`. `"from": 2.5` starts it 2.5
seconds in. A scene filmed this way needs no still. `check` says which part of each clip is used,
and whether it gets cropped to the trailer's shape or runs short. A mix of real and AI shots cuts
together fine.

**No clips at all yet?** `studio.py cut` still makes `trailer-preview.mp4`: the stills moving slowly
where there's no clip, and a card where there's neither. It's a free way to check the timing before
anything gets filmed.

**The voiceover:** record it yourself, in your deepest trailer voice, as a voice memo, one file a
line: `sound/vo-02.m4a`. Or run `studio.py voice --say` on a Mac for a free draft in the Mac's own
voice, made deeper and slowed to trailer pace (`sound/vo-02.wav`). It sounds like a robot, but it's
free and it's good for the timing.

**The music:** a trailer track you have the rights to use (your own, a music library you pay for, or
a free library such as YouTube's): set `"music": "~/Music/track.mp3"` in `trailer.json`, and
`"music_by"` to credit the artist. `"music_from": 12` starts it 12 seconds in. Or use the brief with
any AI music app and save it as `sound/music.mp3`.

**The poster art:** paste the poster prompt into ChatGPT or Gemini with the cast photos, or skip the
art and take a frame from the trailer: `studio.py poster --frame 4`.

When everything's back, check it the same way as above. If they'd like it done right here next time,
point them to the Higgsfield part of the README.

## What to tell them

It's AI: a face can drift a little from shot to shot, and that's normal. Redo the one shot that's off
instead of the whole trailer. Real people's faces are in it, so share it with the cast before anyone
posts it, and take out anyone who wants out (remove them from `cast.json` and `trailer.json`, and cut
it again).
