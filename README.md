# pitching-pose-one-camera

**How much of a pitch's mechanics can one camera measure, and from which angle?**

Status: **scored once** (2026-11-30) after every setting was frozen in commit `4407c22`
(was `38a7e73` before the 2026-12-01 history rewrite, see [`HISTORY_REWRITE.md`](HISTORY_REWRITE.md))
([`PLAN.md`](PLAN.md), "Freeze declaration"). Full tables: [`results/score/README.md`](results/score/README.md).
One throw by one athlete — a case study, not a rule for every pitcher or every camera.

![three single cameras vs Theia3D](results/score/one_camera_skeleton.gif)

*Skeleton lines only (no video image of the athlete). Green: the 2D skeleton one camera sees (red = throwing
arm); grey: Theia3D's joints projected into that camera. Numbers: knee and elbow flexion from that camera alone vs
Theia3D, video frames 840–1000 of one 62.7 mph throw (foot contact 861, release 975). Data: OpenBiomechanics /
Driveline Baseball, CC BY-NC-SA 4.0.*

## Results (RMSE over video frames 800–1099, against Theia3D)
| camera (position relative to the throw) | knee flexion 2D / 3D lift | elbow flexion 2D / 3D lift | trunk tilt 2D / 3D lift |
|---|---|---|---|
| 18 (front-right, −70°) | **4.2° / 2.6°** | 39° / 41° | 20° / 17° |
| 22 (right side, −107°) | 13.5° / 5.2° | 36° / 25° | 37° / 12° |
| 20 (behind, arm side, +133°) | 14.8° / 10.9° | 35° / 27° | 49° / 13° |
| 15 (behind-right, −146°) | 19.6° / 13.4° | 18° / 25° | 53° / 30° |
| 19 (front, arm side, +29°) | 27.5° / 11.8° | 14° / 35° | 58° / 23° |
| 16 (behind, −177°) | 27.9° / 18.9° | 31° / 32° | 60° / 29° |

- **The knee depends on the angle**: 2.6–4.2° from camera 18, 19–28° from directly behind (camera 16).
- **The elbow was not measurable from any single camera** here (14–41°), including with the 3D lift.
- The two references agree with each other: our 8-camera triangulation vs Theia3D 2.0 cm median joint distance,
  2–5° on these angles. Errors against Theia and against the other 7 cameras are almost the same, so the error is
  the single view, not the reference.
- The 3D lift (MotionBERT-Lite) failed its bone-length check on every camera (arm bone length varies by up to
  30 % over the throw, limit 10 %); its numbers are reported with that flag.
- Reading notes: the 2D trunk tilt is an unsigned image angle; the 3D lift takes image vertical as "up", like a
  single uncalibrated camera has to. Cameras 17 and 21 were used for development and are listed separately in the
  full tables.

## Related
- Tool for your own clip (pitcher or batter), built on this study: [baseball-cv `video_pose.py`](https://github.com/yasumorishima/baseball-cv#your-own-video-pitcher-or-batter)
- Real phone clips and their evaluation: [video-pose-eval](https://github.com/yasumorishima/video-pose-eval) 🔒 *(private, clips, labels and evaluation)*

## How it was done
| Step | What |
|---|---|
| Inputs | 8 synchronized videos (360 fps, 1280×720) + Theia3D C3D of one throw; sha256 checked ([`inputs/`](inputs/)) |
| 2D keypoints | rtmlib (YOLOX-m + RTMPose-m), frames 700–1199 on every camera ([`results/kp2d/`](results/kp2d/)) |
| Checks | cameras in sync within 0.7 frame; throwing arm = left (fastest wrist, all 8 cameras agree); release = frame 975, where the ball leaves the hand on video (OBP's 950 kept as a sensitivity row) |
| References | R1 = Theia3D joint centres (+Z up checked); R2₋c = RANSAC triangulation from the other 7 cameras |
| Single camera | A2D = angles in the image; A3D = MotionBERT-Lite lift of the same keypoints |
| Freeze | every number pinned in one commit before any comparison, then scored once |
| Gates | each check verified with planted defects (`tools/mutate_*.sh`) |

## Idea in one paragraph
Driveline's OpenBiomechanics Computer Vision project filmed one throw with eight synchronized 360 fps
cameras and processed it with Theia3D. OpenBiomechanics already reports the eight-camera case. This repo
asks the question a coach or a team with **one** camera has: measure stride, knee and elbow flexion,
trunk tilt, arm slot (and, with a 3D lift, hip–shoulder separation and a layback proxy) from each camera
alone, and compare with the 3D reference. Six cameras are scored; two cameras were used only for development.

## Limits (read before using any number)
- One throw (62.7 mph) by one athlete on one rig. A case study, not population estimates.
- Theia3D is markerless software, not ground truth.
- Pose-model weights are trained on research-only datasets; they are downloaded at run time and never
  committed.

## Data, licence, attribution
- Data: [The OpenBiomechanics Project](https://www.openbiomechanics.org/) by Driveline Baseball
  ([GitHub](https://github.com/drivelineresearch/openbiomechanics)), licensed
  [CC BY-NC-SA 4.0](https://creativecommons.org/licenses/by-nc-sa/4.0/) with an additional exclusion:
  **any employee or contractor of a professional sports organization or financial analysis firm may not
  use the data for any purpose.** Raw videos are not stored here; the workflow downloads them.
- Numbers and figures derived from the data in this repo: CC BY-NC-SA 4.0. Code: MIT (`LICENSE`).
