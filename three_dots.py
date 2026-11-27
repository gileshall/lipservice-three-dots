# %% [markdown]
# # Three Dots, or The Art of Conversation
#
# A one-minute film. Four painted portraits in a candle-lit room sing an Elizabethan part-song about
# writing to someone and getting a single letter back. This file makes all of it, from the written
# score to the mp4, and explains each step as it goes. It runs top to bottom as a script, or cell by
# cell as a notebook.
#
# Three programs do the work, and each does one thing:
#
# - **Lip Service** sings. It turns a written score (words, and a note for each syllable) into four
#   voices, on a CPU.
# - **ComfyUI** paints and animates, with two open models: **Krea 2** paints every still picture, and
#   **Wan 2.2 S2V** makes each portrait sing its own voice.
# - **The code beside this file** (`making/`) does the rest: the camera, the wine, the candle, the
#   pen, the light.
#
# Three ideas hold it together, and the sections below come back to them:
#
# 1. **The score is the clock.** The song is synthesized from a score, so the time of every syllable
#    is known before any sound exists. Everything that happens in the film is placed on a beat of the
#    score. Nobody listened to the recording to find a cue.
# 2. **The models paint; the code moves.** An image model cannot paint the same candle twice, so it
#    is never asked to. It paints each thing once, and the burning, drinking, writing and looking are
#    done by code on top of the paintings.
# 3. **Nothing is picked by hand while it runs.** Where several pictures were painted and one was
#    chosen, the chosen one's seed is written here, and each picture is checked against the one the
#    film was built on.

# %%
import argparse, os
from making import border, candle, explain, letter, release, room, song
from making.steps import at, listen, paint, repaint, show, sing, work

parser = argparse.ArgumentParser()
parser.add_argument("--seconds", type=float, default=float(os.environ.get("THREE_DOTS_SECONDS", 0)), help="make only the film's first seconds (a quick run-through)")
SECONDS = parser.parse_known_args()[0].seconds            # 0: the whole film

# %% [markdown]
# ## 1. The song
#
# The song is eight lines of four stresses and a coda, for soprano, alto, tenor and bass. It is
# written out in `making/song.py`: the words, and for each voice one note to a syllable. This is the
# soprano's first two lines as Lip Service reads them:

# %%
print("\n".join(song.part(0).splitlines()[:19]))

# %% [markdown]
# A line that starts with `%` is an instruction: `%bpm` sets the tempo and `%rest` is silence for
# so many beats. Every other line is a word and its notes, written `pitch:beats`. The pitch is a
# MIDI note number (60 is middle C) and the length is in beats, at 92 beats a minute. A word with two notes
# (`feeling 67:1.5 67:0.5`) is sung a syllable to a note; Lip Service splits the word itself. In the
# coda a `+` ties several notes to one syllable, which is how the last "kay" is held and turned over
# six bars. The letter K is spelled `kay` because it is sung as a word.
#
# Lip Service is a singing synthesizer that runs on a CPU. It takes exactly this text and a voice,
# works out how each word is pronounced, and sings it: the four voices of this song, a minute long,
# take about fifteen seconds on a laptop. Three things about it shape the rest of the film.
#
# **It sings on the beat it is given.** A beat is 60 / 92 seconds, so the syllable on beat 16.5 starts
# at 10.76 seconds, and it does. The film's whole schedule is therefore arithmetic on the score (see
# section 11), and if the tempo were changed the song and the film would change together.
#
# **It breathes without moving the beat.** A singer needs air between lines. Lip Service takes the
# breath's time out of the end of the note before it, so the next line still begins where the score
# says. It reports each breath it took.
#
# **It gives the same sound every time.** The same score makes the same samples, so the song is not a
# recording that has to be kept: it is made again on every run and the film still fits it.
#
# The four voices are sung together for the film's sound, seated left to right in a small room. Then
# each voice is sung alone, dry and in mono, and placed at the sample where it sits in the mix. The
# portraits need this. The lip model moves a mouth to whatever it hears, and in the coda the voices
# enter one after another: given the whole choir, every portrait would mouth every entry. Given its
# own voice, each keeps its mouth shut until its own "the". There is no un-mixing involved; the
# single voices are simply sung from the same lines of the score.

# %%
work("song/score.json", song.score)
work("song/mix.wav", song.mix)
for v, name in enumerate(["soprano", "alto", "tenor", "bass"]):
    work(f"song/{name}.wav", song.stem, voice=v)
timing = work("song/timing.json", song.timing)

# %% [markdown]
# The opening eleven seconds, each voice alone. The red lines are where the score puts each syllable,
# worked out from the beats and nothing else. The sound was synthesized afterwards, and it starts on
# them. The blue bands are the breaths Lip Service reports: each sits in the rest at the end of a
# line, and the line after it is not late.

# %%
show(explain.sung, tall=520)

# %% [markdown]
# The same eleven seconds to listen to: the soprano alone, the bass alone, and the four together.

# %%
listen("song/soprano.wav", seconds=11.4)
listen("song/bass.wav", seconds=11.4)
listen("song/mix.wav", seconds=11.4)

# %% [markdown]
# And the coda, where the voices enter one after another. The tenor alone is silent for six beats
# of it, and so its portrait is given silence to sing.

# %%
listen("song/mix.wav", start=41.5, seconds=16)
listen("song/tenor.wav", start=41.5, seconds=16)

# %% [markdown]
# ## 2. The room
#
# One wide painting holds everything the film will look at: the glass, the inkwell, the sheet, the
# candle, and the painting of four singers. The film never leaves this picture.
#
# That is a decision about what image models are bad at. Asked for the same room from another angle,
# a model paints another room: the table changes, the candle moves. So there is one painting, and a
# "shot" is a window on it. A cut is a jump to another window, a camera move is the window
# travelling, and everything stays where it was because it is the same paint.
#
# Every picture begins with the same sentence, `LOOK`, so that all of them share a manner. The seed
# is fixed; the model, the sampler and the step count are in `making/graphs.py`.

# %%
LOOK = (
    "Oil painting in the manner of a Dutch Golden Age still life, lit by a single candle, deep "
    "chiaroscuro, warm umber, ochre and gold, soft visible brushwork, dark background.")

paint("room.png", size=(2048, 864), seed=21, prompt=LOOK +
    " A wide, level view of one wall of a dark panelled room at night. Far left: a leaded window with a "
    "faint blue night sky. Along the wall stands a long wooden writing table seen from the front and "
    "slightly above. On the table, well spaced from left to right: a stemmed glass full of dark red wine;"
    " a small inkwell with a goose-feather quill; a large blank sheet of cream paper lying flat; and at "
    "the right a tall lit candle in a brass chamber candlestick. On the wall above the table hangs a "
    "large wide gilt-framed painting of four singers side by side from the chest up, facing the viewer "
    "with closed mouths: two women and two men in Elizabethan dress with white ruffs. No people in the "
    "room. Nothing overlaps: every object stands clear of the others.")
show("room.png")

# %% [markdown]
# ## 3. Four close shots
#
# A window on a 2048-pixel painting is coarse when it is small. So the four places the film goes
# close on are cut out of the room, enlarged, and repainted by the model at strength 0.35.
#
# Strength is how much of the starting picture is replaced by noise before the model paints again.
# At 1.0 nothing of the start survives. At 0.35 the model keeps where everything is and repaints only
# the surface: brushwork, edges, the glint on the glass. The film then mattes each repainted shot
# back into the room where it came from, at twice the room's size. A close-up is the camera going
# nearer the same picture, which now has the detail to be seen close.
#
# Left, the crop as cut from the room; right, the same crop repainted.

# %%
CLOSE = {
    "glass":
        "Close view on a wooden table: a stemmed glass of dark red wine, and beside it a small inkwell with a"
        " goose-feather quill; dark panelled wall behind.",
    "candle":
        "Close view on a wooden table: a tall lit candle in a brass chamber candlestick; the corner of a "
        "blank sheet of cream paper at the left; the lower corner of a gilt picture frame on the dark "
        "panelled wall above.",
    "painting":
        "A gilt-framed painting on a dark panelled wall: four singers side by side from the chest up, facing "
        "the viewer with calm faces and closed mouths, two women and two men in Elizabethan dress with white "
        "ruffs, plain dark ground. Fine detailed faces.",
    "paper":
        "On a wooden table: a blank sheet of cream paper lying flat, a small inkwell with a goose-feather "
        "quill at the left, the dish of a brass candlestick at the right; dark panelled wall behind.",
}
for shot, words in CLOSE.items():
    work(f"crop_{shot}.png", room.crop, needs=["room.png"], shot=shot)
    repaint(f"shot_{shot}.png", start=f"crop_{shot}.png", strength=0.35, seed=5, prompt=LOOK + " " + words)
show("crop_glass.png", "shot_glass.png")
show("crop_candle.png", "shot_candle.png")

# %% [markdown]
# ## 4. The singers
#
# The four faces in the room's painting are too small and too alike to sing. They are painted again
# as four oval portraits in a row, plainly four different people, and hung on the painting's canvas.
# The prompt spends most of its words on keeping them apart: a separate oval each, a gap of dark
# panel between, heads well inside the ovals. Each singer will be animated alone in a quarter of
# this picture, and a ruff that crossed into a neighbour's quarter would be cut in half.

# %%
paint("portraits.png", size=(1536, 640), seed=62, prompt=
    "Oil painting in the manner of an Elizabethan portrait miniature set, lit by candlelight, warm umber,"
    " ochre and gold, soft visible brushwork. A plain very dark brown panel carrying four separate oval "
    "portraits in a single row, evenly spaced across the whole width, each oval in its own thin gold rim "
    "with a wide gap of dark panel between ovals. Each oval holds one singer from the chest up, facing "
    "the viewer, mouth closed, with a white ruff, the whole head and ruff well inside the oval. The four "
    "are plainly four different people. From the left: a round-faced girl of eighteen with bright red "
    "hair under a pearl net, in a green gown; a tall narrow-faced woman of fifty with black hair under a "
    "white lace cap, in a black gown; a slight fair-haired young man of twenty, clean-shaven, in a pale "
    "blue doublet; a broad heavy bald man of sixty with a full white beard and red cheeks, in a russet "
    "doublet. Nothing else in the picture.")
show("portraits.png")

# %% [markdown]
# ## 5. The wine
#
# The glass is drunk through the film. A model asked for "the same glass, half full" paints a
# different glass, so it is asked for one thing only: the same picture with the wine gone.
#
# This is a repaint under a mask. The mask is a picture in black and white. Where it is white, the
# start is replaced by noise and painted again; where it is black, the picture is kept exactly. Here
# the mask is the inside of the bowl, drawn by code from the bowl's measured shape, and the strength
# is 0.95: nearly everything inside it is new. The stem, the table and the inkwell cannot change.
#
# Left, the full glass with the mask laid over it in red. Right, what came back. The film now has a
# full glass and an empty one that agree everywhere but in the bowl. It shows the full one below a
# line and the empty one above it, and moves the line (section 12).

# %%
work("wine_mask.png", room.wine_mask)
repaint("glass_empty.png", start="shot_glass.png", mask="wine_mask.png", strength=0.95, seed=3, prompt=LOOK +
    " Close view: an empty stemmed wine glass standing on a wooden table, drained, no wine in it at all; "
    "the bowl is clear glass and through it only the dark panelled wall shows, with one or two faint "
    "highlights on the glass. A small inkwell with a goose-feather quill beside it.")
show(lambda: explain.masked("shot_glass.png", "wine_mask.png"), "glass_empty.png")

# %% [markdown]
# ## 6. The sheet
#
# The film writes on the sheet, so the sheet has to be flat, and the first one was painted with a
# crease. Asking the model to remove a crease does not work: it sees the crease in the start and
# keeps it. So the crease is removed first, by code, and the model is asked to do only what it is
# good at.
#
# Three steps. A plain flat shape in the paper's colour is laid over the creased sheet. The model
# repaints inside that shape at strength 0.5, enough to give the flat colour the surface of paper and
# not enough to invent a fold. Then the result's light is evened by code, so that neither half is
# brighter than the other and ink will look the same wherever it lands.
#
# The start with its mask; the start as the model saw it; the finished sheet.

# %%
work("sheet_mask.png", room.sheet_mask)
work("sheet_start.png", room.sheet_start, needs=["shot_paper.png"])
repaint("sheet_painted.png", start="sheet_start.png", mask="sheet_mask.png", strength=0.5, seed=2, prompt=
    "Oil painting in the manner of a Dutch Golden Age still life, lit by a single candle from the right, "
    "warm umber, ochre and gold, soft visible brushwork. A worn wooden table top. On it lies one single "
    "leaf of thick cream paper, lying completely flat on the wood, lit warmly from the right with a soft "
    "shadow along its near edge. It has never been folded: no fold, no crease, no wrinkle, no curl, one "
    "smooth even surface from edge to edge. It is blank. Nothing else lies on the table.")
work("sheet.png", room.evened, needs=["sheet_painted.png"])
show(lambda: explain.masked("sheet_start.png", "sheet_mask.png"), "sheet_start.png", "sheet.png")

# %% [markdown]
# ## 7. The candle
#
# The candle burns down through the film and wax builds up on it. Painting it at several heights
# gave a different candle each time. So it is painted only at full height, and two more paintings
# give the code what it needs to do the burning.
#
# **The wall with no candle.** As the candle sinks, wall shows where wax was. The candle is taken out
# by code (each row filled across from the wall at its sides), and the model repaints that band at
# full strength as an empty candlestick against the panelling.
#
# **The candle carrying every run of wax it will ever have.** The runs are drawn by code as plain
# shapes, each with the moment it is born, and saved (`candle/runs.npz`). The shapes are laid on the
# clean candle as flat colour, and the model repaints them at 0.5 into wax: rounded, raised, catching
# the light. Because the code drew the shapes, it knows exactly where each run is, and can reveal
# them one at a time, each growing downward from the moment it was given.
#
# First row: the band the model may repaint, and the empty candlestick it painted. Second row: the
# runs as drawn, the mask, and the runs as wax.

# %%
work("candle/wall_start.png", candle.wall_start, needs=["shot_candle.png"])
work("candle/wall_mask.png", candle.wall_mask)
repaint("candle/wall.png", start="candle/wall_start.png", mask="candle/wall_mask.png", strength=1.0, seed=2, prompt=LOOK +
    " Close view on a wooden table: an empty brass chamber candlestick with no candle in it, its socket "
    "empty. Behind and above it only the dark panelled wall, plain brushwork, nothing else. The lower "
    "corner of a gilt picture frame on the wall.")

work("candle/runs.npz", candle.runs, needs=["shot_candle.png"])
work("candle/wax_start.png", candle.wax_start, needs=["shot_candle.png", "candle/runs.npz"])
work("candle/wax_mask.png", candle.wax_mask, needs=["candle/runs.npz"])
repaint("candle/wax.png", start="candle/wax_start.png", mask="candle/wax_mask.png", strength=0.5, seed=1, prompt=LOOK +
    " Close view on a wooden table: a brass chamber candlestick holding a tall lit candle of cream wax. "
    "Many runs of melted wax have hardened down both sides of the candle, one over another in rounded "
    "ridges and beads, each run a little raised and catching the light, and a heap of wax has gathered on"
    " the brass socket and hangs over its rim in drips. Dark panelled wall behind. The lower corner of a "
    "gilt picture frame on the wall.")
show(lambda: explain.masked("candle/wall_start.png", "candle/wall_mask.png"), "candle/wall.png")
show("candle/wax_start.png", lambda: explain.masked("candle/wax_start.png", "candle/wax_mask.png"), "candle/wax.png")

# %% [markdown]
# ## 8. The letter K
#
# The answer that finally comes is the letter K, and the film shows it being written. A painted
# letter cannot be written: it is a picture of ink, with no order to it. So the model is used as a
# designer. It was asked for a capital K in several old hands, and the Elizabethan secretary hand
# was chosen. Its four strokes were then read off this picture and typed into `making/letter.py` as
# paths with a pen pressure along them, and a real brush engine (libmypaint, with a calligraphy nib)
# writes them. The K in the film is ink laid down by a pen over three beats, in the order a hand
# would make it.

# %%
paint("letter/model.png", size=(1024, 1024), seed=2, prompt=
    "A scan of a calligrapher's practice sheet, seen flat from straight above, even light, plain smooth "
    "cream paper filling the whole picture. In the middle, one single large capital letter K and nothing "
    "else, written by hand in black ink with a broad-edged pen held at a steady angle, so the strokes "
    "swell thick and thin; the ink is a little uneven, darker where the pen paused, paler and streaked "
    "where it ran dry. The hand is an Elizabethan secretary hand capital, as on a sixteenth century "
    "English letter: a looped stem with a flourish at its head, an arm and a leg with a long tail, quick "
    "and assured. No other letters, no words, no border, no decoration.")
show("letter/model.png")

# %% [markdown]
# A pen that lifts leaves blots, and blots are the kind of accident a model paints well. The sheet is
# shown from straight above with the pen's own K on it, the model is asked for a blot and some
# spatter inside a mask beside the letter, and the film keeps only those small marks, to drop them
# as the pen comes off the tail.
#
# The sheet from above with the mask; what the model painted; and everything dark in its answer.
# The film takes only the small marks from that last picture. The letter itself it leaves: the K
# on screen is the pen's.

# %%
work("letter/blot_start.png", letter.blot_start, needs=["room.png", "sheet.png", "shot_candle.png", "shot_glass.png", "shot_painting.png", "portraits.png"])
work("letter/blot_mask.png", letter.blot_mask)
repaint("letter/spattered.png", start="letter/blot_start.png", mask="letter/blot_mask.png", strength=0.7, seed=2, prompt=
    "Oil painting, seen from straight above: one flat leaf of thick cream paper on a wooden table, warm "
    "candlelight. In the middle of the leaf a single large capital letter K, written by hand in black "
    "iron-gall ink with a broad-nibbed calligraphy pen: thick downstrokes and hairline upstrokes, the ink"
    " pooled dark where the pen rested and paler where it ran dry, slightly uneven edges. One small "
    "errant blot of ink beside the letter and a couple of tiny spatters. Nothing else is written on the "
    "leaf. No fold or crease in the paper.")
work("letter/blots.png", letter.blots, needs=["letter/spattered.png", "letter/blot_mask.png"])
show(lambda: explain.masked("letter/blot_start.png", "letter/blot_mask.png"), "letter/spattered.png", "letter/blots.png")

# %% [markdown]
# ## 9. The border
#
# Over the last chord a border draws itself round the K and takes colour. It is the same idea as the
# K, at a larger scale: the model designs, and a pen draws.
#
# The code rules a guide (two rectangles and the corners). The model paints strapwork between the
# rules as pure line art, inside a mask that is the band between them, so the middle of the sheet
# stays empty for the K. `making/lines.py` then traces the line art back into about twelve hundred
# pen strokes. The film draws them with the same brush engine, in three passes from the large shapes
# to the small, timed across the coda.
#
# For the colour, the model is given its own line art and asked to illuminate it. What it added is
# kept as a tint, and the film lets the tint soak in under the drawn lines, travelling round the
# border in patches.
#
# The guide; the line art; the same, coloured.

# %%
work("border/guide.png", border.guide)
work("border/band.png", border.band)
repaint("border/lines.png", start="border/guide.png", mask="border/band.png", strength=0.92, seed=1, prompt=
    "A flat scan of a sheet of smooth cream paper seen from straight above, even light. On it, drawn by "
    "hand with a fine black pen, a rectangular ornamental border running all the way round the sheet, the"
    " middle of the sheet left completely empty. Pure line drawing: clean black ink outlines only, no "
    "shading, no hatching, no colour, no grey, no fill. The border is Elizabethan strapwork and knotwork:"
    " interlaced bands and loops between two ruled lines, with a Tudor rose at each corner and small "
    "scrolls along the sides.")
work("border/strokes.json", border.strokes, needs=["border/lines.png"])
repaint("border/colour.png", start="border/lines.png", mask="border/band.png", strength=0.5, seed=1, prompt=
    "A flat scan of a sheet of cream paper seen from straight above, even light. Round it runs a "
    "hand-drawn Elizabethan knotwork border in black pen, now coloured by hand as an illuminated "
    "manuscript: the interlaced bands painted in deep ultramarine blue and vermilion red, the ground "
    "between them laid with burnished gold leaf, the Tudor roses at the corners red with white hearts and"
    " green leaves, the ruled lines gilded. Rich opaque gouache and real gold leaf, the black pen "
    "outlines still showing. The middle of the sheet is left completely empty.")
work("border/tint.npy", border.tint, needs=["border/lines.png", "border/colour.png"])
show("border/guide.png", "border/lines.png", "border/colour.png")

# %% [markdown]
# ## 10. The singing
#
# Every still is made. Each portrait is now given its own voice and animated by Wan 2.2 S2V, a video
# model that is conditioned on sound: an audio encoder (wav2vec2) turns the voice into features, and
# the model paints frames whose mouth agrees with them. It is given one singer's quarter of the
# portraits as its first frame, that singer's voice from section 1, and a prompt that asks for a
# still head.
#
# The model makes 77 frames at a time at 16 frames a second, so a minute of song is thirteen chunks,
# each continued from the one before. This is the long part: about two hours a singer on a 24 GB
# card.
#
# Nothing lines the clips up with the song afterwards, because nothing needs to. Each voice file is
# as long as the mix and has its voice at the same sample, so frame *n* of a clip is the moment
# *n* / 16 seconds of the song. The film runs at 24 frames a second and takes, for each of its
# frames, the clip frame for that moment.

# %%
SINGING = (
    "An oil-painted oval portrait of one singer in Elizabethan dress with a white ruff, singing: the "
    "mouth opens and closes with the song, the head stays almost still and keeps facing the viewer, the "
    "eyes steady. The gold rim of the oval and the dark panel round it do not move.")
FRAMES = min(928, round(SECONDS * 16)) if SECONDS else 928    # 16 frames a second; the song is over at 58 seconds

for v, name in enumerate(["soprano", "alto", "tenor", "bass"]):
    sing(f"sing/sing_{v + 1}.mp4", still="portraits.png", box=(v * 384, 0, 384, 640),
         stem=f"song/{name}.wav", prompt=SINGING, frames=FRAMES)

# %% [markdown]
# The soprano on the first words, one frame from the middle of each syllable. The times over the
# frames come from the score.

# %%
from making import film                           # it loads every picture and clip above as it is imported
show(explain.lips, tall=330)

# %% [markdown]
# ## 11. The film's clock
#
# Here is the whole film on one line of time. The sound at the top was synthesized from the score.
# Everything under it was placed from the same score, in beats:
#
# ```python
# T = lambda beat: beat * 60 / BPM          # a beat of the song, in seconds
# LINE = lambda n: 0.5 + 8 * n              # the beat line n begins on
# BLOOM = T(LINE(2))                        # "three dots arose": the typing bubble comes
# QUIVER = (T(LINE(3) + 0.5), T(LINE(3) + 4.5))   # "that trembled once"
# KAY = (T(LINE(7) + 2.5), T(LINE(7) + 5.5))      # "the letter kay": the pen writes it
# ENTER = [T(64.5), T(68.5), T(70.5), T(72.5)]    # the coda: each voice's entry
# ```
#
# The dots appear on the word "three". They tremble on "trembled" and are gone by "were not there".
# The pen starts the K on the first "kay" and lifts on the second. In the coda each voice comes in
# alone, and a panel with that singer slides onto the screen on the beat of the entry. None of these
# was found by ear. They are lines of `making/film.py`, and they are right because the singing is on
# its beats.

# %%
show(explain.schedule, tall=500)

# %% [markdown]
# The camera is the same kind of thing: a list of shots, each a start time, a window on the room at
# its start and its end, and a dissolve. `making/view.py` takes a window out of the big picture with
# a perspective transform. Below, every shot's window: thin where it starts, thick where it ends.
# Shot 8 is not a rectangle. It is the view from straight above the sheet, which in the painting is
# a slanted quadrilateral; taking that window flattens the sheet so the K can be read.

# %%
show(explain.cameras, tall=620)

# %% [markdown]
# ## 12. What the code moves
#
# These are single paintings, moved by code.
#
# **The wine.** Two paintings, full and empty, identical outside the bowl. At each moment the code
# draws a surface at some height: the full glass shows below it, the empty one above, and a thin
# ellipse of lit wine is drawn on the line itself. The glass is drunk between the camera's visits.
#
# **The candle.** One painting of a tall candle. The top and the flame are moved down by the amount
# burned; the wall painting fills in above; each run of wax is revealed from the wax painting,
# growing down from its birth; and the shaft is relit as if the flame stood lower, using how
# brightness falls off down the painted candle. Then the flame goes out, and the wick, the ember and
# the smoke are drawn by arithmetic.

# %%
show(explain.wine, tall=300)
show(explain.candle, tall=400)

# %% [markdown]
# ## 13. The light
#
# The paintings come back evenly and dimly lit, and the faces smooth and pale, like porcelain. Making
# everything brighter looks washed out, because a candle does not light a room evenly. So the
# candle's light is worked out from where the flame is.
#
# The wall is treated as a flat plane behind the flame and the table as a flat plane under it. Each
# point gets the light a small flame would give it: less with the square of the distance, and less
# the more steeply the light meets the surface (Lambert's law). That light, in a candle's colour, is
# added to the painting. The sums are done in linear light, the way light adds, and the result is
# eased off at the top so that nothing burns out. The room has two states only, candle and no
# candle. It goes dark across the dissolve to the burned-out candle, where the change is hidden, and
# is lit again as the camera comes down to the sheet: someone has lit another, out of sight.
#
# The room as painted; the flame's light alone; the two together.

# %%
show(explain.lighting, tall=330)

# %% [markdown]
# The portraits get their own treatment, on their canvas before it is hung. They are shaded from the
# right, where the candle is: three quarters of a stop down on the far side of each face, a quarter
# up on the near side. The whites are brought down, the shadows warmed, the brushwork drawn out, and
# a canvas weave is laid under the paint. Last, every frame goes through a lens: a little darker
# toward the corners, by the cosine law a real lens follows, and a fine grain that is new on every
# frame, which also keeps flat dark areas from breaking into bands when the video is compressed.
#
# The singers as the model gave them, and as the film shows them.

# %%
show(explain.faces, tall=300)

# %% [markdown]
# ## 14. The envelope and the card
#
# The film opens on an envelope and closes on a card, and neither is painted for the purpose. The
# envelope is the film's own sheet of paper, flattened and folded by code. The title is type. The
# seal is a height map: a disc of wax, a stamp pressed into it, Lip Service's mark standing up from
# the pressed ground, and then light worked out from the slopes. The song starts with the first
# frame, so the envelope is over the first line, and it is still turning when the film dissolves
# through it.
#
# The card says who sang and where this file lives.

# %%
show(lambda: film.OPENING.at(2.0, film.OPEN + film.MELT), film.CLOSING, tall=360)

# %% [markdown]
# ## 15. The film
#
# Everything is made. `film.frame(t)` draws the frame at *t* seconds: it sets the wine's level and
# the candle's height for that moment, hangs the singers' frames in the painting, lays the pen's work
# on the sheet, lights the room, takes the camera's window, and puts the lens over it. The frames go
# to ffmpeg with the song.

# %%
film_file = work("three_dots.mp4", film.render, seconds=SECONDS or film.END, needs=["song/mix.wav"] + [f"sing/sing_{i}.mp4" for i in (1, 2, 3, 4)] + [
    "room.png", "sheet.png", "shot_glass.png", "shot_candle.png", "shot_painting.png", "portraits.png", "glass_empty.png",
    "candle/wall.png", "candle/wax.png", "candle/runs.npz", "letter/blots.png", "border/strokes.json", "border/tint.npy"])
print("the film:", os.path.relpath(film_file, os.path.dirname(os.path.dirname(film_file))))

# %% [markdown]
# Twelve moments of it. In a short run-through the singers hold still after their last frame.

# %%
work("stills.png", film.stills, times=[1.5, 6, 10, 17, 24, 30, 33, 41.5, 47, 51, 55, 61], needs=["three_dots.mp4"])
show("stills.png", tall=640)

# %% [markdown]
# ## 16. For YouTube
#
# Two more files, both made from what is already here.
#
# **The upload.** YouTube encodes every upload again, and gives its better codec to uploads of 1440
# lines and more. So the film is enlarged to 2560 x 1440 for the upload, and is then served better
# at every size. The sound is resampled to 48 kHz and raised until its highest peak is 1 dB under
# full, with no compression.
#
# **The captions.** Sung words are hard to catch. The subtitle file is written from the score: each
# line of the song, shown from its first beat to its last. Once more, no one had to listen for the
# times.

# %%
work("three_dots_youtube.mp4", release.youtube, needs=["three_dots.mp4"])
work("captions.srt", song.captions)
print(open(at("captions.srt")).read()[:230])
