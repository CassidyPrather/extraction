# Low Water: scope and goals

*Working title. A restart of Extraction, 21 December 2026.*

> Every evening the machines drain the lake, and for a quarter of an hour the
> drowned town is yours. Be back in the boat when the water comes.

## Why the first version wasn't good

Judged from the two playtests and its own best screenshots:

1. **Nobody composed anything.** Big flat fields, props spread evenly, one dark
   grey-olive value from edge to edge. There was no view worth stopping for.
2. **It chased realism with the wrong tools.** Scanned textures on crude shapes
   look worse than either good realism or an honest style.
3. **It was wide, not deep.** Five valleys, a dozen guns, 354,000 lines, 176,000
   words of docs, and the pistol couldn't be drawn from the holster.
4. **Looking was too expensive.** A good still took 16 to 35 minutes, so almost
   all the checking was done by tests, and tests can't see.
5. **The clock, the exit, the danger and the story were four separate systems,**
   each needing its own explaining.

What did work in the headset was close, physical and a little funny: shooting out
a walker's camera, the finger animations, cupboards, the holster glow, a small
shed to poke around in.

## The idea

One drowned town in a reservoir. At dusk the machines open the dam to work on the
lakebed. You are in a small boat over the town when the level drops, and you ride
it down past the church tower until the keel sits on the square.

**The water does five jobs:** it is the clock, the map, the difficulty, the
spectacle and the way out.

- The lowest streets have the best things and flood first.
- When the water returns, the boat floats. If you're in it, you're out.
- You never need a timer, an extraction point or a tutorial about either.

**You are returning things, not looting them.** People left in a hurry. They
write to ask for something back: the clock from the house with the blue door. A
letter is the quest, the directions and the story. Bring it home and a window
lights up on the far shore. Nothing is bought and nothing has a price, as in the
original pillars.

**The Herons** are the machines: tall, three-legged, wading, unhurried. They are
salvaging the same town. You see what they see, because their eye is a lamp. Stay
out of the light, or put the lamp out.

**One gun:** a chunky revolver. Break it open, drop the rounds in, flick it shut.
Every shot is heard.

## What it should look like

Stylised and lit like a painting, with clean bevelled shapes and no photo
textures.

- **Colour tells you depth.** Rose and gold where the sun still reaches, limewash
  and terracotta in the upper town, then a weed line, then teal and ink below.
- **Everything below the old surface is wet:** dark and shining when the water
  has just left it, drying as you watch.
- **Every view has a big, a middle and a small shape,** one bright place the eye
  goes to, and somewhere to walk to.
- **Warm means people, cold means water, red means machines.** Nothing else gets
  those colours.

## In scope: one evening, done properly

| Thing | Count |
| - | - |
| Town, about 120 m across, walkable end to end in 2 minutes | 1 |
| Boathouse to come home to | 1 |
| Houses you can go into | 5, and the church and its tower |
| Letters | 5 |
| Kinds of machine | 1 |
| Guns | 1 |
| Length of an evening | about 12 minutes |

## Out of scope until this is good

More maps, more guns, crafting, weather to manage, hunger, wounds, attachments,
skill trees, multiplayer, anomalies, procedural anything the player would notice.
(Each evening has its own sky, six in turn: light, not a system. The one with
mist hides you a little better.)

## Done means

1. **Pictures.** Sixteen fixed views, listed in `tools/views.json`, taken after every
   visual change. Each one has to be a picture you'd stop for. Someone who hasn't
   seen the notes scores them; anything under 7 out of 10 is still being worked on.
2. **It plays.** A bot does the whole evening: down, letter found, Heron dodged,
   back in the boat, window lit. Another bot misses the boat and loses its bag.
3. **It's forgiving.** Every grab, holster and loading contact is at least 12 cm
   across, and anything put away comes out again. Both are tested.
4. **It's fast.** 90 Hz on an RTX 3080. This machine can't measure that, so the
   budget is under 4 million triangles and 900 draw calls a view at the
   headset's own sharpness, counting shadows and reflections, until a headset says otherwise. If a frame takes
   too long the game drops street reflections, then resolution, by itself.
5. **It's small.** The game itself is under 3,000 lines; the modelling, painting and tests may grow with the town
   (about 12,000 lines in all by December). These goals stay on two pages.

## Rules for the work

- Look first. No new system while a view is failing.
- If something is bad, replace it. Don't tune it for a week.
- Cassidy is asked to play and react, never to design, test or triage.
- If the look or the ride down in the boat isn't special by the first playtest,
  call it a flop and stop.

## Tools

Godot 4.7 (Mobile renderer, OpenXR), with models built by Python scripts. A
picture takes seconds and there's no compile step. The Rust version stays where
it is, untouched, until this has earned its place.
