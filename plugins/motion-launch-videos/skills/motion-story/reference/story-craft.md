# Story craft: the script, the ask and the post

Step 1. A story short lives or dies on two moments: the first line (does the viewer stay?) and the last card (do they answer?). Everything between keeps raising the stakes until both answers to the question look reasonable.

## The shape

| Part | Share of the film | What happens | Example (the demo, "Ten minutes") |
|---|---|---|---|
| Hook | first line, under 3 s | the situation at full stakes, in the second person, present tense | "You just robbed a bank." |
| Stakes | 2 or 3 scenes | what you have, what you stand to lose, a number on screen | three bags, $4.2 million |
| Plan | 1 scene | how it was meant to go: the viewer now knows what "wrong" looks like | the map: drive, cameras, motel at midnight |
| The wait | 2 or 3 scenes | the plan stalls; small concrete details; time on screen | the room, the clock, voicemail, counting bills |
| Twist | 1 or 2 scenes | new information that cuts both ways | the news: a suspect in custody |
| The split | 1 or 2 scenes | two sources, two instructions, both plausible | an unknown number says run; the partner says wait |
| The ask | the last card | the choice, said and shown, two answers | STAY or RUN? |

60 to 80 s is the sweet spot: long enough to make the choice hard, short enough to be watched to the end. 12 to 16 scenes, one beat each.

## Lines

- Second person, present tense, short: "You call him. Straight to voicemail." Under about 12 words a line, one to three lines a scene.
- Concrete over vague: a time (11:52), a sum ($4.2 million), a room number (14), a name (Marco). Numbers go on screen in a HUD card too.
- No narration of what the picture shows unless it adds a fact. "The phone buzzes" is fine; "You look at the phone, which is buzzing" is not.
- One new fact per line. The viewer is listening and reading at once.
- The last spoken line is the question, in the viewer's words: "So. Do you stay... or do you run?"
- Mark two or three words a scene for colour: `*red*` for danger and the twist, `+green+` for money and good news, `!amber!` for times and places. Marks are not spoken.
- Numbers the voice could misread get a spoken form: `{ text: 'You pull in at !11:52!.', speak: 'You pull in at eleven fifty two.' }`.

## Tone

A voice that reads every line the same way sounds like a GPS. With Chatterbox (`voice.engine: 'chatterbox'`, `model: 'mtl'`, any of its languages, English included) each line can carry a tone. The model reads no emotion words; tone is three settings and the punctuation of `speak`.

Annotate the script first (STORY.md: scene, emotion, spoken form), then turn each emotion into a tone:

| tone | exag / cfg / temp | for |
| --- | --- | --- |
| `calm` | 0.4 / 0.5 / 0.7 | explaining, the ending, a sincere line |
| `steady` | 0.6 / 0.45 / 0.75 | storyteller, plain facts with some life |
| `lively` | 0.8 / 0.3 / 0.8 | the hook, rising tension, a question to the viewer |
| `punch` | 1.0 / 0.25 / 0.8 | a reveal, a refusal ("Impossible!"), the figure that lands |
| `big` | 1.2 / 0.2 / 0.85 | one or two lines a film, long words only |

```js
say: [{ text: 'Pas en agence. *Aux enchères.*', speak: 'Pas en agence. Aux enchères !', tone: 'punch' },
      { text: 'Plus personne ne relance.', speak: 'Plus personne ne relance…', tone: 'calm' }]
```

- Contrast does the work: calm lines make the punches land. Most lines `calm` or `steady`, a few `lively`, two or three `punch`, at most one `big`.
- Punctuation in `speak` only (the captions keep `text`): "…" before the word you want to land ("Et le prix… monte !"), "!" on a punch, "?" for a real question. Never change the words or the figures.
- Strong tones break short or rare words: at `big`, "Adjugé !" came out as noise in every take, and "10 %" once as "1 %". Keep one-word lines and lines with figures at `lively` or `punch`, give a hard line `takes: 6`, and listen. A take with a figure the line never has is marked down; a doubtful line keeps all its takes in `assets/voice/takes/`.
- `cfg`, `exag` or `temp` on a line override its tone. `turbo` (fast English) ignores exag and cfg: use `model: 'mtl'`, `lang: 'en'` for a toned English voice.

### Qwen: emotion in words

`voice.engine: 'qwen'` (Qwen3-TTS VoiceDesign, local) reads emotion written in plain words, so a tone is a sentence, not three numbers. `voice.design` describes the voice once, in the film's language (sex, age, accent, timbre), and goes on every line so it stays one voice. A line's `tone` adds the built-in sentence for that name (French and English; other languages get the English one); a line's `instruct` replaces it with your own; a line's `design` makes that line another speaker.

```js
voice: { engine: 'qwen', lang: 'fr', design: "Voix d'homme français de France, la trentaine, timbre chaleureux et clair, diction nette." },
say: [{ text: 'Vrai ou faux : on peut enchérir *soi-même* ?', instruct: 'Ton faussement naïf et joueur, question montante.' },
      { text: '*Faux.*', speak: 'Faux !', tone: 'punch' }]
```

- No reference clip and no `cfg` / `exag` / `temp`. Short words and figures come out right far more often than with Chatterbox, so one take is the default; `takes` on a line still works, and a doubtful line is flagged the same way.
- It is slow (about 6 s of compute per second of audio on Apple Silicon) and needs the network when the model loads.
- The contrast rule above still holds: mostly `calm` and `steady`, a few `lively`, two or three `punch`.

## Open loops

Retention comes from questions the viewer needs answered. Open a loop (a line that makes them think "wait, what?"), keep it open for one or two scenes, close it with a concrete answer, and open the next loop in the same breath as the close. Never leave the viewer with nothing pending until the final question, which is the one loop the film never closes.

- **The hook opens the first loop**, it does not explain it: "The dog your son loves is on a lost dog poster." (whose dog? what will you do?) Not "You found a stray in March."
- **Each loop is a gap, not a mystery box**: a strange fact without its reason ("There are two deposits." / "The note is not for you."), a number without its context ("$5,000."), a name dropped early ("Then you see the name: Duke.").
- **Close within 2 scenes (about 4 to 10 s)** with a fact on screen: the reason, the sum, the person. Loops held longer feel like teasing; loops closed in the same line are not loops.
- **Close and reopen in one line**, using "but", "then", "except", "and that's when": "He's microchipped. *But not to her.*" / "She paid you back. Then you read the memo line."
- **Stack them**: by the middle of the film, at most two loops open at once (one big, one small). Three confuses.
- **Escalate**: each new loop raises the stakes or flips the side the viewer was leaning to. The last close before the ask should make the other answer look right.
- **Mark the opener line** of each loop (`*...*`) so the caption flashes on the "wait, what?" moment.

Sketch a film as a loop chain in STORY.md before writing lines: `L1 open (hook) → L1 close + L2 open → L2 close + L3 open → … → final question (open)`. The critique doesn't check loops; read the script aloud and stop after every line: if nothing is pending, rewrite that line.

## The question

- Exactly two answers, each one word on its button: STAY / RUN, TRUST / LEAVE, TAKE / WALK, CALL / WAIT, SIGN / TEAR.
- Both must be defensible from what the film showed. Plant a reason for each: the news says a suspect is in custody (so maybe he talked: run), but the unknown number could be the police bluffing (so wait).
- Never answer it. A sequel can.

## Premises that work

Each is one line, a twist and a split. Keep them fictional and keep the method out.

- **The getaway** (the demo): the partner is late, two texts disagree.
- **The briefcase**: a stranger leaves a case of cash on your train seat and gets off; a man with an earpiece boards and looks at you.
- **The lottery**: you win $40 million; your best friend bought the ticket with you as a joke and does not remember.
- **The cabin**: snowed in with three strangers; the radio says one of four hikers escaped a prison van.
- **The offer**: your boss offers you a promotion if you sign that a colleague's mistake was yours; he will fire someone either way.
- **The wallet**: a wallet with $2,000 and a hospital appointment card; the address is two hours away, your flight leaves in three.
- **The key**: a hotel key card under your door for a room that, per the front desk, does not exist.

## The post

- One or two lines that restate the premise and the split, then the question with its answers and a pointing emoji: "STAY or RUN? 👇".
- Say it is fiction and the voice is AI ("Fiction. AI voice."), and use the platform's AI-content label where there is one.
- 3 to 5 hashtags: the genre (#crimestory #storytime #whatwouldyoudo), the format (#animation), one topic tag.
- Pin a first comment with your own two-word answer only if you want to seed the debate; never the "right" answer.

## Sequels

A film whose comments split close to 50/50 has a sequel in it: open with the majority's answer ("Most of you stayed. Here is what happened.") and end on a new split.
