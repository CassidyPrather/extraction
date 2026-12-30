# Low Water

Every evening the machines drain the lake, and for a quarter of an hour the
drowned town is yours. See [GOALS.md](GOALS.md) for what this is trying to be.

## Play

Built with Godot 4.7.2. In a headset it stays dark until you have it on. It starts in a headset if SteamVR (or any OpenXR
runtime) is running, and at a desk if not. Add `-- --desk` to force the desk. In a headset, `-- --smooth-turn` turns you smoothly
instead of in steps, and `-- --swap-sticks` walks with the right stick and turns with the left. The revolver stays on the
right hip and the bag on the left, whichever hand you use.

| | Headset | Desk |
| - | - | - |
| Walk, turn | left stick, right stick | WASD, mouse |
| Crouch | crouch | hold C or Ctrl |
| Run | click the stick; you run till you let go of it | Shift |
| Pick up, hold | close your hand on it, or squeeze if your fingers rest on the controller; open your hand to let go | E |
| Throw | let go as you swing | left mouse button, for bottles, cups and such |
| Ferry rope | grip it and pull, hand over hand. Back in the boat early, the same brings the water sooner | hold Space; look back at the jetty to go back |
| Revolver | right hip | 1, or G to put away |
| Look closer | bring it to your face | hold the right mouse button |
| Fire | trigger | left mouse button |
| Reload | A or B breaks it open. Take rounds from the box on your belt, or push the open gun into it. Flick it shut. | R |
| Bag | let go over your left hip | E |
| Lantern | take it off its hook | F |
| Church bell | pull the rope, or shoot it | shoot it |
| Cornet | hold it to your lips; lift it for a higher note | left mouse button |
| Sleep | after an evening out: take hold of the quilt and keep hold | B, by the bed |

## Build

    pip install numpy scipy embreex Pillow scikit-image meshoptimizer
    python3 tools/textures.py && python3 tools/clouds.py && python3 tools/sounds.py
    cd tools && python3 hand.py && cd ..                      # the letters, in everybody's own hand
    cd tools && python3 things.py ../build/things.bin && python3 town.py ../build/town.bin 32 && python3 thin.py ../build/town.bin ../build/town_thin.bin && python3 stuff.py && python3 touch.py && python3 shade.py && python3 sits.py && cd ..
    godot --headless --path . -s tools/pack.gd
    godot --headless --path . --export-release Windows export/LowWater.exe

Everything in `build/` is made by those scripts, in about three quarters of an hour on four cores.

The words of the letters are in `game/letters.gd`. After changing any, run `python3 hand.py` in `tools/` and then
`godot --headless --path . -s tools/pack.gd -- ink`; until you do, that letter is shown typed. `python3 hand.py look.png`
draws all twelve side by side instead.

## Check

    tests/run.sh             bots play whole evenings, three or four minutes
    tests/vr.sh out.png      the headset path, under Monado's pretend headset
    tools/shoot.sh out/      the fixed views in tools/views.json
    godot --path . res://tools/birds.tscn     what gulls must not do (tools/walk.tscn: the same for a Heron, and tools/walk.sh out_dir films it)
    tools/fp.sh out/ gun+ letter3 reply3    what your own hands look like, and what is in them

What `town.py` last built can be gone over without looking at it (from `tools/`; each says at its top what it asks):

    python3 stands.py        does everything stand on something?      python3 clash.py      is anything pushed through anything?
    python3 seams.py         can you see through where pieces meet?   python3 flicker.py    do two faces share one plane?
    python3 strays.py        have the loose things room to lie?       python3 ghost.py      is what is drawn also solid?
    python3 glowcheck.py     does a thing in your hand take the light of the place it's in?
    python3 bare.py          what is still bare colour, with no wood, stone or cloth to it? (after whence.py)
    python3 slivers.py       does anything poke through by a hair?
