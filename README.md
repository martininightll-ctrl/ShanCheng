# ShanCheng · Hongyadong

**A playable slice of Chongqing, built in Unreal Engine 5 by Vanso AI.**

[**Download the Windows demo**](https://github.com/martininightll-ctrl/ShanCheng/releases/tag/v0.1.0) · [**60-second gameplay trailer**](https://github.com/martininightll-ctrl/ShanCheng/releases/download/v0.1.0/ShanCheng_Trailer_60s.mp4) · [Source guide](BUILD.md) · [Credits](CREDITS.md)

[![Hongyadong at night, captured in the game](Hongyadong.png)](https://github.com/martininightll-ctrl/ShanCheng/releases/tag/v0.1.0)

At midnight, Echo Radio's phone rings. Her own number is on the screen. The caller is forty years in the future, and something has followed the signal back.

Walk down from Cangbai Road, ride the lift to the riverside or drive along the Jialing. Pick up a delivery at Vanso HQ to unlock V01, a robot you pilot from home. The other robot, Yusu 001, is looking for you.

This first district has **one thriller chapter, eight neighborhood errands and two driving challenges**. The streets and skyline draw on elevation data, OpenStreetMap and reference photographs. The businesses, characters and story are fictional. The game uses Chinese menus and synthesized Chongqing dialect dialogue. The guide below is in English.

## Play on Windows

Download **both** parts of the ZIP. The green Code button downloads the source files.

| File | Instructions |
| --- | --- |
| [Windows · Part 1](https://github.com/martininightll-ctrl/ShanCheng/releases/download/v0.1.0/ShanCheng-Hongyadong-Win64-v0.1.0.zip.001) | Save the .001 file in an empty folder. |
| [Windows · Part 2](https://github.com/martininightll-ctrl/ShanCheng/releases/download/v0.1.0/ShanCheng-Hongyadong-Win64-v0.1.0.zip.002) | Save the .002 file beside it. Keep both names unchanged. |
| [Join-Windows.cmd](https://github.com/martininightll-ctrl/ShanCheng/releases/download/v0.1.0/Join-Windows.cmd) | Optional helper. It joins the two local files and checks the ZIP hash. [Read the script](Join-Windows.cmd). |
| [Checksums](SHA256SUMS.txt) | SHA-256 for the individual parts, helper and trailer. |

1. Place the two parts and **Join-Windows.cmd** in the same folder. Run the helper and wait for **Verified**. Alternatively, use 7-Zip to combine the parts.
2. Right-click the resulting ZIP and select **Extract All**. Keep the folder structure intact.
3. Open the extracted folder and choose an entry point below. The first load may take a little while.

| Entry point | First move |
| --- | --- |
| **Hongyadong/ShanCheng.exe** | Start or resume free roam. Press **Tab**, then **8** to track the headset delivery. |
| **Play_Yusu001.cmd** | Start the thriller immediately. Press **E** to answer. Expect sudden sounds and pursuit. |
| **Play_V01.cmd** | Try the robot immediately. Press **B** at home, hold **Space** to fly briefly, then release to descend. |

The two shortcuts leave your campaign intact. No editor or account is needed to play. Use Windows x64 with DirectX 12 and Shader Model 6. Allow **10 GB** for both parts, the assembled ZIP and the extracted game.

The combined ZIP is 2,792,191,752 bytes. Its SHA-256 is `ae650427ee320be7291cacd295783a6f0a3e8543f952146c543d0ebd2e885d1e`.

## Controls

| Action | Keys |
| --- | --- |
| Walk, run, jump | **WASD**, hold **Shift**, **Space** |
| Look, zoom, recenter | **Mouse**, **wheel**, **C** |
| Talk, choose, open journal | **E**, **1–9**, **Tab** |
| Enter or exit car, change driving view | **F**, **V** |
| Brake, lights, horn | **Space**, **L**, **H** |
| Return home, connect to V01 | **Home**, **B** |
| Change time or weather, take photos | **T**, **Y**, **P** |
| Start story, look behind, drop audio decoy | **X**, hold **Q**, **Space** during pursuit |
| Camera options, menu, toggle HUD | **F6**, **Esc**, **F1** |

**Camera settings.** Press F6. From top to bottom the sliders control mouse sensitivity, camera follow, driving recenter speed, photo movement and right-stick sensitivity. Mouse and right stick default to 150%. The white line marks the original 100%. Drag a slider or select a row with W/S and adjust it with A/D or the wheel. R restores defaults inside this panel. Esc saves and returns.

**First delivery.** Take the sightseeing lift to level 11, enter Vanso HQ and go up to level 28. Accept the headset delivery. Find the noodle stall, get the cook's consent for the trial, then report back. Once V01 is unlocked, the operator stays in her apartment while you pilot the robot.

**During the chase.** Hold Shift + W. Leave the mouse still for assisted turns. Use E at the lift and hold E at the radio console. R retries the current section. Esc then 2 leaves the story.

**Save files.** Back up `Hongyadong/ShanCheng/Saved` before updating. Campaign progress, chapter endings and camera settings are stored separately under `SaveGames`.

## Inside the project

| Path | Contents |
| --- | --- |
| [Game module](Project/ShanCheng/Source/ShanCheng) | Player input, cameras, movement, vehicles, crowds, weather, sound, HUD and in-engine tests |
| [Editor module](Project/ShanCheng/Source/ShanChengEditor) | Import and assembly commandlet, materials, geometry, rigging, levels and Niagara setup |
| [Runtime data](Project/ShanCheng/Content/SCData/Hongyadong.json) | Scene and interaction tables with the original in-game text |
| [Scene tools](Tools/layout) | Python generators for streets, architecture, characters, animation and lighting |
| [Survey layers](GeoData/HYC) | OSM-derived geometry and the local projection, distributed under ODbL |

The C++ modules target Unreal Engine **5.9** on Win64. See [BUILD.md](BUILD.md) for build commands and data dependencies. This repository contains the original code and selected data. The Unreal Engine installation, editable third-party assets, character libraries and cooked content archive are excluded. A fresh clone alone cannot reconstruct the finished district. Use the [Windows release](https://github.com/martininightll-ctrl/ShanCheng/releases/tag/v0.1.0) to play.

## Test notes

This is a Development demo. On our reference PC with an i5-14400F, RTX 5060 8 GB and 16 GB RAM, a tested chase route averaged 34.2 fps at 1920 × 1080. Frame times can spike on transitions. Expect occasional clipping, shadow shimmer and repeated skyline details. Some elevations and facades are approximate.

## License

[MIT](LICENSE) applies to Vanso AI's original code. The game assets, recordings, music, video, visual identity and third-party components retain separate rights. See [CREDITS.md](CREDITS.md) for sources and attribution, including © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright) and Copernicus WorldDEM-30.
