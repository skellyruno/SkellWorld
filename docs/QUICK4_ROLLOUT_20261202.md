# Quick4 ecosystem rollout — 2026-12-02

All 30 identified plugin repositories have an isolated rollout commit containing a pinned `.quick4/project.json` and preserved/extended `AGENTS.md`. Exact contract readbacks succeeded for all 30. This is staged adoption, not a production merge or native certification. The active source branches were used for Snap and Skellay. Existing development branches and workflows remain unchanged.

Quick4 pin: `e805e0724ac71ddf58d048eaf4817a8f5660dc99` ([standard](https://github.com/skellyruno/quick4/blob/e805e0724ac71ddf58d048eaf4817a8f5660dc99/docs/REPOSITORY_STANDARD.md)). CI: 50 Python tests; Windows desktop and Windows disposable native input passed. Use verified offline source archives; do not substitute security-suffixed JUCE tags.

| Repository | Adapter mode | Rollout commit |
|---|---|---|
| skelliere-rack | native-audit | [7133dc9](https://github.com/skellyruno/skelliere-rack/commit/7133dc9b80afb22de36f9afb56ff5bd4b54bce55) |
| skell-preset-vst | native-audit | [ea9340a](https://github.com/skellyruno/skell-preset-vst/commit/ea9340ae1ef31b085ddf7580072d9a9702c5f771) |
| skell-separator-vst | native-audit | [44c84dc](https://github.com/skellyruno/skell-separator-vst/commit/44c84dc0959d740f704ae9fc1b1bd15c6b0c2481) |
| skell-spectre-vst | native-audit | [c65cbeb](https://github.com/skellyruno/skell-spectre-vst/commit/c65cbebafd3031665cf9eefab475176f5ab1ec5e) |
| skell-master-vst | legacy-router | [62643cb](https://github.com/skellyruno/skell-master-vst/commit/62643cb44b4739bd035b7d88c6856b6af04278db) |
| skell-deesser-vst | legacy-router | [3dafa09](https://github.com/skellyruno/skell-deesser-vst/commit/3dafa09fdb254b7e8a90849124c62c948c98bf87) |
| skell-silence-vst | legacy-router | [9df2321](https://github.com/skellyruno/skell-silence-vst/commit/9df2321d980c094fe73b00e1e5b2e24d3c834cae) |
| skell-flang-vst | legacy-router | [daf1f89](https://github.com/skellyruno/skell-flang-vst/commit/daf1f89ef07657f2c556082e2d0ae493e8a9879c) |
| skell-choir-vst | legacy-router | [c32fbb7](https://github.com/skellyruno/skell-choir-vst/commit/c32fbb7df9c05e091a687278fccd7c92143c1065) |
| skelltune-playground | legacy-router | [d716cde](https://github.com/skellyruno/skelltune-playground/commit/d716cde5c465834199d15c603f9ebb5695c1bcf6) |
| skell-fan-vst | legacy-router | [b56ede9](https://github.com/skellyruno/skell-fan-vst/commit/b56ede91b3a0e6c8a8e966b5a3a10a6e2c9f9220) |
| skell-adliblab-vst | custom-renderer | [0f4d742](https://github.com/skellyruno/skell-adliblab-vst/commit/0f4d742a05465efb0cbd19a8d8749a6acfc5a8c4) |
| skell-necromancer-vst | custom-renderer | [9f48e6a](https://github.com/skellyruno/skell-necromancer-vst/commit/9f48e6a330ac1c1524936ec3ce64b98583a7c9df) |
| skell-spacer-vst | custom-renderer | [6820201](https://github.com/skellyruno/skell-spacer-vst/commit/6820201bef744e714d4728f2a7a553a250f950b1) |
| skell-gate-vst | custom-renderer | [0b1c4f6](https://github.com/skellyruno/skell-gate-vst/commit/0b1c4f6f23ab4aea42bfbb3694062495eaa7926f) |
| skell-rack-vst | custom-renderer | [16e6974](https://github.com/skellyruno/skell-rack-vst/commit/16e6974fc8d5fe50e4843f22b180540b7f8c3f2d) |
| skell-afar-vst | custom-renderer | [8b7a76c](https://github.com/skellyruno/skell-afar-vst/commit/8b7a76c0b86b09635667bbbf9899963707dc0804) |
| skellay | custom-renderer | [d404c9c](https://github.com/skellyruno/skellay/commit/d404c9cf9b2b8e9d994e388e84c89900cf1e9c52) |
| skell-autotune-vst | adapter-needed | [3cdd58e](https://github.com/skellyruno/skell-autotune-vst/commit/3cdd58ec64d33bdd9a1e2583cf570e449ac61419) |
| skell-delay-vst | adapter-needed | [9926be8](https://github.com/skellyruno/skell-delay-vst/commit/9926be8ef415a19bbdbf24e2531efec9a9fed8e8) |
| MetaTuneInspiredvst | adapter-needed | [8eeb83d](https://github.com/skellyruno/MetaTuneInspiredvst/commit/8eeb83d0b1e3f8bb37a0bbd103039cd7cfa6f086) |
| EndlessSmileInspired-VST3 | adapter-needed | [af8b14f](https://github.com/skellyruno/EndlessSmileInspired-VST3/commit/af8b14f73db5a95c279f6763ae850bbb14b96dc5) |
| skell-key-vst | adapter-needed | [0d8b8e4](https://github.com/skellyruno/skell-key-vst/commit/0d8b8e485ab973e1af661de3aa47f3086cc477ed) |
| skell-scratch-vst | adapter-needed | [1294c21](https://github.com/skellyruno/skell-scratch-vst/commit/1294c2155932aa14964d065ed91bea955fd57ec9) |
| skell-stop-vst | adapter-needed | [8f231d8](https://github.com/skellyruno/skell-stop-vst/commit/8f231d8aedc39fb80e924b0b16b983c374a0eabe) |
| skell-eq-vst | adapter-needed | [91d9820](https://github.com/skellyruno/skell-eq-vst/commit/91d9820d32abfcad5598127291bcfae2e383ff28) |
| skell-chess-vst | adapter-needed | [e9f375d](https://github.com/skellyruno/skell-chess-vst/commit/e9f375d8bfad9330ee3be708ddd2dbc9770dbd05) |
| skell-maw-vst | adapter-needed | [95df799](https://github.com/skellyruno/skell-maw-vst/commit/95df7991df4cdd220d15a7669cc0774f6970e5d4) |
| skell-cast-vst | adapter-needed | [276c475](https://github.com/skellyruno/skell-cast-vst/commit/276c475d722ee3fbd2156704eeced0c38b1f5bb1) |
| skell-snap | source-needed | [43cdc80](https://github.com/skellyruno/skell-snap/commit/43cdc80302c9b30abdad6bf7d23e5b53ff6f326e) |

**Next:** validate each exact active source with its adapter; map custom renderers to strict native scene contracts; add test-only renderers for adapter-needed projects, reassemble Snap using its current archive workflow, preserve user states, compare actual audio, inspect real UI captures, and complete Windows/FL Studio verification. Do not open a mass CI build storm or merge unchecked rollout commits.
