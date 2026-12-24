# Low Water

Every evening the machines drain the lake, and for a quarter of an hour the
drowned town is yours. See [GOALS.md](GOALS.md) for what this is trying to be.

## Play

Built with Godot 4.7.2. It starts in a headset if SteamVR (or any OpenXR
runtime) is running, and at a desk if not. Add `-- --desk` to force the desk.

| | Headset | Desk |
| - | - | - |
| Walk, turn | left stick, right stick | WASD, mouse |
| Run | push the stick all the way | Shift |
| Pick up, hold | grip | E |
| Ferry rope | grip it and pull, hand over hand | hold Space |
| Revolver | right hip | 1, or G to put away |
| Fire | trigger | left mouse button |
| Reload | A or B breaks it open. Take rounds from the box on your belt, or push the open gun into it. Flick it shut. | R |
| Bag | let go over your left hip | E |
| Lantern | take it off its hook | F |
| Sleep | hold the blanket | B, by the bed |

## Build

    pip install numpy scipy embreex Pillow scikit-image meshoptimizer
    python3 tools/textures.py && python3 tools/sounds.py
    cd tools && python3 things.py ../build/things.bin && python3 town.py ../build/town.bin 32 && python3 thin.py ../build/town.bin ../build/town_thin.bin && cd ..
    godot --headless --path . -s tools/pack.gd
    godot --headless --path . --export-release Windows export/LowWater.exe

Everything in `build/` is made by those scripts, in about two minutes.

## Check

    tests/run.sh             bots play whole evenings, about a minute
    tests/vr.sh out.png      the headset path, under Monado's pretend headset
    tools/shoot.sh out/      the fixed views in tools/views.json
    godot --path . res://tools/birds.tscn     what gulls must not do (tools/walk.tscn: the same for a Heron)
    tools/fp.sh out/ gun+    what your own hands look like
