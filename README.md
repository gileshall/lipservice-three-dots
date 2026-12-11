# Three Dots, or The Art of Conversation

![The envelope opens the film, and dissolves into the room](pictures/opening.gif)

A one-minute film. Four painted portraits in a candle-lit room sing an Elizabethan part-song about
writing to someone and getting a single letter back. This repository makes all of it, from the
written score to the mp4.

[Watch it on YouTube](https://www.youtube.com/watch?v=pzVukagRDQM).

![Nine moments of the film](pictures/film.jpg)

It was made with three programs, and each does one thing.

- **[Lip Service](https://lipservice.dev)** sings. The four voices are synthesized on a CPU from a
  score written out a note to a syllable: a minute of four-part singing in about fifteen seconds.
- **[ComfyUI](https://github.com/comfyanonymous/ComfyUI)** paints and animates, using only its own
  nodes and two open models. **Krea 2** paints every still picture. **Wan 2.2 S2V** takes a portrait
  and one singer's voice and makes the portrait sing it.
- **The code in `making/`** does the rest: the camera, the wine going down, the candle burning, the
  pen that writes the K and draws the border, the candle's light.

**Read [`three_dots.ipynb`](three_dots.ipynb).** It is the whole film in order, sixteen short
sections, with every prompt, seed and mask in it, and it explains each step. What follows is the
short version.

## The score is the clock

The song is written as text: a word, and a note for each of its syllables.

```
%bpm 92
%rest 0.5
at 64:0.5
two 67:1.5
past 67:0.5
nine 69:1.5
```

Lip Service sings that, and it sings each syllable on the beat it is given. So the time of every
syllable is known before any sound exists: a beat is 60 / 92 seconds. Below are the four voices,
each sung alone. The red lines are where the score puts each syllable, worked out by arithmetic.
The sound was synthesized afterwards, and it starts on them. The blue bands are the breaths, taken
out of the end of the note before, so the next line is not late.

![Four voices with the score's beats laid over them](pictures/score.jpg)

Everything in the film is placed the same way, as a beat of the score. The dots appear on the word
"three". The pen starts the K on the first "kay". In the coda each voice enters alone, and a panel
with that singer slides onto the screen on the beat of the entry. None of it was found by
listening.

![The whole film on one line of time](pictures/clock.jpg)

Each voice is also sung by itself, so that each portrait can be given only its own part. The lip
model moves a mouth to whatever it hears; given the whole choir, every portrait would mouth every
entry. Here is the soprano on the first words, a frame from the middle of each syllable, with the
times the score gives.

![The soprano on the first nine syllables](pictures/lips.jpg)

## One painting, and a camera that is a window

An image model asked for the same room from another angle paints another room. So there is one
painting, and the film never leaves it.

![The room as painted](pictures/room.jpg)

A shot is a window on that painting. A cut jumps to another window, a camera move is the window
travelling, and nothing shifts against anything else because it is the same paint. Each window
below is thin where its shot starts and thick where it ends. The last one is the sheet seen from
straight above, which in the painting is a slanted shape.

![Every shot's window on the room](pictures/camera.jpg)

## The models paint; the code moves

A model cannot paint the same candle twice, so it is never asked to. It paints each thing once,
and what changes is done by code.

**The wine.** The glass is painted full. Then the same picture is repainted only inside the bowl,
under a mask (red, on the left), as an empty glass. The film shows the full glass below a line and
the empty one above it, and moves the line.

![The mask over the bowl, and the glass repainted empty](pictures/wine_mask.jpg)
![The glass through the film](pictures/wine.jpg)

**The candle.** It is painted once, tall. Every run of wax it will ever carry is drawn by code as a
plain shape, and the model turns the shapes into wax. Because the code drew them, it knows where
each run is, and grows them one at a time as the candle burns down.

![The runs as drawn, the mask, and the runs as wax](pictures/wax.jpg)
![One painting of a candle, burned by code](pictures/candle.jpg)

**The letter.** A painted K cannot be written: it is a picture of ink, with no order to it. The
model designed the letter, its four strokes were read off the picture, and a real brush engine
writes them on the beat.

![The pen writes the K](pictures/pen.gif)

**The border.** The same idea, larger. The code rules a guide, the model draws strapwork between
the rules, the drawing is traced back into about twelve hundred pen strokes, and the film draws
them. The model then colours its own drawing, and the colour soaks in under the lines.

![The guide, the line art, and the colour](pictures/border.jpg)

## The light

The paintings come back evenly and dimly lit. Making everything brighter looks washed out, because
a candle does not light a room evenly. So the flame's light is worked out from where the flame
stands: the wall is a plane behind it, the table a plane under it, and each point gets the light a
small flame would give it. Left, the room as painted; middle, the flame's light alone; right, the
two together.

![The room, the flame's light, and both](pictures/light.jpg)

The faces came back smooth and pale, like porcelain. They are shaded from the candle's side, their
whites brought down, and a canvas put under the paint.

![The singers as the model gave them, and as the film shows them](pictures/faces.jpg)

## Who did what

| In the film | Painted by the model | Done by code |
|---|---|---|
| The singers | Four portraits; then each one singing its own voice | Hung in the room's picture frame; the split screen at the end |
| The wine | The glass full, and the same glass empty | The surface between them, going down |
| The candle | The candle tall; the wall with no candle; the candle covered in wax | The burning: the top sinks, each run of wax grows in its turn, the light follows the flame; then the wick, the ember and the smoke |
| The typing bubble | Nothing | Drawn on the sheet's own plane |
| The letter K | A K in an old hand, as a model to copy; a blot and spatter | Four strokes typed in from that model, written by a brush engine |
| The border | A border as line art; the same border coloured | The line art traced into pen strokes and drawn in time; the colour soaked in under them |
| The light | Nothing | The flame's light on the wall and the table, worked out from where the flame is; the faces shaded from the candle's side; a lens |
| The envelope and its seal | Nothing (the paper is the film's own sheet) | Folded, lettered, and sealed with wax that is a height map lit by code |
| The camera | Nothing | Every move, cut and dissolve, timed from the score's beats |

## Run it

There are two ways, and each can be run straight through or as a notebook.

**From the pictures already made.** You need Docker and nothing else: no card, no ComfyUI.

```bash
./run.sh --made
```

It fetches one file of about 70 MB (checked against the sha256 in `made.json`): every painting and
every singing portrait as they were made for the film, and the song as it was sung, each with the
recipe that made it. The film is drawn from them in about ten minutes, and
`work/made/three_dots.mp4` is the film, with a 1440-line copy for YouTube and the subtitles beside
it.

**From nothing.** You need Linux, Docker with the NVIDIA runtime, a card with 24 GB, and about
45 GB of disk.

```bash
./run.sh
```

It builds two containers, fetches seven model files (each checked against the sha256 in
`models.json`), paints every picture and animates every portrait. The singing is the long part:
about two hours a singer. For a run-through of every step in well under an hour, make only the
film's opening (this sings shorter clips, so it is for the run from nothing only):

```bash
./run.sh --seconds 4.8
```

**As a notebook.** Add `--notebook` to either:

```bash
./run.sh --made --notebook
```

It serves `three_dots.ipynb` to your own computer and prints its address. Run it cell by cell,
change a number, and run the cell again. `three_dots.py` and `three_dots.ipynb` are one notebook
kept as two files (`jupytext.toml`): saving either writes both.

**The two ways do not give the same film to the sample.** The download holds the song and the
singing portraits exactly as the film on YouTube has them; they were sung on an earlier build of
Lip Service. A run from nothing sings the score again on the release pinned in `requirements.txt`,
which sings the same notes on the same beats with small differences in how some vowels are held,
and animates the portraits to that singing. So it is a film that agrees with itself, a take apart
from the published one. A painting can differ in the same way on another card (see below).

A step that has been made is kept; run it again and only what is missing or changed is made. So
after `--made`, changing the camera or the light makes the film again and nothing else. Changing a
prompt needs the painter, and so the run from nothing.

## What is in here

| | |
|---|---|
| `three_dots.py` | The film, step by step. Start here. |
| `making/song.py` | The score and its singing. |
| `making/graphs.py` | The three ComfyUI graphs: paint, repaint under a mask, sing. |
| `making/room.py`, `candle.py`, `letter.py`, `border.py` | What the code prepares for the painter and takes from its answers. |
| `making/measures.py` | Every number read off a painting by hand. |
| `making/view.py`, `film.py` | The camera, and the frame at any moment. |
| `making/light.py` | The candle's light, the paint on the portraits, the lens. |
| `making/title.py`, `card.py` | The envelope that opens the film and the card that closes it. |
| `making/release.py` | The copy for YouTube. |
| `making/explain.py` | The notebook's explaining pictures. None is in the film. |
| `pictures/` | This page's pictures, all made from the film and the notebook's figures. |
| `assets/` | Lip Service's mark and two typefaces (Outfit, Quintessential), each under the SIL Open Font License. |
| `making/pen.py`, `pen.c`, `lines.py` | The pen (libmypaint) and the tracing of line art into strokes. |
| `making/steps.py`, `comfy.py` | Keeping and checking each step; talking to ComfyUI. |
| `approved/` | Each painting as approved, small, for the check below. |
| `docker/`, `run.sh`, `fetch.py`, `models.json` | The containers and the model files. |
| `made.json`, `pack.py` | The file of made pictures that `--made` fetches, and what packs it. |

## When a picture comes out different

The model paints but does not say where things are. After each painting was approved, the film's
measurements were taken from it: where the candle stands, where the sheet's corners are
(`making/measures.py`). So each painting is made again from its recorded seed and held against the
approved one in `approved/`, and the run stops if it is a different picture, instead of burning a
candle in the wrong place.

On the machine the film was made on, every painting comes back the same. On another card or another
ComfyUI version it may not. If you want the changed picture, measure it, change `measures.py`, and
take it as the new reference:

```bash
python -c "from making.steps import approve; approve('room.png')"
```

## What the ComfyUI container can do

It runs ComfyUI's own nodes only: no custom nodes, no manager, and the nodes that call paid services
are switched off. It has no network, no capabilities and a read-only root. It can read the model
files and what the film's code gives it, and write only its own output folder. The one step that
reaches the internet is the fetch of the model files, which runs in the other container before
ComfyUI starts.

## Licence

The code is under the GNU Affero General Public License, version 3 only (`LICENSE`), the same as
Lip Service. The two typefaces in `assets/fonts/` are under the SIL Open Font License; each has
its licence beside it.
