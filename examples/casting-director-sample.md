# Example: /casting-director

A real run of the skill, start to finish, on four made-up friends. The faces are drawn
placeholders labelled "(sample)", so nothing was filmed and no credits were spent. Everything
else below is exactly what the skill and its tool made.

![The cast sheet](casting-director-sample.jpg)

## What went in

> /casting-director. Here's the group chat: Rosa (that's me: always twenty minutes late, drives like
> a maniac), Malik (has a colour-coded spreadsheet for every trip), Tess (fought a goose at the park
> and won), Jun (fixes everyone's Wi-Fi, never answers a single text). Everyone's in. Action, for
> YouTube.

Plus one photo of each of them.

## The casting

Cast from what was said about each of them, never from their photos.

| Friend | Role | Character | Why it's them | Their line |
| --- | --- | --- | --- | --- |
| Rosa Vega (the star) | The Getaway Driver | Rosa "Rush Hour" Vega | Twenty minutes late to everything, so she drives like the floor is lava | "We're not late. Everyone else is early." |
| Malik Grant | The Mastermind | Malik "Spreadsheet" Grant | Has a colour-coded spreadsheet for every group trip | "Column F. It was always column F." |
| Tess Calloway | The Muscle | Tess "Goose" Calloway | Once fought a goose at the park. The goose lost. | "I've handled worse. It had feathers." |
| Jun Park | The Hacker | Jun "Seen" Park | Fixes everyone's Wi-Fi, never answers a single text | "I saw your message. I chose silence." |

## The trailer: "Late Arrival"

*The plan was perfect. She was twenty minutes late.* Action, 16:9, 45 seconds, 16 scenes. This is
the timeline `studio.py script` printed (it said `LOOKS GOOD`):

```
0:00  LOGO  #1   3.0 s  GROUP CHAT PICTURES PRESENTS
0:03  SHOT  #2   3.0 s  [Malik] Malik stands over a glowing table of colour-coded spreadsheets, planning the job
                        NAME CARD MALIK GRANT / AS "SPREADSHEET"
                        VOICEOVER "Every crew has a plan."
0:06  SHOT  #3   3.0 s  [Jun] Jun types fast in a dark room lit by monitors while his phone buzzes face-down, ignored
                        NAME CARD JUN PARK / AS "SEEN"
                        VOICEOVER "Every crew has a hacker."
0:09  SHOT  #4   3.5 s  [Tess] Tess faces down a huge angry goose in a misty park at dawn, in slow motion
                        NAME CARD TESS CALLOWAY / AS "GOOSE"
                        VOICEOVER "And every crew has... Tess."
0:12  CARD  #5   2.0 s  THIS SUMMER
0:14  SHOT  #6   2.5 s  [Rosa] Rosa sprints out of her apartment building with one shoe on and her keys in her teeth
                        NAME CARD ROSA VEGA / AS "RUSH HOUR"
0:17  CARD  #7   2.0 s  ONE JOB
0:19  SHOT  #8   3.0 s  [Rosa, Malik, Tess, Jun] Rosa drifts a getaway car around a corner at night with the crew holding on inside
                        VOICEOVER "One job. Four friends. Zero punctuality."
0:22  SHOT  #9   2.0 s  [Jun] Jun cracks a vault keypad and sparks fly
0:24  SHOT  #10  2.0 s  [Tess] Tess kicks open a steel door
0:26  CARD  #11  2.0 s  ZERO MINUTES TO SPARE
0:28  SHOT  #12  3.5 s  [Rosa, Malik, Tess, Jun] The four walk toward the camera in slow motion as a building explodes behind them
0:32  SHOT  #13  3.0 s  [Rosa, Malik] Malik glares at his watch, then at Rosa, who shrugs
                        ROSA: "We're not late. Everyone else is early."
                        (the music drops out)
0:34  TITLE #14  4.0 s  Late Arrival / The plan was perfect. She was twenty minutes late.
0:38  SHOT  #15  2.5 s  [Jun] Jun's phone lights up with 47 unread messages and he turns it face-down
0:41  END   #16  4.0 s  COMING WHENEVER ROSA GETS HERE
```

Every friend gets a hero shot with a name card, the star gets the big reveal after the drop and the
line in the hush, and the crew shots keep to four faces.

## The music brief

Written to the cut, for the music model or any AI music app:

> Instrumental movie trailer music, 46 seconds long: an epic modern action trailer score: low pulsing
> synths and a ticking clock, a huge percussive hit at the turn, then driving drums, brass stabs and
> rising strings. 0:00 to 0:12.5: quiet and tense, building slowly. At 0:12.5: a big hit, and the beat
> drops in. 0:12.5 to 0:31.5: driving and building. At 0:31.5: everything cuts out to near silence for
> about 3 seconds. At 0:34.5: one huge final hit for the title. Then a short tail that ends cleanly at
> 0:46. No vocals, no lyrics.

## One shot, as the filming step gets it

Scene 4's still prompt (sent with Tess's photo as reference 1):

> A cinematic film still from an action movie trailer, wide 16:9 frame. Tess faces down a huge angry
> goose in a misty park at dawn, in slow motion. Camera: low angle. Starring Tess (the person in
> reference photo 1) as Tess "Goose" Calloway, wearing a tactical vest and fingerless gloves. Each
> face matches its reference photos exactly: the same face, hair, skin tone and age. Look:
> high-contrast teal-and-orange color grade, anamorphic lens, 35mm film grain, dramatic backlight,
> sparks, smoke and dust in the air. Photorealistic, like a frame from a big-budget movie. No text,
> no captions, no logos, no watermarks.

Then a 4-second Seedance 2.5 clip starts from that still, with the same look and the goose's sound.

## What it would cost to film

What `studio.py shots` listed: 10 stills, 10 clips (40 seconds of video at 720p), 4 narrator lines,
46 seconds of music and the poster art. At Higgsfield's prices in December 2026, that's about
**300 credits at 720p**, or about **140 at 480p** for a draft. Almost all of it is the video
(about 7 credits a second at 720p); the stills, voice, music and poster come to about 20.

## What was made for free

- `cast.html`, the cast sheet (the picture above).
- `storyboard.html`, every scene with its timing, voiceover and the music brief.
- `trailer-preview.mp4`: the whole 45-second cut with the four voiceover lines read by the Mac's
  free draft voice, at streaming loudness, and a card where each shot will go.

## Filmed for real

A second run, made with Higgsfield on December 18, 2026, to test every paid step: three made-up
friends (the photos are AI-made stand-ins), cast as the Inside Man who talks her way past every
bouncer, the Getaway Driver who fixes everyone's car but his own, and the Hacker who reads every
message and answers none. "Left on Read": 44 seconds, 10 shots.

- 10 stills (about 1 credit each), each face checked against its photo;
- 10 Seedance 2.5 clips at 480p, 12 credits each, with Leo saying his line in his own shot;
- 4 narrator lines, the music to the brief, and the poster art: about 10 credits together.

About **140 credits** in all. `cut` made `trailer.mp4` (1920x1080, -14 LUFS) and `poster` the poster:

![The poster for "Left on Read": the three friends in front of a burning city, their names across the top](filmed-sample-poster.jpg)
