# Developer guide

For a playable build, use the [Windows release](https://github.com/martininightll-ctrl/ShanCheng/releases/tag/v0.1.0). The repository contains the C++ modules and authoring code. The editable art library, compiled maps, motion bank and voice assets are separate inputs.

## Compile the modules

The reference build uses the Win64 source distribution of Unreal Engine 5.9, Visual Studio 2022 with C++ game development tools, and the Windows SDK. The editor module uses Niagara's internal headers for this engine version. For Windows, the runtime uses the engine's nvEncode dependency for optional capture.

Set the UE_ROOT environment variable to the folder containing your Engine directory. From a PowerShell terminal at the repository root, run the following.

```powershell
$project = (Resolve-Path './Project/ShanCheng/ShanCheng.uproject').Path
$build = Join-Path $env:UE_ROOT 'Engine/Build/BatchFiles/Build.bat'
& $build ShanChengEditor Win64 Development "-Project=$project" -WaitMutex
& $build ShanCheng Win64 Development "-Project=$project" -WaitMutex
```

Compiling builds the modules. The editor's startup map is /Game/Maps/Hongyadong. Opening an asset-free clone will report a missing map. The packaged content in Releases is for the standalone game and cannot be used as an editable source library.

## Follow the code

| Starting point | What to trace |
| --- | --- |
| [SCSession.cpp](Project/ShanCheng/Source/ShanCheng/SCSession.cpp) | Scene bootstrap, session lifetime, save files and input dispatch |
| [SCLook.inl](Project/ShanCheng/Source/ShanCheng/SCLook.inl) | Mouse deltas, right-stick velocity, pause behavior and camera preferences |
| [SCMove.cpp](Project/ShanCheng/Source/ShanCheng/SCMove.cpp) | Movement, stairs, driving views, camera obstruction and the post-physics correction |
| [SCRemote.cpp](Project/ShanCheng/Source/ShanCheng/SCRemote.cpp) | Possession transfer between the operator and V01, jet flight and landing |
| [SCMidnight.cpp](Project/ShanCheng/Source/ShanCheng/SCMidnight.cpp) | Calls, pursuit, decoys, retries and endings |
| [SCAssembleCommandlet.cpp](Project/ShanCheng/Source/ShanChengEditor/SCAssembleCommandlet.cpp) | Translating the scene manifest into Unreal assets |
| [hyc.py](Tools/layout/hyc.py) | The neighborhood generator and its component builders |

## Production inputs

- The project root is two levels above the .uproject. The level compiler reads intermediate geometry, textures and a scene manifest in Assets/Derived. The editor commandlet defaults to the hyc scene. Build against a copy of your project when experimenting with the import path.
- The Python modules use NumPy, SciPy, Pillow, Shapely, rasterio, pyproj, fontTools, resvg-py, mapbox-earcut and other specialized authoring packages. Some modules load files as soon as they are imported. The [survey documentation](GeoData/HYC/README.md) explains which layers are public.
- The runtime expects meshes, textures, animations, maps and materials under Content. The scene description is in Content/SCData/Hongyadong.json. Audio and animation rely on separate .scpcm, .scvis and .scmotion files.
- Authored text, Chinese place names and dialogue strings remain in their original language. The public configuration omits the local Android file-server settings. Internal captures and route tests refer to the production machine's D:/ShanCheng folder. Normal standalone play does not require that path.

## Release validation

The Windows build was reassembled from both parts, verified against its SHA-256 digest and extracted to a new directory. The root executable passed 118 automated checks there. Separate camera tests exercise input gain, cursor recapture, pause behavior, disk persistence and the two shortcuts. These checks use synthetic inputs.

To inspect the public source without proprietary content, run the standard-library check from the repository root.

```powershell
python Tools/check_public.py
```

The check parses the project descriptor, inspects the scene tables, verifies the available survey layers and checks the Python files for syntax errors. It does not launch Unreal Engine.
