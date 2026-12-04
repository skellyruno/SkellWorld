# Quick4 rollout verification — exact source batch

Quick4 da1ce7221fc81e6d1bd4658cb220a0a4a0ae81a5 passed 55 regression tests and three CI workflows. This supplements, rather than replaces, the original 30-repository staged rollout catalog. Four projects have successful Windows build evidence on their original rollout revisions, three have fresh local real-editor compilation evidence (including Preset from the preceding pass). The remaining 26 have no recorded build on their rollout branch. New rollout heads require their own checks. No physical FL Studio validation or release approval.

| Project | Verified source | Windows CI | Native evidence | Updated head |
|---|---|---|---|---|
| skellyruno/skell-preset-vst | `ea9340a` | [46898763114](https://github.com/skellyruno/skell-preset-vst/actions/runs/46898763114) | fresh local 16 views plus contact sheet | [6dd4416](https://github.com/skellyruno/skell-preset-vst/commit/6dd4416e2661b9654c6165a099aca482dc47e3f9) |
| skellyruno/skelliere-rack | `7133dc9` | [46898753063](https://github.com/skellyruno/skelliere-rack/actions/runs/46898753063) | fresh local four primary scenes, contact sheet and 64 motion images; legacy renderer; owner native imports off | [84db3e1](https://github.com/skellyruno/skelliere-rack/commit/84db3e1dd48fa1ead944d8f22e3be47fe5f9a684) |
| skellyruno/skell-deesser-vst | `3dafa09` | [46896171193](https://github.com/skellyruno/skell-deesser-vst/actions/runs/46896171193) | fresh local 19 primary scenes and three popup scenes, two contact sheets | [08b522c](https://github.com/skellyruno/skell-deesser-vst/commit/08b522c436b3036ebe691b24b6b463fe2d0801f4) |
| skellyruno/skell-chess-vst | `e9f375d` | [46897426351](https://github.com/skellyruno/skell-chess-vst/actions/runs/46897426351) | local Quick4 adapter not yet verified | [4462ba6](https://github.com/skellyruno/skell-chess-vst/commit/4462ba6a12732d4b2426ee0f8461cddd90ef6758) |

DeEsser and Checkmate package metadata were invalid strict JSON despite successful builds. The updated workflow normalizes metadata before packaging and validates it; the original module hashes were unchanged by local metadata repair trials. New CI verification remains mandatory. Updated Preset and Skelliere contracts use explicit historical renderer protocols, and DeEsser now has a strict extended native audit. Production DSP and approved interfaces are not modified by these changes.

See `quick4-verification-batch-20261202.json` for the revision-specific record. Do not infer fresh build or release approval for other repositories.
