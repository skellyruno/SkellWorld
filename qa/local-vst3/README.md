# SKELLY LOCAL VST3 QA KIT — 2026-12-02

The Linux VST3 is an internal engineering build, not a Windows delivery to the owner. Build and test locally first; use GitHub Actions for Windows x64 and final release checks. The owner tests the verified Windows binary in physical FL Studio and provides listening approval. Use this for all Skell audio-plugin projects; use appropriate native build/host or application tests for non-plugin projects.

## Start of every development chat

1. Resolve the current active repository branch, commit and existing PR; read its AGENTS.md, SkellWorld/AGENTS.md, and current Quick4 repository standard. Do not replace newer work with old ZIPs. Protect approved UI, automation IDs, old presets, plugin identity and project states.
2. Locate `SKELLY_QUICK4_OFFLINE_KIT` in Library (inventory if search misses it), plus the matching SDK cache. Verify actual bytes against known checksums and each project's pins; never swap JUCE versions silently. The December 1 source-cache ZIP observed in this environment has SHA256 `635863f6d0787e7a8e86e68a7036781f08eb22c4993ba57593f2b195927a4c9d`, with pinned JUCE 8.0.12 recorded as `29396c22c93392d6738e021b83196283d6e4d850`. The cache includes other pinned dependencies; match them to the target repository. If newer verified compatible archives exist, prefer those. Retain existing build objects, source checkout and offline SDK overlay. Do not overwrite system libc/DNS or needlessly redownload packages. Source cache and CMake cache may not persist across runtimes: discover and recover, do not assume.
3. Locate this kit, `SKELLY_LOCAL_VST3_QA_KIT_2026-12-02.zip`, in Library or `qa/local-vst3` in SkellWorld's lifecycle QA branch. Read the documentation and source. Reuse the verified local toolchain (g++, CMake, Ninja, Xvfb; optional Pedalboard and NumPy). Configure each repository's declared native targets and dependency overrides with `FETCHCONTENT_FULLY_DISCONNECTED=ON` before the helper's build step. Never silently use a stale cache for a different source tree.

## Commands (run locally on Linux x64)

```sh
# Project-specific: source the verified compatible SDK overlay env.sh, if required.
python local_vst3_qa.py build /path/to/existing/build --target Project_VST3 \
  --output /path/to/evidence/build --jobs 1

# A real packaged binary, not the source-linked renderer:
python local_vst3_qa.py probe '/path/to/Plugin.vst3' --juce /path/to/pinned/juce \
  --commit EXACT_SOURCE_COMMIT --output /path/to/evidence/probe --xvfb

# Optional independent offline effect host; JSON values use host-reported parameter names.
python local_vst3_qa.py host '/path/to/Plugin.vst3' --commit EXACT_SOURCE_COMMIT \
  --output /path/to/evidence/pedalboard --rate 48000 --block 257 --instances 2 \
  --seconds 60 --timeout 180 --parameters /path/to/params.json --xvfb
```

Use a clean source checkout or record dirty changes and content hashes. `--commit` is a caller-supplied provenance label; verify it against the actual binary/source before invoking. The helper validates the build-cache disconnect setting but not all dependency pins. `probe` compiles the small independent SDK component host, dynamically loads the packaged module, initializes it, sets up its default audio busses, processes finite stereo or mono output at the advertised default layout, stops and unloads. Default matrix: 44.1 kHz/128, 48 kHz/257, 96 kHz/64, 192 kHz/257. Override with repeated `--case RATE:BLOCK` for supported layouts/rates. It supports single-class effects only, not instruments or multiple effect classes, and does not exercise optional sidechains, controller/editor, parameter automation or saved state. Unpaced duration measurements are not realtime DAW timing. The Pedalboard path attempts full host state restoration, parameter readback, finite audio, and sequential multiple-instance offline renders. It is not a concurrent or paced realtime host. Use `--audio` for a private local rate/channel-matched WAV and keep private audio out of Git. Host commands isolate HOME and kill the full child process group on timeout; logs and JSON preserve the actual result. Use unique evidence directories per revision/test. A timeout is failure, never a pass.

## Mandatory progression beyond smoke tests

- Run project-specific DSP/unit and regression tests, exact historical state recall, real audio A/B at matched level, latency, aliasing, denormal/NaN/peak checks. Exercise real enabled effects, factory and user presets, automation, bypass, mode switches, tempo sync and sidechains. Profile multiple active instances and sustained paced callbacks; log missed deadlines, p95/p99, memory growth and latency. Do not use the empty/default rack smoke results as performance evidence for active effects.
- Use Quick4 real native capture → inspect → fix → recapture at supported scales and actual menus, motion and interactions. Reuse project-local `.quick4/project.json` contract. Use shared `qa/EditorLifecycleStress.h` where available (SkellWorld PR #22) to test actual native VST3 GUI peer lifecycle, including at least 40 close/hide/show/destroy cycles during continuous audio, with an external timeout. Test stopped playback, save/reopen, project transitions and host exit. A detached renderer is not a hosted editor test.
- REAPER (independent DAW) and Skell Studio (own host) are intended targets for actual DAW integration, recording, transport, project state and UI lifecycle. Run those real applications when available; retain version, project/test fixture, results and captures. Never claim REAPER or Skell Studio ran if only the SDK probe, Pedalboard, or Quick4 ran. REAPER is not installed in this initial environment; Skell Studio hosted VST3 tests are not yet established. Do not invent installations or use the user as the internal QA operator.
- Batch verified local changes, use existing draft PR, push exact matching source, and use GitHub for Windows VST3 compilation and host validation. Never cancel main/production/release/manual CI. Do not merge unverified work or distribute a known-freezing plugin as stable. Windows FL Studio physical testing and owner listening approval remain separate release gates. Provide only the Windows artifact for user testing, never the Linux binary unless explicitly requested.

## Initial real verification (Skelliere)

Binary provenance label `9463c3ee6e626c01f6e189b98616ba61755328a4`; actual Linux `.so` SHA256 `5244750bb64ffdfa962b252758848afd6b78bbae2ec097f0cbde97267ec0eb07`. Reused the existing offline JUCE build; cached build passed. SDK probe passed four rate/block cases: 8,337 process calls total, finite outputs, default-state zero reported latency, no unpaced call exceeding its block budget. This is the default/empty rack, not a full DSP benchmark. Pedalboard 0.9.23 timed out during loading before any audio, state or automation test; direct SDK probe passed. Cause of Pedalboard timeout is unverified. REAPER, Skell Studio, full active-chain stress and physical GUI/FL Studio tests remain outstanding. See included JSON and logs.

## Continuity and portability

Centralize implementation and rules, don't fork a new build tool for each plugin. Keep each project's explicit target names, dependency pins, plugin-specific state fixtures and host tests in that repo; share the runner and QA contract centrally. Carry forward the latest source commit, binary hash, test evidence and remaining failures in each handoff. The reusable kit is deliberately small: it references the separately verified JUCE/SDK archives rather than duplicating dependencies. This is a starter test system, not proof that every project already supports the full matrix.

## V2 follow-up — 2026-12-02

Use `host --raw-normalized` with Pedalboard 0.9.23 for high-parameter-count plugins. This process-local opt-in adapter temporarily replaces only Python's eager range-inference initialization hook, restores that hook immediately after construction, and uses native normalized values. No changes to plugin code, automation IDs or installed files. `--parameters` in this mode is a list of exact `index`, `name`, `value` entries; reject ambiguous/mismatched identities. Duplicate names remain distinct by index. Fresh-instance recall compares every reported parameter, not a lossy name-keyed map. Do not assume compatibility with later Pedalboard versions. Raw normalized values are not physical units. `controller` probes the actual binary's controller and every parameter ID/text conversion without the Python wrapper. Use a new evidence directory.

```
python local_vst3_qa.py controller BUNDLE --juce PINNED_JUCE --commit EXACT_SHA --output EVIDENCE/controller --xvfb
python local_vst3_qa.py host BUNDLE --commit EXACT_SHA --output EVIDENCE/host --raw-normalized --parameters FIXTURE.json --instances 2 --rate 48000 --seconds 5 --xvfb
```

Verified Skelliere 9463c3e binary: native controller enumerated 3933 distinct IDs, 11799 successful text conversions; Pedalboard's standard wrapper times out in eager inference, raw-normalized path passed default and active Skellay fixtures at 48/96/192 kHz, all 3933 parameters restored without mismatches. 21 duplicate display names are preserved. Offline sequential multiple-instance renders are not paced deadline benchmarks. Do not claim full host compatibility, GUI lifecycle or FL Studio approval. Exact active fixtures are tied to this commit; regenerate and validate for newer projects. Original v1 smoke results remain in the prior kit. Use the newer recovered Quick4 external host (`b0c9aeb`, see its EXTERNAL_HOST.md) for native editor and paced checks rather than creating a competing implementation. Its historical archived evidence is from different plugin revisions and does not verify 9463c3e. Attempted cold host configure stopped at juceaide build; reuse compatible cached host artifacts if available.

### REAPER / Studio backends (implemented test entry points, not DAW-verified)

`reaper_qa.py` and `reaper_smoke.lua` prepare a disposable isolated project with an explicitly supplied legitimate REAPER executable and preconfigured disposable resource profile (dummy device, no production projects, scan only the copied bundle). Lua syntax checked with Lua 5.4; missing executable correctly reports blocked. Real REAPER installation/download unavailable here; actual scan/project state test remains unverified. Do not redistribute or bypass REAPER evaluation/licensing. Official API: https://www.reaper.fm/sdk/reascript/reascripthelp.html. Use exact enumerated FX name and parameter index/name; verify profile isolation and identity before claiming a pass. No offline audio/render or GUI stress claims from this initial state test.

`studio_vst3_probe.rs` is a test-only example for `crates/os-vst3/examples/skell_qa.rs`, based on Skell Studio PR #23's public `Module::load`, `Library::create`, `Plugin`, `HostedEffect` API. With its pinned offline Rust toolchain and dependencies, use `cargo run --locked --offline -p os-vst3 --example skell_qa -- BUNDLE 48000 257 5 auto` under an external process timeout. Loads the actual Studio host crate, enumerates IDs, changes a continuous parameter, processes finite audio and restores a state into a fresh instance. Rust compilation and real Studio execution not verified in this Linux runtime. No shipping DSP or UI changes.
