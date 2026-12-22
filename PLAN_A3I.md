# A3I: does a 2026 image-to-3D model fix what the frozen study could not measure? (plan, 2026-12-22)

Written and committed before any A3I value was compared with a reference. The frozen study (freeze 4407c22) stays as it
is; this adds one arm and re-scores nothing. **Not blind:** the results of A2D and A3D, and the reference, were known.

**Why.** From one camera, A3D (2D keypoints lifted by MotionBERT-Lite, 2023) failed its bone-length gate on every camera and
missed the elbow (25-41°) and the trunk (12-32°). Models released since read the 3D body from the image itself.

**Arm A3I.** InstantHMR medium, fit 2 (released 2026-11, weights pinned in `src/mesh3d.py`), its defaults, every frame of 700-1199, no
calibration, no tuning. Chosen because its authors publish weights that run on a CPU; SAM 3D Body itself needs an accepted
access request and was not used. Seen before this plan: development cameras 17 and 21 only, without any reference (overlay
and bone lengths: arm bones vary 4-7 %).

**Scoring.** `tools/score_a3i.py`, with the frozen functions, filter, events, window (800-1099) and offset (+1), against Theia (R1).
- Primary (`A3I`): camera image-up as vertical, exactly as A3D.
- Secondary (`A3I_level`): true vertical in the camera frame, from the calibration, as a phone knows it from its tilt sensor.
  A3D is given the same (`A3D_level`), so that only the model differs.
- Mean joint error in cm (12 joints) after a per-frame similarity fit (PA-MPJPE), for A3D and A3I.

**Decision rules**, on the six scored cameras (17 and 21 reported apart):
- A3I is *better* than A3D on a measure if its RMSE is lower on at least 5 of 6 cameras.
- A measure is *usable from any angle* with A3I if RMSE <= 10° on all 6; *usable from some angles* if on at least one.
- Bone gate (e) as before: variation <= 0.10 for all eight limb bones.
- Run once. All seven measures and all cameras are reported, also where A3I is worse.
- One throw, one athlete: no claim about other pitchers, other sports or phones.
