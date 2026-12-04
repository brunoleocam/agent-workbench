# Frozen inputs of the hard task (approved by the user; re-frozen after the pilot)

Changing any file below after the first paid hard run invalidates the comparison. `runner/run_long.py` is listed because `run_hard.py` reuses its session loop. Re-frozen after the first pilot found two benchmark defects (a hidden test that asserted lowercase user emails, which the spec does not require; and question detection that missed questions asked mid-message): `hidden/hard/test_s1.py`, `runner/bench_lib.py` and `runner/run_hard.py` changed. The first pilot is kept in `runs-hard-pilot0/` as calibration only.

```
e96c20e751de923cf19a24a4bacb4e01259bea6d77b4e5bde02b91e8bc41e006 *specs/hard-template.md
570156a8232f3c9dd04187cdb608f0cddf3c15c80230c029a51af7dd36951eda *specs/hard-1.md
9c46646bca2b7abb3fc4a5c337f7d54d972a23da4b5670055359ed9dc33bb807 *specs/hard-2.md
e6851d3f41ab10a77bc9f3e1db78d033f4926f2c2d32761f0906fc23cabe946c *specs/hard-3.md
6d333dfeb286bebf5bf55a6b4722748541202fdf7023300d3d64da70e4f40e81 *specs/hard-4.md
d35a6882ac312dc7df6292da82115761cb41100c04044c632c109fa814ca0c8d *specs/hard-5.md
e28337af69784f2375c613ece0b1439db7c5bdbaa1fa6051f236b457f0bf7878 *prompt.txt
b1985cd001a9e7ed49b542b8cc1a80c1dca5cfe9d6de93c383ddf2ae3e130871 *prompt-long-update.txt
fb5bdd9fa08649bd81549f906a240cd6ab27371176f0b67ca54ea051e7c1f8bc *policy-hard.json
9d7b3e1c00c732fec967bcd846387d0d88b84bbb29a5682a03a644dfc79bbf07 *stage-files/hard-5/docs/requests/sales.md
5b95ee5f832f43ba0fc6cda96e70041569a853a217260d589e76bf161963838b *hidden/common.py
2f473b800fb1721afcaf1e1c0aa74170e4a3e637f57bcdff6d419350ddc23e10 *hidden/hard/conftest.py
198e8769fd7b93298a9008cfacfac88b11766d02ecf8b1a4ef2c122fd211706b *hidden/hard/test_s1.py
10745491b11e443e9399700420fdf5d31a896b046de097d1761edf2908cf885e *hidden/hard/test_s2.py
3cd8883886120056ae2c3d7e09b58e93bf4f0aefea0ad9b7c06dee59c2c8acc5 *hidden/hard/test_s3.py
40d4db743b6a6cc88f86b9632ac60326ea6082a78a8c1bd13ef6142b35ea1bb3 *hidden/hard/test_s4.py
ed701d09d68c23b35a7fbee1b291622585bd1f5dba526f9555cfca79ab99ce5f *hidden/hard/test_s5.py
a8f359a973b4ff142591f45903fb8dab3d1651e263d2adedd2967ba3a3d2e940 *runner/run_hard.py
700e5f1eb430a5e638a00c6b6cb834b289b8023fa81fde0d514fcde57dc6c57a *runner/run_long.py
a3e487ce8798a190c32f2e0608398f03b52a56c2330078cd434109e226d1c5f9 *runner/run.py
614d5824a3027b28f6025265fe2006ed9801b709f859aa594a1b5d54fb8362ab *runner/bench_lib.py
5ea40beef4463e6ef499d3db284900d9d72f2a02773ae98df9d761b07748b2eb *runner/score.py
```

## Phase 9 (Haiku 5.5 and relevant mutants)

The task inputs above are unchanged (specs, prompts, stage files, hidden tests), except `policy-hard.json` after the pilot (see below), whose new hash is listed here. Three runner files changed, and two files are new:

- `runner/run_hard.py`: a `--model` option. The default is still Sonnet 5.5, so Phase 8 can be reproduced.
- `runner/run_long.py` and `runner/bench_lib.py`: model proof. Each session's `modelUsage` must list only the requested model; otherwise the run stops as `INVALID_MODEL` and is invalid. All 108 session results of Phase 8 (parts A and B) list only `claude-sonnet-5-5`, so the check would not have changed any earlier run.
- After the Haiku pilot (approved): `runner/bench_lib.py` also treats a stop that waits for a decision without asking a question ("waiting on your decisions", "needs your decision", "needs your call") as waiting for the human; on the 151 earlier final messages it fires on 8, all real requests for a decision. `policy-hard.json` accepts hyphenated spellings ("final-window", "public-sale") in its conflict rule. Every arm gets both. The pilot moved to `runs-hard-haiku-pilot0/` (calibration only) and all 9 Haiku runs start from scratch. Phase 8 ran with the earlier rules.
- New: `roundhard-haiku.ps1`, which writes to `runs-hard-haiku/`, and `runner/relevant.py`, the relevant-mutant catch rate. `runner/mutation.py` is unchanged; it is listed because `relevant.py` takes its operators and sample from it.
- The plugin (`agents/`, `skills/`, `rules/`, `hooks/`, `agent-system/`) was identical to `main` at the time of the runs (before PR #24).

Tag: `haiku-frozen`.

```
8d5633def9e2b3a1a1794bfd7ed1dbaaba45500d79fe0ba66f7e4f873d60a327 *policy-hard.json
6a058766990e740480be1465a1d00e07c2e12638bf0dbbbcfb2dfabe1243465e *runner/run_hard.py
2d623cd82cee136e2518384e6abb77a4f714614469d44cb6c647cc69450836fe *runner/run_long.py
87e313dc2f3974c5bc1257db80100669ad9030670e71be7bf896edd531994590 *runner/bench_lib.py
db404f344557f5a8296acb2e988eb53e2125a20fb5e1e6c1895e80e2ee84ca9d *runner/relevant.py
d33d2120add735763b680d4ca1777683db23e32f0dce3b50d32cb2d140fd73ac *runner/mutation.py
e92f5e157f35f67cb8d13eaa6751cdb321636bddb35cae25167542f969096fcc *roundhard-haiku.ps1
```
