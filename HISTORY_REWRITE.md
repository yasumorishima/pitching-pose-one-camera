# History rewrite (2026-12-01)

The repository was deleted and re-created with the same name, after removing from the whole history 8 files that
showed the athlete (video crops used as check images, and the first README GIF). Files on every branch tip are
unchanged (same tree SHA; main tree `44f3c67`), there are still 44 commits, and only the commit IDs changed.
Lost: pull requests #1–#15 and the past GitHub Actions runs (their numbers in CLAUDE.md refer to the old repository).

Removed paths: `results/task1/ball_hand_960_984.jpg`, `results/task1/cam19_966_1080.jpg`,
`results/task1/overlay_17_19_21_940_950_960.jpg`, `results/task1/release_17_21_970_978.jpg`,
`results/r2/reproj_r2_cam17_21.jpg`, `results/r1/foot_contact_17_21.jpg`, `results/a3d/lifted_cam17_21.jpg`,
`results/score/one_camera.gif` (the current skeleton-only GIF is `results/score/one_camera_skeleton.gif`).

## Old → new commit IDs
| what | old | new |
|---|---|---|
| **FREEZE** | 38a7e73 | **4407c22** |
| **score once** | eebc673 | **640ef79** |
| merge of the freeze PR | 656f888 | 0249ed7 |
| main before the rewrite | ca86ae4 | 614661f |

All others (old → new): 0144d1f→15b41d6, 0b45574→d522acb, 0cb7462→d38d260, 0d65a06→c813c4b, 13d2c39→381e1ae,
143c948→cc99175, 15a90ca→6faa0f0, 1a5156d→f453346, 1bf311d→6da9830, 1cfa2f5→f318989, 2aba348→74252b3,
289fac3→f5a6a4c, 44a8350→48a8934, 47380ea→595ae7a, 4a9d11a→568582e, 854efa7→3fef4e2, 8f5e821→16326f0,
99df84b→6e15467, 9a47df3→af767cf, 9b2795f→3b2b87b, a49501b→8844968, a70a274→f6437a2, aae8fc1→83c9917,
ab7d2df→b32d5a4, b4a286e→0bb7a05, b66b1cf→76c442d, c299c89→668e12b, c7b4ef5→7aefac4, cff5baa→9d73c3b,
d144adf→f3ba038, d787476→0b4982a, d9f066e→8c8d5c9, db906c8→7add25f, dd18b2d→62ecbe1, e00a004→93bcb36,
e0cab72→1be3515, e1d7417→acac1ab, eab2376→8090d95, eabad7b→7577784, f9896f4→cfbcb96.

Full IDs (old side: only these survive; the full old→new map was not kept):
- FREEZE: old `38a7e733b7c307061d0f816b48322852ebae3ac8` → new `4407c22047f546656ae130aa1c2fdcdabc75a83b`
- score once: new `640ef795e550c4b4242bd6557e065b892d71a88d` (old full ID not kept)
- main before the rewrite: old `ca86ae40328e3cf785367927de55fd2aa7412f78` → new `614661fa51ea2d1b9a0a3b29bb383aab6812d923`

The scoring was still run once after the freeze: in the rewritten history `640ef79` (score) descends from
`4407c22` (FREEZE) and `git diff 4407c22 640ef79 -- src/` is empty.
