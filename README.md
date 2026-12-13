# The Simpsons Hit & Run VR for Steam Frame

I adapted [kote2345’s VR port](https://github.com/kote2345/The-Simpsons-Hit-and-Run-VR) for Steam Frame. The Frame build uses Lepton, a Vulkan stereo swapchain and the Frame controller profile. It reads PC game data from Documents and uses the bundled movie decoder. It has its own Android package ID, `com.simpsonsHitAndRun.vr.frame`.

## Build your Frame APK

Download the [install ZIP](https://github.com/astromaddie/Simpsons-Hit-and-Run-VR-Steam-Frame/releases/tag/v0.1.0) and extract it. It includes the Frame changes and installer. You supply the original Windows game and build the APK locally.

I use macOS or Linux with Python 3.11+, Git, JDK 17, Android SDK 35, build tools 35.0.0, NDK 27.2.12479018 and CMake 3.22.1. Set `JAVA_HOME` and `ANDROID_HOME`. In the extracted folder, run

```sh
python3 prepare-source.py source
cd source
bash tools/steam_frame/build.sh
python3 tools/steam_frame/verify.py android-project/app/build/outputs/apk/frame/app-frame.apk
```

Keep the local debug signing key for updates. Copy the installer folder and your verified `app-frame.apk` to the Frame. You can leave the source checkout on the build machine.

## Install on Steam Frame

Extract the [install ZIP](https://github.com/astromaddie/Simpsons-Hit-and-Run-VR-Steam-Frame/releases/tag/v0.1.0) on the headset. Exit Steam fully, open a terminal in the extracted folder and run

```sh
bash install-simpsonshitrunvr.sh --apk ./app-frame.apk --data "$HOME/Downloads/Simpsons Hit and Run"
```

The first install copies the art, movies, scripts, sound and root .rcf files from your PC installation into `~/Documents/SimpsonsHitRun` and lowercases the paths. Use the actual path to your Windows installation on the Frame. For updates omit `--data` and keep the Documents folder.

Select Lepton for the shortcut if you add it manually. I checked startup and rendering in the first level. Keep your own backup of game data and saves when moving between versions.

The installer uses Python 3.11 or newer. It adds a VR shortcut to each local Steam profile and backs up changed files beside the originals. Start Steam again after installation. Use `--check` to verify the extracted ZIP or `--no-shortcut` to add the printed path and compatibility tool yourself.

Run the installer again to update. It keeps the previous program beside `~/Games/SimpsonsHitRunVR`. To uninstall, remove the shortcut and that program directory. Keep the separate data and save folders.

## Source

The preparation script fetches [the pinned upstream revision](https://github.com/kote2345/The-Simpsons-Hit-and-Run-VR/tree/700dd629458b8a19fc06ccd8f951b8d3af112054) into a new directory and applies the Frame changes. It leaves existing checkouts alone.
