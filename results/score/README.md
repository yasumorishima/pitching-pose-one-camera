# Frozen scoring results (run once, 2026-11-30, cloud)

One throw, one athlete (OBP `BaseballThrow_001`, 62.7 mph, left-handed). Freeze commit `4407c22` (was `38a7e73`, see `HISTORY_REWRITE.md`); code `src/score.py`.
Data: The OpenBiomechanics Project, Driveline Baseball — CC BY-NC-SA 4.0. Numbers and figures here: CC BY-NC-SA 4.0.

Gate R2 vs R1: median joint residual after the similarity fit **2.0 cm** (≤ 5 cm, pass; n = 3600).
A3D gate (e) (bone-length CV ≤ 0.10): **failed on every camera**; A3D numbers carry that flag.

Camera position (Theia lab frame via the frozen similarity; azimuth 0° = in front of the pitcher along the throw, +90° = pitcher's left / throwing-arm side):

| camera | role | azimuth | elevation | distance |
|---|---|---|---|---|
| 15 | scored | -146° | 21° | 5.3 m |
| 16 | scored | -177° | 24° | 4.1 m |
| 18 | scored | -70° | 24° | 5.4 m |
| 19 | scored | +29° | 24° | 5.3 m |
| 20 | scored | +133° | 23° | 4.2 m |
| 22 | scored | -107° | 28° | 4.5 m |
| 17 | dev | +115° | 21° | 5.0 m |
| 21 | dev | +68° | 32° | 4.3 m |

Floor (R2, all 8 cameras, vs R1), RMSE over frames 800–1099:

| measure | RMSE |
|---|---|
| stride | 0.058 (n 300) |
| knee_flexion | 1.994 (n 300) |
| elbow_flexion | 3.303 (n 300) |
| trunk_tilt | 4.305 (n 300) |
| arm_slot | 3.511 (n 300) |
| hip_shoulder_separation | 5.324 (n 300) |
| layback_proxy | 10.021 (n 159) |

A2D vs R1 (Theia, offset +1): RMSE over frames 800–1099 (degrees; stride as a ratio). d = dev camera.

| measure | 15 | 16 | 18 | 19 | 20 | 22 | 17d | 21d |
|---|---|---|---|---|---|---|---|---|
| stride | 0.299 | 0.524 | 0.101 | 0.378 | 0.16 | 0.237 | 0.14 | 0.324 |
| knee_flexion | 19.597 | 27.929 | 4.169 | 27.503 | 14.787 | 13.511 | 17.112 | 20.227 |
| elbow_flexion | 17.642 | 31.301 | 39.16 | 14.428 | 34.733 | 35.53 | 25.426 | 32.94 |
| trunk_tilt | 52.712 | 59.854 | 19.649 | 57.981 | 49.343 | 36.617 | 39.761 | 67.054 |
| arm_slot | 23.758 | 22.796 | 29.449 | 14.12 | 36.713 | 35.834 | 30.633 | 34.681 |

A2D vs R2₋c (other 7 cameras): RMSE over frames 800–1099 (degrees; stride as a ratio). d = dev camera.

| measure | 15 | 16 | 18 | 19 | 20 | 22 | 17d | 21d |
|---|---|---|---|---|---|---|---|---|
| stride | 0.275 | 0.476 | 0.082 | 0.32 | 0.215 | 0.267 | 0.187 | 0.319 |
| knee_flexion | 20.929 | 29.027 | 3.318 | 29.167 | 15.594 | 13.742 | 16.506 | 19.92 |
| elbow_flexion | 18.918 | 31.378 | 39.219 | 14.751 | 34.252 | 36.233 | 25.56 | 32.373 |
| trunk_tilt | 53.988 | 61.366 | 20.96 | 59.42 | 50.291 | 38.263 | 40.114 | 68.754 |
| arm_slot | 23.25 | 23.799 | 28.666 | 14.289 | 37.725 | 34.857 | 31.677 | 35.392 |

A3D vs R1 (Theia, offset +1): RMSE over frames 800–1099 (degrees; stride as a ratio). d = dev camera.

| measure | 15 | 16 | 18 | 19 | 20 | 22 | 17d | 21d |
|---|---|---|---|---|---|---|---|---|
| stride | 0.185 | 0.134 | 0.106 | 0.309 | 0.219 | 0.139 | 0.097 | 0.234 |
| knee_flexion | 13.371 | 18.907 | 2.605 | 11.784 | 10.907 | 5.209 | 11.728 | 26.236 |
| elbow_flexion | 25.184 | 32.468 | 40.572 | 34.754 | 26.528 | 25.345 | 26.999 | 35.479 |
| trunk_tilt | 30.024 | 29.397 | 16.784 | 22.505 | 12.651 | 12.278 | 19.126 | 32.384 |
| arm_slot | 24.818 | 26.739 | 25.235 | 21.601 | 45.272 | 47.325 | 42.694 | 48.185 |
| hip_shoulder_separation | 34.703 | 47.75 | 10.979 | 38.195 | 24.465 | 19.385 | 18.852 | 25.661 |
| layback_proxy | 34.832 | 30.498 | 42.097 | 30.091 | 53.62 | 22.414 | 61.025 | 25.53 |

A3D vs R2₋c (other 7 cameras): RMSE over frames 800–1099 (degrees; stride as a ratio). d = dev camera.

| measure | 15 | 16 | 18 | 19 | 20 | 22 | 17d | 21d |
|---|---|---|---|---|---|---|---|---|
| stride | 0.148 | 0.117 | 0.077 | 0.252 | 0.269 | 0.154 | 0.152 | 0.219 |
| knee_flexion | 15.134 | 19.486 | 2.903 | 12.445 | 11.731 | 6.016 | 11.117 | 25.045 |
| elbow_flexion | 24.558 | 32.104 | 38.844 | 33.326 | 25.58 | 24.661 | 26.69 | 34.043 |
| trunk_tilt | 32.272 | 31.601 | 18.257 | 24.744 | 13.558 | 14.198 | 18.102 | 30.615 |
| arm_slot | 25.101 | 28.132 | 25.034 | 23.205 | 46.694 | 47.002 | 44.391 | 49.98 |
| hip_shoulder_separation | 33.578 | 45.275 | 11.27 | 32.808 | 26.989 | 18.487 | 19.325 | 25.737 |
| layback_proxy | 38.838 | 38.475 | 44.589 | 29.549 | 59.004 | 25.902 | 63.678 | 26.357 |

Event values, offset sensitivity (0 / +0.5 / +1), events ±2 frames and release 950: `score.json`.
Figure: `timeseries_18_19_16.png` (knee, elbow, trunk tilt for cameras 18, 19, 16 vs R1).
Reading notes: the 2D trunk tilt is unsigned (angle from image vertical), so it cannot show the backward lean before
foot contact that R1 shows as negative; A3D uses image vertical as 'up'. Elbow spikes come from frames where the 2D
detector lost the arm. Vs R1 and vs R2₋c are close, so most of the error is the single view, not the reference.

## Broadcast-like views, elbow around release (post-hoc, task 8)
Added after the scoring, with the frozen code unchanged (`tools/broadcast_view.py` → `broadcast_view.json`).
Window: release 975 ± 10 video frames; Theia's elbow flexion at release 11.3°.

| broadcast view | closest camera | off by | elbow RMSE 2D / 3D lift | elbow at release: 1 camera 2D / 3D vs Theia |
|---|---|---|---|---|
| centre field (behind the pitcher) | 16 | 3° | 74° / 87° | 31.5° / 106.9° vs 11.3° |
| catcher side, three-quarter, throwing-arm side | 19 | 8.5° | 9.6° / 104° | 6.9° / 129.2° vs 11.3° |

- From behind (camera 16) the elbow around release is not measurable in 2D or 3D.
- From the catcher-side three-quarter view (camera 19) the 2D image angle stays within about 10° here, but the
  3D lift fails badly (a spike to ~130° at release; also visible in `timeseries_18_19_16.png`).
- The layback proxy is undefined for Theia at release (elbow less than 30° flexed), so it cannot be scored there.
- No camera is close to a glove-side three-quarter view (nearest, camera 18, is 32° away).
- Our cameras are 4–5 m away at 21–32° elevation; broadcast cameras are far away with long lenses, so the
  perspective differs. One throw, one athlete.
