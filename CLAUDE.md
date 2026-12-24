# CLAUDE.md — pitching-pose-one-camera

Working rules for Claude Code (cloud or local). This file is the source of truth for this project; the owner's
local notes are not visible to cloud sessions.

## Session protocol (cloud)
The owner starts a cloud session (environment 「クラウド許可1」, full network) with just 「続き」.
1. Read this file and `PLAN.md`, then continue from the first unfinished item in **Next tasks**.
2. Before ending, update **Next tasks** and add a dated line to **Progress log** in this file.
3. Cloud can push only its session branch: open a PR to `main` and merge it yourself (own repo). Use a merge
   commit (not squash) when the PR contains the freeze commit, so its hash stays in `main`'s history.
4. Write replies to the owner in Japanese (です/ます). Do not claim anything you did not run in this session;
   say where each number was measured (cloud / GitHub Actions).
5. No `gh` CLI in cloud (use the GitHub MCP tools); `workflow_dispatch` returns 403 from cloud, so the workflows
   here run on **push to main** of the files they watch (see `.github/workflows/`).

## Progress log
- 2026-11-01 (local + Raspberry Pi + GitHub Actions): repo created; PLAN v2 after an independent plan review
  (blocking point: `theia_alignment.json` was fitted on keypoints triangulated from all 8 cameras, so R1 is
  scored in Theia's own lab frame). Step 1 (`inputs.yml`): 8 videos × 1,406 frames, 1280×720, 360 fps; Theia3D
  C3D 19 segments × 1,406 frames at 360 Hz; sha256 in `inputs/download_manifest.json`. Step 2 (`detect2d.yml`,
  run 41281835535): rtmlib keypoints for frames 700–1199 on all 8 cameras, a person in every frame; camera 19
  also sees a seated person in the background in every frame and the rule picked the pitcher (looked at
  overlays of camera 19 index 700 and 950 and camera 17 index 950). `src/measures.py` + 24 known-answer tests;
  `tools/mutate_measures.sh` plants 10 formula defects, all caught.
- 2026-11-01 (cloud): `python src/fetch.py` works in cloud — 8 videos + C3D (134,296,812 B) in 25 s, all 9 sha256
  equal to `inputs/download_manifest.json`; `work/` deleted afterwards.
- 2026-11-29 (cloud): discussion only, nothing run. An outside video-based 3D reconstruction of broadcast
  pitching footage (one fixed catcher-side three-quarter view) reported that elbow motion around release could
  not be reproduced from that view — the failure this study expects for depth-heavy measures. Added task 7.
  x.com cannot be fetched from cloud (DNS fails): ask the owner for screenshots.
- 2026-11-30 (cloud, environment "Default"): task 1, from `results/kp2d` only (no Theia value read).
  Frame index = 0-based decoder index for us and for both OBP offsets (evidence in `PLAN.md`, Events and timing).
  Sync (`src/sync_check.py`, `results/sync/`): leave-one-out 7-camera triangulation with the OBP provisional
  calibration (`src/rig.py`, pinned OBP commit 331af0d, sha256-checked). Elbows + wrists, frames 900–999:
  fractional lag of every camera −0.70 … +0.21 frame (cam17 +0.12, cam19 −0.13); all-camera median reprojection
  2.9–5.1 px. Planted lags +3 (cam21), −2 (cam17), +1 (cam19), −1 (cam15) were found as +3.16, −1.88, +0.87,
  −1.29. So no camera is a frame or more out of step; the cam17/19 difference seen by eye is not a lag.
  Throwing arm (`src/throwing_arm.py`, `results/throwing_arm.json`): left wrist 95th-percentile image speed
  3.0× (cam17) and 4.3× (cam21) the right → **left** (all 8 cameras agree), by the detector's labels.
  First DLT version over-weighted reference camera 19 (its residual came out 0.0 px); fixed, with a test.
  9 new tests (38 pass in total); planted defects in triangulation, lag sign and the arm filter each fail a test.
  The videos could not be downloaded here: "Default" blocks drive.google.com (proxy 403).
- 2026-11-30 (cloud, second session; Google Drive reachable): task 1 looked at. `src/fetch.py` again (8 videos + C3D,
  22 s, sha256 equal to the manifest). Overlays of cameras 17, 19, 21 at index 940/950/960
  (`results/task1/overlay_17_19_21_940_950_960.jpg`). (a) The ball is in the detector's **left** (red) hand in
  all three views → the arm decision (left) stands. (b) The left wrist triangulated at index 950 from the other
  six cameras (15, 16, 18, 20, 21, 22; median residual 6.3 px) reprojects to 25.7 px from the cam17 detection
  (on the ball, near knee height in that image) and 9.3 px from the cam19 one (shoulder height in that image):
  one 3D point, so the height difference is viewpoint (`tools/view_check.py`, `results/task1/view_check_950.json`).
  Cam17's left elbow is 41.9 px off (forearm foreshortened from that view). **New finding: the ball is still in
  the hand at 950 and 960 in all three views**; it leaves the hand at index ~975 (cam17: at the fingertips 974,
  a gap at 975; cam19 and cam21: separated by 976; `results/task1/ball_hand_960_984.jpg`), with the hand near
  ankle height in the images. OBP's `release_keypoints.csv` (commit 331af0d) covers video frames 935–964 (only its frame
  column was used). Release = 950 is therefore not adopted silently: see Next task 2.
- 2026-11-30 (cloud, third turn): owner chose option (ii) for the release frame. Looked at cameras 17 and 21 one
  frame at a time over 970–978 (`results/task1/release_17_21_970_978.jpg`): ball at the fingertips at 974, gap at
  975 in both → release = **975** declared in `PLAN.md`; 950 kept as a sensitivity row. No code constant held 950
  (comment in `throwing_arm.py` updated; the one in `detect2d.py` still says 950 and is left alone, because editing that file re-runs `detect2d.yml` on push to main); the throwing-arm window 900–999 still contains 975.
- 2026-11-30 (cloud, fourth turn): task 3, R2 / R2₋c built from `results/kp2d` (no Theia value read; no single-view
  measure compared). `src/reference3d.py`: per frame and joint, RANSAC over camera pairs + score-weighted DLT,
  declared before any R1 comparison: score ≥ 0.5, inlier ≤ 15 px, ≥ 3 inlier views, lags 0. Frames 700–1199:
  R2 (all 8) defines 99.8 % of joint-frames, median inlier residual 4.72 px, median 7 inlier views; the eight
  R2₋c sets 99.2–99.8 %, 4.45–4.68 px (`results/r2/summary.json`, npz per set). Inlier rate by camera 69–91 %,
  lowest cam21 (69.3 %): it looks down from above; its hips (57 / 45 %) and head points agree least, and it drops
  to 62 % over 1050–1199 (cam17 94 %). Plant: cam21 x + 40 px → its inlier rate 5.2 % (`plant_21_40.json`).
  5 new tests (43 pass); `tools/mutate_reference.sh` plants 4 defects (no RANSAC, inlier test flipped, no
  minimum view count, no score filter), all caught. Looked at R2 reprojected into cams 17 and 21 at 900/950/975/
  1050 (`results/r2/reproj_r2_cam17_21.jpg`): on the body; cam21's own detections scatter at 1050.
- 2026-11-30 (cloud, fifth turn): task 4, R1 from the Theia C3D (`src/theia_ref.py`; positions only, no angle or
  measure computed or compared). C3D: 19 segments × 1,406 frames, 360 Hz, Theia 2023.1.0.3161, its filter 30 Hz,
  no C3D events. Up: head > pelvis > both ankles in 100 % of frames along +Z (best other signed axis 13 %).
  Lead foot = right as declared, but only when the path is measured 700 → release (right 1.10 m, left 0.92 m);
  over 700–1199 the left foot wins (2.83 vs 1.25 m, back leg swings through after release), so the first rule
  failed its own check and was changed to stop at release. Leg-lift peak video 609 (right ankle 728 mm, before the
  2D window). Foot contact (`measures.foot_contact`, right ankle, tol 20 mm, release 975, offset +1) = **video
  861** (offset 0: 862); the same rule on the right toes gives 859. Images of cams 17/21 over 750–900
  (`results/r1/foot_contact_17_21.jpg`): the foot is near the floor from ~840 and flat by ~861, so 861 is the
  foot-flat moment rather than first touch; kept as declared (toes 859 lies inside the ±2-frame sensitivity).
  Joint arrays are written to `work/r1_joints.npz` only (not committed). 2 new tests (45 pass);
  `tools/mutate_theia_ref.sh` 3/3 planted defects caught.
- 2026-11-30 (GitHub Actions): `inputs.yml` after PR #7 (run 46422834568): tests passed; the informational MEGA step
  failed at `apt-get install megatools` (security.ubuntu.com connection failed), so download/check/commit were
  skipped. Not re-run: `rerun-failed-jobs` returns 403 from cloud. The previous run (after PR #6) passed in full.
  Candidate fix (owner's call): `continue-on-error: true` on that step.
- 2026-11-30 (cloud, sixth turn): task 5, A3D lifter. Licences from primary sources: MotionBERT code Apache-2.0
  (GitHub LICENSE and huggingface.co/walterzhu/MotionBERT LICENSE); RTMW3D in mmpose (Apache-2.0) is image-based,
  so it would not lift the same keypoints as A2D → **MotionBERT-Lite**, checkpoint
  `FT_MB_lite_MB_ft_h36m_global_lite` (the one its docs/inference.md names), HF revision 370a919, weights
  64,099,897 B sha256 9811155…148f (trained on Human3.6M → research-use, in `work/` only). COCO→H36M as MMPose
  (`mmpose/apis/inference_3d.py`, commit 759b39c). `src/lift3d.py`: every 7th frame of 700–1199 (72 frames,
  51.4 fps), whole-clip box normalisation, flip averaging, as `infer_wild.py`. Dev cameras 17 and 21 only.
  **Gate (e) failed** at the declared 0.10 (`results/a3d/summary.json`): legs 0.04–0.12, arms 0.13–0.25 (cam17
  left upper arm 0.21, forearm 0.22; cam21 0.16, 0.25). The lifted arm length follows the 2D length
  (correlation 0.63–0.76; 2D CV 0.25–0.39 → 3D 0.16–0.25): depth is partly recovered, foreshortening leaks.
  Frames-shuffled plant: 0.04–0.49, so the gate separates real from planted only on the arms. Figure
  `results/a3d/lifted_cam17_21.jpg` (image overlay + side view, 861/910/952/973/994): human-shaped, red left arm on
  the ball arm; no mapping bug seen. Threshold and model not changed; owner decides (Next task 5).
  3 new tests (48 pass), `tools/mutate_lift3d.sh` 4/4 caught. Lesson: an in-place sed mutation that keeps the
  file size, restored within the same second, leaves a stale `__pycache__` .pyc that Python keeps loading (a test
  failed on correct code); plant defects only in a temp copy (the `tools/mutate_*.sh` scripts do).
- 2026-11-30 (cloud, seventh turn): owner chose option (i) for gate (e). Freeze prepared: `src/score.py` (FREEZE
  constants, numpy zero-phase Butterworth, R2→R1 similarity, RMSE + events + sensitivity), PLAN.md "Freeze
  declaration", empty `AMENDMENTS.md`. 6 new tests (54 pass); `tools/mutate_score.sh` 8/8 caught (3 survived at first:
  reflection fix, similarity scale, ±2 window; tests strengthened). Dry run on dev cams 17/21 only (no reference
  read): A2D/A3D values in range, e.g. cam17 A2D arm slot at release −44.8° (hand low at release).
- 2026-11-30 (cloud, seventh turn, after the freeze): FREEZE commit 38a7e73 merged (PR #10, merge commit 656f888).
  `python src/score.py` run **once** (5 s, cloud; `git diff 38a7e73 -- src/` empty). Gate R2 vs R1 2.0 cm (pass).
  Floor R2 vs R1: 2–5° on knee, elbow, trunk, arm slot; separation 5.3°, layback proxy 10.0° (n 159).
  Best single view camera 18 (−70°, pitcher's right/front): A2D knee 4.2°, A3D knee 2.6°, A3D trunk 16.8°; elbow
  is poor from every view (A2D 14–39°, A3D 25–41°). A3D gate (e) failed on all 8 cameras. Vs R1 ≈ vs R2₋c, so
  the error is the single view. `results/score/` (README.md tables, score.json, camera_geometry.json,
  timeseries_18_19_16.png, looked at).
- 2026-11-30 (cloud, eighth turn): task 7. README rewritten with the frozen results (table of 6 scored cameras
  checked number by number against `results/score/score.json`) and a GIF (`tools/make_gif.py` →
  `results/score/one_camera_skeleton.gif`, 2.6 MB, 41 frames 840–1000, cams 18/19/16 with 2D skeleton and knee/elbow vs
  Theia; frames 861 and 976 looked at). Arm bone-length CV across all cameras 0.07–0.30 (README says "up to 30 %").
- 2026-11-30 (cloud, eighth turn): profile README (yasumorishima/yasumorishima PR #24, merge f7ccc27): section 5
  one-line "(in progress)" entry replaced by the result, the GIF (raw URL checked: 200, 2,562,189 B) and a Method
  details block; no link removed, markers unchanged (checked by diff).
- 2026-11-30 (cloud, eighth turn): owner objected to showing the athlete's video image in the GIF. GIF redrawn
  with skeleton lines only (`tools/make_gif.py`: each camera's 2D skeleton + Theia joints projected into it with the
  inverse frozen similarity; 263 KB; frames 861 and 975 looked at). Same path, so the profile README shows the new
  one after merge. Rule from now on: no video pixels of the athlete in anything published (README, profile, GIFs).
- 2026-11-30 (cloud, eighth turn): the 7 check images that were video crops showing the athlete (results/task1/*.jpg,
  results/r1/foot_contact_17_21.jpg, results/r2/reproj_r2_cam17_21.jpg, results/a3d/lifted_cam17_21.jpg) were
  removed from `main`; the log lines above that name them now refer to checks made by eye, with the numbers kept.
  They (and the first GIF, commit of PR #12) remain in git history: removing them there needs a history rewrite
  + force push, which cloud cannot do (owner's call, from local).
- 2026-12-01 (PC session + RPi5, owner chose option B): repository deleted and re-created with the same name after
  `git filter-repo` removed the 8 athlete-image paths from all history (44 commits, branch-tip trees unchanged).
  Commit IDs changed: FREEZE 38a7e73 → **4407c22**, score eebc673 → **640ef79**, full table `HISTORY_REWRITE.md`;
  older commit IDs, PR numbers (#1–#15) and Actions run IDs above refer to the old repository. Rulesets
  "protect-default-branch" (block deletion + force push) on main here, on baseball-cv `master` and on the profile
  `main` (set from the PC). Cloud: re-cloned (old working copy deleted), history checked: only images are
  `one_camera_skeleton.gif` and `timeseries_18_19_16.png`. Never push a branch made from the old history.
- 2026-12-01 (cloud): task 8, post-hoc with frozen code (`tools/broadcast_view.py`, `results/score/broadcast_view.json`,
  section in `results/score/README.md`). Closest to centre field: cam16 (3° off); to catcher-side three-quarter on the
  throwing-arm side: cam19 (8.5° off); none near the glove side (cam18 32° off). Elbow flexion, release 975 ± 10:
  cam16 RMSE 2D 74° / 3D 87°; cam19 2D 9.6° / 3D 104° (A3D spike to 129° at release vs Theia 11.3°).
- 2026-12-01 (cloud): `inputs.yml` MEGA step set to `continue-on-error: true`. Merging this
  runs `inputs.yml` on push to main (it watches its own file).

- 2026-12-04 (cloud, owner: README easy for non-engineers, with images): `tools/make_readme_figures.py` draws
  `results/score/camera_map.png` (top view of the 8 cameras, coloured by A2D knee RMSE) and `error_bars.png` (knee / elbow
  / trunk A2D RMSE per scored camera, 8-camera floor) **from the frozen score.json / camera_geometry.json only** (nothing
  re-scored; values printed and checked against the README table). README opens with a plain-Japanese summary.
- 2026-12-22 (cloud, owner: "recent AI has moved on, look at it"): new arm A3I = InstantHMR (2026-11, image to 3D body, runs on CPU ~0.4 s/frame
  per core; `src/mesh3d.py`), plan + code committed first (`PLAN_A3I.md`, 75cc10e), scored once (`tools/score_a3i.py`,
  `results/score/a3i.json`); frozen results untouched and reproduced by the script. Six scored cameras: joint error 13.0 → 7.1 cm, elbow
  31 → 16° (6/6), trunk with true vertical 19 → 9° (6/6); knee not better (cameras 18 / 22 worse). Looked at but not run: SAM 3D
  Body (weights need an accepted access request; do not use third-party copies), LoopPose (2D only, COCO AP 68-74, below RTMPose-m 75), RF-Keypoint (no
  weights yet). arXiv 2603.04864 (pitching from broadcast video) claims < 1° on 16/18 metrics; no code or data, reference system not named.

## Cloud reachability (measured 2026-11-01, cloud session)
| Check | Result | Proof |
|---|---|---|
| `python -m pip install gdown==5.2.0`; `python src/fetch.py --manifest /tmp/manifest_cloud.json` (Google Drive) | exit 0, 25 s | 9 files, 134,296,812 B |
| Compare sha256 + bytes of `/tmp/manifest_cloud.json` with `inputs/download_manifest.json` | **9 / 9 equal** | cam15–cam22 `.mp4` + `theia.c3d` |
Note: plain `pip` may install into another interpreter; use `python -m pip`.

## What this is
How much of a pitch's mechanics can **one** camera measure, and from which angle? Each of eight synchronized
360 fps cameras (Driveline OpenBiomechanics Computer Vision project, one 62.7 mph throw) is used alone and
compared with a 3D reference. Details, references (R1 = Theia3D, R2₋c = 7-camera triangulation), arms (A2D,
A3D) and measures are in `PLAN.md`.

## Non-negotiable discipline
1. **No comparison with R1 or R2 before the freeze.** Development uses only cameras 17 and 21 and, if found,
   the reference-free throws. Cameras 15, 16, 18, 19, 20, 22 are scored once, after the freeze.
2. **Freeze = a commit** that pins every number (frame window, keypoint confidence threshold, filter, lifter
   and its input fps/window, vertical and throw-direction definitions, event thresholds, C3D offset, model
   versions + weight sha256). Changes after it go to `AMENDMENTS.md` with the reason; report both results.
3. **Gates must be able to fail**: verify each new gate with a planted defect (see `tools/mutate_measures.sh`).
4. **Look at images before handing anything over** (`tools/overlay.py`); give numbers with every figure.
   Check images made from video frames stay in `work/` or `overlays/` (git-ignored) and are **never committed**;
   anything committed or published shows skeleton lines only, never video pixels of the athlete (owner, 2026-11-30).
5. Licence: data CC BY-NC-SA 4.0 + **no use at all by employees/contractors of professional sports
   organizations**. Never commit videos, the C3D or model weights (weights come from research-only datasets).
   Numbers and figures derived from the data are CC BY-NC-SA 4.0; code MIT. Never name the club whose job
   posting the owner uses as a yardstick (the data source credit to Driveline is required and fine).
6. One throw, one athlete: never write population claims or "phone" claims.
7. Never suggest paid plans, upgrades or paid services (e.g. GitHub Pro), not even as a side note. If a feature is not available for free, say so and work around it for free or leave it (owner, 2026-12-01).

## Next tasks (in order)
1. (Done 2026-11-30, see Progress log.) Detector's left = ball hand; cam17/19 height difference = viewpoint.
2. (Done 2026-11-30.) Release = index 975 (owner chose option (ii); `PLAN.md`, Events and timing).
3. (Built 2026-11-30.) R2 / R2₋c in `results/r2/` (`src/reference3d.py`). Still open, only inside the frozen
   scoring: gate R2 vs R1 median joint residual ≤ 5 cm after similarity fit (R2 is in the camera-19 frame, m).
4. (Done 2026-11-30.) R1 = `src/theia_ref.py` (+Z up confirmed; lead foot right; foot contact video 861,
   release 975). Joint arrays only in `work/`; re-create with `python src/theia_ref.py`.
5. (Done 2026-11-30.) Lifter MotionBERT-Lite; gate (e) failed on the arms; owner chose (i): report with the flag.
6. (Done 2026-11-30.) Freeze 4407c22 (was 38a7e73), scored once: `results/score/README.md`. Do not re-run for a new number;
   any change goes to AMENDMENTS.md (all six cameras, both arms, offsets 0 / +0.5 / +1, events ±2 frames).
7. (Done 2026-11-30.) README + GIF; profile README entry (PR #24 there).
8. (Done 2026-12-01.) Broadcast-like views: `results/score/README.md`, last section.
No task is left.

## How to run
- In cloud: `pip install gdown==5.2.0 opencv-python-headless==4.10.0.84 ezc3d==1.7.2 rtmlib==0.0.16
  onnxruntime==1.20.1 numpy pytest`, then `python src/fetch.py` (videos into `work/`, sha256 must match the
  manifest; works in cloud, measured 2026-11-01), `python -m pytest -q tests`, `bash tools/mutate_measures.sh`, `python src/detect2d.py --cameras 17`.
- No video needed (runs in "Default" too, measured 2026-11-30): `python src/sync_check.py [--plant 21:3]` (fetches
  the OBP calibration from raw.githubusercontent.com into `work/calibration`), `python src/throwing_arm.py`, `python src/reference3d.py [--plant 21:40]`
  (~7 min for 9 sets, cloud), `bash tools/mutate_reference.sh`, `python src/theia_ref.py` (needs
  `work/theia.c3d`), `bash tools/mutate_theia_ref.sh`,
  `python -m pip install torch==2.5.1 --index-url https://download.pytorch.org/whl/cpu timm` then
  `python src/lift3d.py --cameras 17,21 [--plant shuffle]` (5 s, cloud; fetches weights from huggingface.co),
  `bash tools/mutate_lift3d.sh`.
- On GitHub Actions: `inputs.yml` and `detect2d.yml` run on push to `main` of their own files; results are
  committed back by the bot (pull before pushing).
- Not available: the OBP-CV MEGA backup listing (`megatools ls` asks for a login), so other Theia-scored
  throws are still unknown.

## Data access and credits
Drive IDs: `src/fetch.py` (copied from OBP `computer_vision/4d_reconstruction/obp4d/fetch.py` at commit
21d089e3). Calibration: https://github.com/drivelineresearch/openbiomechanics (computer_vision/calibration).
Credit: The OpenBiomechanics Project, Driveline Baseball — CC BY-NC-SA 4.0 (see README).

## 一時ファイルの置き方（2026-12-20）

- 一時ファイル（確認用スクリプト・画面写真・ログ・PR の本文の下書き）はリポジトリに置かず、セッションの一時フォルダ（クラウドは scratchpad、ローカルは決めた作業用フォルダ）に置く。
- 一時フォルダの直下にはファイルを置かない。`tasks/<作業名>/` を作り、その中だけに置く。何度も使う道具は `bin/`、終わった作業は `archive/` に移す。
- 一時フォルダの `README.md` にこの決まりを書いておき、作業の前に読む。

## 確認の量とレビュー（2026-12-23）

- このリポジトリに別の決まりがあるときは、そちらを優先する。
- 変えた所のテストを 1 回、最後に全体を 1 回。通ったテストの走らせ直しや、頼まれていない新旧の速度比較はしない。再現しにくいバグ、DB の移行、本番・認証が絡む変更、研究の測定は、必要なだけ確かめる。
- レビュー（サブエージェント・ほかのセッション・CodeRabbit）の意見は、実コード・実データで確かめてから採るか決める。反対されただけで止まらない。
- 人に見せる図・ページ・動画は、作っていないサブエージェントに厳しく見てもらって直す（最大 2 回）。渡すときに、弱い所と確かめられなかった所を書く。

## 頼み方と確かめ方（2026-12-24）

- このリポジトリに別の決まりがあるときは、そちらを優先する。凍結した研究のコードや事前登録の手順は変えない。
- サブエージェントや定期実行に頼むときは、結果・範囲・根拠にするデータ・終わりの条件を書く。細かい手順は、外すと壊れるものだけ書く。
- 画面やアプリを変えたら、テストだけで済ませず、実際に動かして結果を見る。起動や確認に手間がかかるなら、動かして確かめた手順・操作の流れ・合格の条件・証拠の出し方を `.claude/skills/verify/SKILL.md` に残す（鍵や個人情報は書かない）。
- 速さや大きさを直すときは、先に数値の目標を決め、測って直すのを繰り返す。
- 判断を誤ったら、何を知っていれば正しくできたかを考え、このリポジトリの文書に足す。
