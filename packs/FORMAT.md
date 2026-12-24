# Event pack format

A pack is one JSON file. The screensaver checks `packs/latest.json` on start and every 6 hours, keeps the last good copy, and adds its gags to the rotation.

```json
{ "month": "2026-12", "headlines": ["NEWS BLIMP TEXT"], "gags": [ { "id": "x", "r": "c|u|r|l", "when": "day|dusk|night|eve|any", "steps": [ ... ] } ] }
```

Rarity: `c` common, `u` uncommon, `r` rare, `l` legendary. Packs may hold up to 80 gags of up to 40 steps.

Steps (one action each):

| Step | Meaning |
| --- | --- |
| `{"w":120,"run":1}` | Jimmy walks (or runs) to x (island is about -240 to 240) |
| `{"p":"pose","d":3,"f":1,"s":"Line","h":"item"}` | Pose for d seconds, face right (1) or left (-1), say a line, hold an item (`"h":0` empties hands) |
| `{"v":"kind","a":[x,y],"b":[x,y],"d":12,"id":"a","stay":1,"s":"Line"}` | A visitor travels from a to b. Sea lanes: y=-34 far, y=24 near. Sky: y=-150 to -330 |
| `{"vm":"a","b":[x,y],"d":4}` / `{"vx":"a"}` / `{"vs":"a","s":"Line"}` | Move, remove or make a visitor speak |
| `{"fx":"rain|snow|rainbow|lightning|meteors|fireworks|eclipse|aurora|flare","d":8}` | Weather and effects |
| `{"crab":x}` `{"sign":"TEXT"}` `{"sand":"TEXT"}` `{"tally":1}` `{"wait":2}` | Pinch the crab, the sign, writing in the sand, a tally mark, a pause |
| `{"snd":"ting"}` or `{"snd":"ting@1.5,wah@3"}` | For people who have sound on: play these, after that many seconds, in place of the step's usual noise. Can sit on any step above. `"hush":1` stops a line being mumbled |

Visitors, poses and props already make their own noises, so most steps need no `snd`. Good ones for a punchline: ting harp wah sad sting rimshot applause crickets fanfare till gavel boing. The full list is in `screensaver/assets/sound.js`.

Poses: stand walk run sit drink write uke fish cast reel hold lookup shake dizzy throw skim lie startled crouch admire pose slump wave umbrella read facepalm scratch lookout jacks fist fan yoga squat dance stretch carve sweep juggle cross point bow sword phone clap scope hiccup

Items: fish tiny boot coconut paper bottle leaf parcel charger fan stone book coffee scope stick string phone mirror shell broom juggle egg mallow letter kevin radio vr

Visitors: sailboat rowboat jetski yacht bigyacht pirate kayak surfer swimmer whale dolphin shark tentacle turtle duck flamingo lifering crate chest iceberg beachball balloon hotair ufo plane heli parrot pelican butterfly kite paperplane satellite seal serpent nessie raft booster tinyboat sleigh spout gull taxboat castaway

Tone: tongue-in-cheek and satirical, aimed at 40 to 50-year-olds, safe for an office screen.
