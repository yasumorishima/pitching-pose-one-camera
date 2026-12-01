# PLAN v2 — How much of a pitch's mechanics can one camera measure?

Status: **frozen 2026-11-30** (section "Freeze declaration" and `src/score.py` FREEZE). Nothing had been compared
with a reference before the freeze commit.
v1 → v2: changes from an independent plan review, each checked against the OBP source files (see "Review log").

## Question
A team or a coach usually films with **one** camera. From one view, how close do standard pitching
measures come to a 3D reference, and which angle should you film from?

OpenBiomechanics (OBP) has published an **eight**-camera triangulation vs Theia3D (`computer_vision/splat`:
median 3.5 cm). OBP has not reported the single-camera case or pitching measures (literature not searched).

## Data (public, CC BY-NC-SA 4.0, Driveline OBP Computer Vision project)
- Trial `OBP_movement_BaseballThrow_001` (62.7 mph — not representative of game pitching): eight genlocked
  OptiTrack Prime Color videos, cameras 15–22, 360 fps, global shutter; Drive IDs from
  `computer_vision/4d_reconstruction/obp4d/fetch.py`; sha256 + bytes recorded.
- Theia3D C3D of the same trial: segment 4x4 transforms, read with ezc3d `data["rotations"]` (4×4×19×T, mm).
- Provisional intrinsics (`computer_vision/calibration/results/`). The Theia→rig alignment
  (`theia_alignment.json`) was fitted on COCO keypoints triangulated from **all 8 cameras**
  (`fit_code_available: false`), so it is used **only** for figures and camera geometry, never for scoring.
- Edgertronic 69.1 mph (4 cams) and iPhone 70.3 mph (240 fps, rolling shutter): no reference known →
  **development data** only. Step 1 lists the Drive `theia3d_output` folder; any other Theia-scored trial
  becomes extra development data, not scoring data.

## References
- **R1 = Theia3D**, measures computed in Theia's **native lab frame** (mm, +Z up), no alignment needed.
  Joints = segment origins: shoulder `*_uarm`, elbow `*_larm`, wrist `*_hand`, hip `*_thigh`, knee `*_shank`,
  ankle `*_foot`; plus `pelvis`, `torso`. Theia is markerless software, not ground truth. Theia's hip/shoulder
  are deep joint centres, COCO's are surface points.
- **R2₋c = our triangulation over the other 7 cameras** (RANSAC-DLT, same detector; declared 2026-11-30 in
  `src/reference3d.py`: score ≥ 0.5, inlier ≤ 15 px, ≥ 3 inlier views, lags 0). "Single view vs R2₋c" =
  what is lost by geometry alone (shared detector bias cancels and is invisible there).
- **Floor** = R2 (all 8) vs R1 on each measure = definition + detector difference; reported first.
- Gate: R2 vs R1 median joint residual after similarity fit ≤ 5 cm (declared now). If it fails, stop; do not
  switch detectors to pass it.

## Arms (single view, camera c)
- **A2D**: angles in the image plane, image y-axis as vertical (the coach's condition). Compared with the
  **3D** R1 angle — the coach's real question ("is my 2D angle the true angle?"). A camera-corrected-vertical
  column is reported separately.
- **A3D**: monocular 2D→3D lifter on the same keypoints; angles from the lifted skeleton (scale-free).
- Optional third arm: MediaPipe BlazePose world landmarks (only if its model-card licence checks out).

## Measures (exact formulas in code + tests before scoring)
- Throw direction = rear-ankle→lead-ankle horizontal at foot contact.
- Stride = ankle–ankle distance ÷ (thigh + shank length).
- Lead-knee flexion, elbow flexion at foot contact; at release.
- Trunk forward tilt at release (in the plane of throw direction and vertical).
- Arm slot at release = shoulder→wrist angle above horizontal in the frontal plane.
- Hip–shoulder separation at foot contact: **A3D only** (transverse rotation is depth; not identifiable in A2D),
  horizontal projection with declared vertical.
- Layback proxy = forearm projected on the plane ⟂ humerus vs the trunk long axis on that plane; undefined when
  the elbow is within 30° of straight; **A3D only**. Theia's segment-based ER is reported alongside, not as target.
- Primary metric: **RMSE over the whole time series (video frames 800–1099)** per measure; event values secondary.

## Events and timing
- Release (decided 2026-11-30, owner chose option (ii)): the first video index at which a gap between ball and
  fingers is visible, judged by eye on the dev cameras 17 and 21 only → **index 975** (both cameras: ball at the
  fingertips at 974, gap at 975; checked by eye on video frames, image not kept in the repo). OBP's 950 (contributor,
  `release_keypoints.csv`, window 935–964) shows the ball still in the hand in every camera looked at (17, 19, 21);
  event values at 950 are reported as a sensitivity row, next to the declared ±2 frames.
- Foot contact (computed 2026-11-30, `src/theia_ref.py`): `measures.foot_contact` on Theia's lead (right) ankle
  height, tol 20 mm, over the whole C3D → **video 861** at offset +1 (862 at 0); the toes give 859. Planned wording
  was: foot contact from Theia foot-segment
  height/velocity with thresholds frozen on the development throws' detected ankles (those throws are not
  downloaded, so the 20 mm tolerance already declared in `measures.py` was used, height only).
- Frame index (decided 2026-11-30): every frame number in this project and in both OBP offsets is the 0-based
  decoder index. Evidence: OBP `4d_reconstruction/obp4d/dataset.py` extracts with ffmpeg `select=between(n,…)`
  and `-start_number <first>` (file number = ffmpeg's 0-based `n`); `splat/obp_splat/dataset.py` seeks with
  OpenCV `CAP_PROP_POS_FRAMES` and its `--c3d_frame_offset` help reads "C3D array index minus decoded video
  index"; our `detect2d.py` counts `cap.read()` from 0. The burned-in counter (index + 1) is not used.
- C3D offset: 4d pipeline +1, splat 0, offset study minimum +0.5 frame. Primary +1 (declared); report 0, +0.5
  (interpolated), +1, and events ±2 frames as sensitivity.
- One declared low-pass filter applied to every source (Theia smooths internally).

## Models (code licences checked: rtmlib, mmpose, MotionBERT, ViTPose, MediaPipe Apache-2.0; VideoPose3D
CC BY-NC; Ultralytics AGPL → not used)
- 2D: rtmlib + RTMPose-m (ONNX, CPU). 3D (chosen 2026-11-30): MotionBERT-Lite in-the-wild checkpoint
  `FT_MB_lite_MB_ft_h36m_global_lite`, HF revision 370a919, sha256 9811155…148f; every 7th frame (51.4 fps) of
  700–1199; details and gate (e) result in `src/lift3d.py` and CLAUDE.md. RTMW3D-L not chosen (image-based, not a
  lifter of the same keypoints).
- Weights are trained on research-only datasets (e.g. Human3.6M, AIC, Halpe): downloaded at run time, never
  committed, URL + sha256 recorded, README says "research-use weights".

## Freezing (n = 1 throw)
- Development uses only: Edgertronic and iPhone throws (no reference) and **2 dev cameras** (chosen now: 17, 21).
  The 6 others (15, 16, 18, 19, 20, 22) are scored once.
- Frozen as numbers before scoring: frame window, keypoint confidence threshold, filter, lifter fps/window,
  vertical and throw-direction definitions, event thresholds, offset, detector and lifter versions.
- Later changes → AMENDMENTS with reason; both results reported.

## Gates (each must be able to fail; planted defects verified to trip them)
- (a) Known-answer tests: synthetic skeleton with set angles under random rotation/scale → exact values; sign-flip
  and L/R-swap mutations must fail the tests.
- (b) R1 reprojected into the dev cameras (figure-only alignment): median px to detections ≤ declared threshold;
  +5 frames and L/R swap must exceed it.
- (c) Throwing arm (fastest wrist) = right/left as declared; a mirrored video flips it.
- (d) All 8 decoded videos have equal frame counts; a dropped-frame plant fails.
- (e) Lifter bone-length coefficient of variation ≤ threshold.
- Download sha256 match.

## What can be claimed
- One throw, one athlete, this rig (global shutter, calibrated intrinsics). Not "a phone", not population
  estimates; "best angle" is a case study. Frames are not independent.

## Licence and use
- Derived numbers/figures CC BY-NC-SA 4.0 with attribution (also data-derived constants inside code); code MIT.
- OBP defines commercial as including intent to profit "now or in the future", and forbids **any** use by
  employees/contractors of professional sports organizations → owner decides before publishing.

## Compute
- GitHub Actions CPU in a public repo. Raspberry Pi does not run inference.

## Review log
- v2 (2026-11-01): opus plan review. Verified myself: `theia_alignment.json` note + `fit_cameras` 15–22 +
  `fit_code_available: false`; splat `theia.py` segment map and `data["rotations"]`; LICENSE-DATA wording.

## Freeze declaration (2026-11-30, before any single-view measure was compared with a reference)
Freeze commit `4407c22` (was `38a7e73` before the 2026-12-01 history rewrite; old → new IDs in
`HISTORY_REWRITE.md`); scored once in `640ef79` (was `eebc673`).
All values live in `src/score.py` (`FREEZE`), `src/lift3d.py`, `src/reference3d.py`, `src/theia_ref.py`.
- Throwing arm left, lead leg right. Events (video index): release 975, foot contact 861; sensitivity ±2 frames
  (max |error|) and release 950 (OBP's statement). C3D offset +1 primary; 0 and +0.5 (linear interpolation).
- Time-series window 800–1099 (RMSE over frames where both series are defined; n reported).
- Filter: zero-phase 2nd-order Butterworth low-pass 20 Hz at 360 Hz on joint positions of every source (Theia also
  smooths internally at 30 Hz). Keypoint score < 0.3 → that joint is undefined (A2D).
- A2D: image vertical (0, −1). The planned "camera-corrected vertical" column is **dropped** (no time left to
  define it without reading R1; noted here, not an amendment).
- A3D: MotionBERT-Lite as in `src/lift3d.py`; lifter frame is image-aligned, so up = image up (0, −1, 0), the same
  assumption a single uncalibrated camera has. Throw direction from its own ankles at foot contact. Gate (e) failed
  on the dev cameras (arm bone-length CV 0.13–0.25 > 0.10): every A3D number carries the per-camera gate (e) flag
  (owner's choice (i)).
- R1: Theia segment origins, up +Z, own throw direction. Theia's segment-based ER is **not** reported (dropped).
- R2 / R2₋c: `results/r2`, moved into Theia's lab frame by ONE similarity transform fitted R2(all) → R1 over
  800–1099 on the 12 limb joints at offset +1, applied to every R2₋c; so R2's vertical, heading and scale come from
  R1. Gate: median residual of that fit ≤ 5 cm, else stop.
- Measures: `src/measures.py`; A2D gets stride, knee and elbow flexion, trunk tilt, arm slot; A3D and references
  also hip–shoulder separation and layback proxy (elbow ≥ 30° flexed). Optional MediaPipe arm: **dropped**.
- Cameras scored: 15, 16, 18, 19, 20, 22; dev cameras 17, 21 reported separately and marked "dev".
- Detector rtmlib 0.0.16 Body balanced (sha256 in `src/score.py`), lifter weights sha256 in `src/lift3d.py`.
