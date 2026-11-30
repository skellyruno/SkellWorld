# Quick4 offline recovery
Last verified: 2026-11-30. Recovery is not a plugin release gate.

## Locate before downloading
The root Library archive `SKELLY_QUICK4_OFFLINE_KIT_2026-11-26.zip` was present even when title-only retrieval returned no results. Check current local cache first; if missing, enumerate the paginated Library inventory sorted newest first and look for the newest compatible `SKELLY_QUICK4_OFFLINE_KIT` archive. Stop only after the search is exhausted or the correct current archive is located. Do not treat an empty semantic search as absence. The known verified baseline archive has 95,861,264 bytes, SHA256 `cd3e689c410cf4a7f6503659b0125a36c1c9e001f50b83fa29a2244d943307a6`. A newer archive needs its own verified provenance and compatible dependency version. Also recovered `SKELL_Quick4_Offline_Source_Cache_3452420.zip`, SHA256 `50074ba227363d79aed39942c82e67f4dd588bc76b59f31992d0846d28432b24`. Do not publish private Library identifiers or source archives.

## Restore
Use a stable absolute cache directory. Unpack the trusted kit once and run its existing setup script. Verify every item against its SHA256SUMS manifest. Keep verified extracted JUCE, package overlay and build objects; do not overwrite a valid cache or mix JUCE pins. The baseline kit contains JUCE 8.0.12 at `29396c22c93392d6738e021b83196283d6e4d850`, plus matching Debian 13 amd64 headers/libraries. Its original setup script checks the OS and avoids replacing system libc or toolchains. Source the generated env.sh in the shell used for configure AND build. Check pkg-config and the required executables before compiling. On other operating systems do not apply the Debian overlay.
Example, using the actual historical Rack source as a recovery smoke test (not the current release):
```bash
cd /absolute/path/to/verified-kit
sha256sum -c SHA256SUMS.txt
# Only if the matching cache has not already been restored:
bash setup-offline.sh /absolute/path/to/cache
source /absolute/path/to/cache/env.sh
export CMAKE_BUILD_PARALLEL_LEVEL=2
cmake -S /absolute/path/to/rack-source -B /absolute/path/to/rack-build -G Ninja \
  -DCMAKE_BUILD_TYPE=Release '-DCMAKE_CXX_FLAGS_RELEASE=-O0 -DNDEBUG' \
  '-DCMAKE_C_FLAGS_RELEASE=-O0 -DNDEBUG' -DJUCE_PATH="$JUCE_PATH" \
  -DFETCHCONTENT_FULLY_DISCONNECTED=ON -DSKELLIERE_BUILD_UI_RENDERER=ON
cmake --build /absolute/path/to/rack-build --target SkelliereRackUIRenderer --parallel 2
xvfb-run -a -s '-screen 0 1920x1200x24' /absolute/path/to/rack-build/SkelliereRackUIRenderer --output /absolute/path/to/new-captures
```
Use the selected project's real renderer flags/target for other projects. Configure `juceaide` may take longer than one execution window. If the tool interrupts, resume the SAME build directory; do not delete CMakeCache or objects, and do not run overlapping Ninja builds. Optional GTK/WebKit probes were missing in the verified local Rack configuration; the renderer used JUCE_WEB_BROWSER=0, so no browser dependency was introduced or hidden. Do not apply this assumption to other projects. The old source manifest referred to a handoff/ relative path; verify the exact archive digest at its actual extracted location.

## Actual validation, 2026-11-30
- On Debian 13 amd64, kit manifest and individual package checks passed; ALSA, FreeType, Fontconfig and GL pkg-config probes passed.
- Replayed the existing Skell Preset Linux renderer pinned at `074553c2bddf17513b86f791cc10fab241995b0f` under Xvfb: four fresh actual JUCE captures, zero errors. This is an old executable, NOT a current-source build.
- Recompiled historical Skelliere Rack source `7cd4196aef0a86d78a07c97ef9e02973fc04b6ba` (source ZIP SHA256 `afe547b5702d7ca11cf5b37412a082f16c6d656ea979c7874d34b41568ea0a21`) from verified offline dependencies. JUCE helper configuration passed, plugin SharedCode linked and renderer linked. Resumed the same Ninja cache after execution interruptions. Ran native renderer twice: four scenes per run, all 1260x790, valid nonblank captures. Inspected actual contact sheet. Renderer SHA256 `e68ffbff6c3f0f2decc74abbe1fba50ab6dd2d57a531eb35b61398020be315c4` is for this particular compiled binary, not a reproducible-build promise.
- No current plugin changes or release certification. Fresh current-revision source build and screenshot inspection remain mandatory for later edits. Windows/FL Studio tests separate.
- Skell Motion is a non-JUCE editor. Use its real Chromium application screenshots and native desktop checks; a successful plugin Quick4 run does not verify Motion's UI.
