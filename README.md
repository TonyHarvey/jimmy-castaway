<div align="center">

<a href="docs/media/trailer.mp4"><img src="docs/media/hero.webp" width="900" alt="Jimmy, in a red cap and a long ginger beard, sits on a tiny desert island with one palm tree. Title: Jimmy Castaway, a desert island for your idle PC."></a>

# Jimmy Castaway

**A desert island for your idle PC.**

One man, one crab, one palm tree and more than 150 little scenes.<br>
A free screensaver in the spirit of the 1990s, for Windows, Linux, Steam Big Picture and your browser.

### [▶ Play it in your browser or download it on itch.io](https://retrotonez.itch.io/jimmy-castaway)

[Watch the 30-second trailer](docs/media/trailer.mp4) · [Install](#install) · [The story](#the-story-great-jimmy) · [How it's made](#how-its-made)

</div>

---

## Life on the island

Jimmy wants to be left alone. The world has other ideas. Leave your PC for a few minutes and something will float past, fly over or wash ashore.

<table>
<tr>
<td width="50%"><img src="docs/media/skinny-jab.webp" alt="Jimmy, suddenly slim, admires his waist, then drinks a coconut and gets his belly back"><br><b>The skinny jab.</b> It works. Then it runs out.</td>
<td width="50%"><img src="docs/media/nessie.webp" alt="At sunset, Jimmy fumbles for his phone while the Loch Ness Monster watches in a tartan hat"><br><b>A legendary visitor.</b> The photo is blurry. It always is.</td>
</tr>
<tr>
<td><img src="docs/media/prime-minister.webp" alt="Beside a flagpole, Jimmy congratulates Pinch the crab, who is wearing a bowler hat and a blue rosette"><br><b>Election night.</b> The crab wins by one vote.</td>
<td><img src="docs/media/ufo.webp" alt="At night, a flying saucer passes the moon behind Jimmy's campfire"><br><b>Did you see that?</b> Nobody ever does.</td>
</tr>
</table>

- **More than 150 scenes**, from everyday to legendary, with quiet spells in between
- **The light follows your clock:** sun, sunset, moonlight and campfire each fall on the island, the people and the boats
- **Seasons:** in December the palm gets fairy lights and Jimmy gets a Santa hat
- **Topical extras:** small monthly packs of new jokes that download by themselves
- **Sound if you want it:** waves, gulls, a crackling campfire and a lot of mumbling. It is off until you switch it on, and keeps quiet hours
- **Kind to your screen:** the picture is always slowly moving and softens after 15 minutes, to protect OLED displays
- **Runs on modest PCs:** no graphics card needed

<div align="center">
<img src="docs/media/campfire.jpg" width="49%" alt="Jimmy plays the ukulele by a moonlit campfire while a visitor listens"> <img src="docs/media/vote-crab.jpg" width="49%" alt="A small plane tows a banner reading Vote Crab">
</div>

## The story: Great Jimmy

Between the everyday scenes there is a running story, one chapter per real day. It begins with a council tax bill and gets out of hand. There are twelve chapters, all of them very British.

Your progress is saved, so a day off doesn't lose your place. [STORY.md](STORY.md) has the characters and chapters, **with spoilers**.

## Install

Get the download for your computer from [itch.io](https://retrotonez.itch.io/jimmy-castaway) or the links below.

| | Download | Then |
| --- | --- | --- |
| **Windows 10 and 11** | [Most PCs](https://github.com/TonyHarvey/jimmy-castaway/releases/latest/download/jimmy-castaway-windows.zip) · [Arm laptops](https://github.com/TonyHarvey/jimmy-castaway/releases/latest/download/jimmy-castaway-windows-arm64.zip) | Unzip it, right-click the `.scr` file and choose **Install** |
| **Linux** | [Linux](https://github.com/TonyHarvey/jimmy-castaway/releases/latest/download/jimmy-castaway-linux.zip) | Unzip it and run `sh install.sh 5` (5 is the minutes to wait) |
| **Steam Big Picture** | [On itch.io](https://retrotonez.itch.io/jimmy-castaway) | Follow the instructions in the download |
| **Any browser** | [Play on itch.io](https://retrotonez.itch.io/jimmy-castaway) | Go full screen |

**Windows** may warn about an unrecognised app, because the file isn't code-signed. Choose **More info**, then **Run anyway**. Jimmy uses the Microsoft Edge WebView2 Runtime, which Windows 10 and 11 normally include.

**Linux** needs Python 3 and either a Chromium-family browser or Firefox. On X11 it also needs `xprintidle`; GNOME on Wayland works without it.

## Make it yours

<img src="docs/media/settings.png" alt="The settings window: a list of scenes, each with a tick box and a Play button, beside a live picture of the island">

Switch any scene off or play it on demand. Choose the pace, time of day, season, sound and picture quality, or put your own headlines on the news airship.

- **Windows:** press **Settings** in the Windows Screen Saver box
- **Linux:** open "Jimmy Castaway settings" from your apps
- **Browser:** open `screensaver/settings.html`

These keys also work while Jimmy is running:

| Key | What it does |
| --- | --- |
| <kbd>N</kbd> | Next scene |
| <kbd>S</kbd> | Next story chapter |
| <kbd>R</kbd> | Start the story again |
| <kbd>E</kbd> | Special event |
| <kbd>T</kbd> | Time-lapse |
| <kbd>F</kbd> | Fireworks |
| <kbd>M</kbd> | Sound on or off (browser only) |

## How it's made

The game is one HTML page that draws on a canvas, with no frameworks. Jimmy, his visitors, the island and every boat are modelled in Python code and rendered with [Blender](https://www.blender.org/)'s Cycles. Every person, boat and prop is rendered in each kind of light, and the game blends them as the day goes by. Your computer only shows the finished pictures.

The code and the art scripts were written with Claude, an AI model, directed by a human with opinions about crabs.

| Folder | What's inside |
| --- | --- |
| [`screensaver/`](screensaver) | The game, its settings window and the finished art |
| [`windows/`](windows) | The Windows screensaver, a small Go program around the page |
| [`linux/`](linux) | The Linux idle launcher and installer |
| [`art/3d/`](art/3d) | The scripts that model and render everything |
| [`packs/`](packs) | The monthly packs and [their format](packs/FORMAT.md) |

<details>
<summary><b>Run it from the source</b></summary>

Open `screensaver/jimmy-castaway.html` in a browser. There is nothing to build.

</details>

<details>
<summary><b>Build the Windows screensaver</b></summary>

You need [Go](https://go.dev/). From the top folder:

```sh
cp screensaver/jimmy-castaway.html windows/index.html
cp screensaver/settings.html windows/
cd windows
GOOS=windows GOARCH=amd64 go build -trimpath -ldflags "-H windowsgui -s -w" -o JimmyCastaway-amd64.scr .
```

Use `GOARCH=arm64` for Arm laptops.

</details>

<details>
<summary><b>Rebuild the art</b></summary>

[art/3d/README.md](art/3d/README.md) explains how to render it. Then run `python3 art/3d/build.py screensaver/assets` and copy the files to `windows/assets` and `linux/assets`.

- `manifest.js`: Jimmy, visitors, boats and props
- `scene-day.js`, `scene-dusk.js`, `scene-night.js`, `scene-nightfire.js`: the island and sea by day, sunset, moonlight and firelight, loaded only when needed
- `lit-*.js`: people and things in sunset, moonlight and firelight, loaded only when needed
- `xmas.js`: Jimmy in his Santa hat, loaded in December only
- `flow-*.js` and `lit-*-f*.js`: every movement of Jimmy and his visitors, as short films the game unpacks when it needs them. `art/3d/film.py` and `art/3d/movements.py` make these
- `lit-m-*.js`: which way every surface faces, so that lightning, fireworks and the campfire can light people as they happen
- `act-*.js`: a few extra poses, never loaded on the light setting

`sound.js` sits in the same folder but isn't built: it is written by hand, and works out every sound in code. Copy it to `windows/assets` and `linux/assets` too. Boats, animals, poses and props bring their own sounds to a scene, and speech bubbles are mumbled. A step can play something else with `snd`.

Any picture that is missing falls back to a simple built-in drawing.

</details>

<details>
<summary><b>Where settings are saved</b></summary>

- **Windows:** `%LOCALAPPDATA%\JimmyCastaway\settings.json`. The wait time, password and on/off switch are Windows' own settings.
- **Linux:** `~/.config/jimmy-castaway/settings.json`
- **Browser:** in the browser's own storage

A new scene needs a title in `CATS` in `screensaver/settings.html`. Until it has one, it is listed under "Other".

</details>

## Ideas and bugs

Something broken, or a joke the island is missing? [Open an issue](https://github.com/TonyHarvey/jimmy-castaway/issues). For bugs, please say which system you're on.

Jimmy is an original character with his own art, story and jokes. He isn't connected to any other castaway.
