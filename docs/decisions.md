# Decisions log

## 001 — Creating Separate Dev and Runtime Requirements
**Date:**       2026-09-28
**Status:**     Accepted

**Context:**    Deciding which requirement should be pinned from pip freeze output

**Decision:**   To provide separate dev and runtime requirements using only direct dependencies

**Alternatives considered:**   
* **Option 1: Unified requirements.txt**
    * Simpler, but would force users to needlessly install pytest

* **Option 2: Pin full freeze output**
    * More precise but less portable as it includes OS specific dependencies - eg. colorama

**Consequences:** 
* Since pytest is only required for dev and not for runtime it can be omitted from runtime requirements.txt. 
* By including the entire runtime requirements in the dev requirements, each dependency name and version number is only listed once and can be more easily updated if necessary. 
* Versions may drift over time. If things start to break we could revisit requirements with pip-tools to provide full and direct requirements lists.


## 002 — Forward Matching Algorithm Design
**Date:**       2026-09-28
**Status:**     Accepted

**Context:**    Constrained by the fact we're only observing square occupancy rather than specific piece type.

**Decision:**   To calculate potential board occupancy after each legal move and compare against observed position.

**Alternatives considered:**   
* **Option 1: Identify what squares changed and look backwards at what move could have caused it**
    * Effectively reinventing the wheel when python-chess can already understand the rules of chess and list all legal moves.

**Consequences:** 
* By better utilising python-chess' built-in features we don't have to write special logic for edge-cases, eg, castling, en-passant etc.
* Exhaustively searching all legal moves sounds potentially wasteful but most positions are limited to a few dozen moves so the cost is negligible.
* All legal moves must be explored, not stopping at first match.
* Promotion moves will have to be flattened to assume queen promotion, and flagged as needing human review.
* With perfect data, promotion is the only move with ambiguity. With noisy data this will change and each move will have a confidence score.


## 003 — Custom dataclass for recording square occupancy
**Date:**       2026-09-28
**Status:**     Superseded by 005

**Context:**    Trying to choose a data type that can effectively reflect what the camera observes and be compared against a predicted board

**Decision:**   Create a custom dataclass that holds one SquareSet of squares occupied by white pieces, and another SquareSet of squares occupied by black pieces. It will follow python-chess numbering (a1=0). Confidence levels will be held separately.

**Alternatives considered:**   
* **Option 1: 64 char string representing black pieces (B) / white pieces (W) / empty squares (.)**
    * + More human-readable in testing
    * + Cannot have an overlap, ie, one square occupied by both colours
    * - Ambiguous square order- does it start at a1, or a8 like in FEN?
    * - Has no protection against invalid values (anything that isn't B/W/.) or wrong length (anything that isn't exactly 64 chars) unlike SquareSet
    * - More work involved in converting an occupied board into this format

**Consequences:** 
* Custom dataclass of SquareSets is much easier to convert a board into, and for finding changed squares. We are at risk of white/black overlap but this can be validated in `__post_init__` before building a board.
* Postponed: aligning confidence with occupancy


## 004 — Expanded AI usage to reflect real-world development environments
**Date:**       2026-10-16
**Status:**     Accepted

**Context:**    AI coding tools are being rolled out to staff at my workplace; weighing the value of proving I can hand-write every line against shipping a working, well-understood product sooner.

**Decision:**   Expand AI usage to generating code adhering strictly to my specification. I retain all design decisions; implementation is delegated to AI. I write all of the tests myself to make sure any AI-generated code remains well understood and fit for purpose.

**Alternatives considered:**   
* **Option 1:** Continue writing code myself with the AI as a tutor.
    * + More impressive as a software developer
    * - Much slower development pace.
    * - Willfully ignoring a powerful tool that is widely available in real-world environments.

* **Option 2:** Allowing AI to generate all implementation and testing
    * + Much, much faster development
    * - Same source writing tests and code could fail to uncover misunderstandings
    * - Python fluency undeveloped
    * - Much less likely to understand the end result on a meaningful level

**Consequences:** 
* Coding/implementation is drastically accelerated as I will only be writing pseudocode and making decisions.
* Generated code will be reviewed line by line, and results will be predicted before running code.
* Increased risk of subtle bugs/edge cases causing problems so comprehensive code review will be required.
* Only code that is understood will be committed.
* Tests will still be written by me.
* Limited room for improving Python fluency.


## 005 — Occupancy uses plain square names
**Date:**       2026-10-30
**Status:**     Accepted (supersedes the earlier plan to use `chess.SquareSet`)

**Context:**    `Occupancy` is the hand-off between Phase 3 (vision) and Phase 1 (matching). It needs to say which squares hold a white piece and which hold a black piece.

**Decision:**   `Occupancy` holds two frozensets of square names such as `'e4'`. `__post_init__` converts any collection of names into frozensets, then raises `ValueError` for an invalid square name or a square listed in both colours. Plausibility checks (more than 16 pieces, a captured piece reappearing) are deliberately not made here.

**Alternatives considered:**
* **Option 1:** `chess.SquareSet`
    * + Compares directly with python-chess boards
    * - Phase 3's vision code would depend on a chess library just to report colours
    * - Harder to read in tests and debug output
* **Option 2:** Validate plausibility (at most 16 pieces per colour) in `__post_init__`
    * + Catches impossible boards early
    * - A camera misread would crash the pipeline instead of producing a flagged move
    * - Unnecessary: no legal move explains an impossible board, so the matcher already returns NO_MATCH

**Consequences:**
* Conversion between square names and python-chess squares happens in one place, inside the matcher.
* Errors that can only come from bugs raise immediately; errors that can come from the camera flow through to a flagged move for a human.
* `models.py` still imports python-chess, because `Result` holds `chess.Move`. The separation is in what the vision code has to reason about, not in the imports.


## 006 — Matcher interface: Board in, Result out
**Date:**       2026-10-30
**Status:**     Accepted

**Context:**    Every test uses the matcher's inputs and outputs now, and Phases 4 and 5 will build on them later.

**Decision:**   `move_finder(board: chess.Board, occupancy: Occupancy) -> Result`. `Result` is a frozen dataclass with `outcome` (an `Outcome` enum), `moves` (always a tuple of `chess.Move`: empty, one, or several), `reason` (a `Reason` enum code, `NONE` when there is nothing to explain) and `confidence` (a float from 0.0 to 1.0). `__post_init__` enforces that the number of moves matches the outcome. Tests describe positions as FENs and build the `Board` themselves.

**Alternatives considered:**
* **Option 1:** Take a FEN string instead of a `Board`
    * + Tests slightly shorter
    * - Phase 4's game loop already holds a `Board`, forcing a Board → FEN → Board round trip on every move
* **Option 2:** Return moves as SAN or UCI strings
    * - SAN depends on the position (check marks, disambiguation), so comparisons are fragile
    * - Strings can't be pushed straight onto a board
* **Option 3:** Free-text reasons
    * + Quick to write
    * - Wording drifts, typos go unnoticed, and Phase 5 can't act on them reliably

**Consequences:**
* Phase 4 can push the returned move straight onto its board.
* Phase 5 turns reason codes into human-readable report lines, adding context the matcher doesn't have (move number, timestamp).
* Every field has one type whatever the outcome, so code reading a `Result` never has to check which form it got.


## 007 — The matcher is stateless; WAIT versus NO_MATCH
**Date:**       2026-10-30
**Status:**     Accepted

**Context:**    In real games, a settled frame can show an unchanged board, a capture in progress, a knocked-over piece or a misread square.

**Decision:**   The matcher only ever compares two settled states and knows nothing about time or motion. An unchanged board returns WAIT (`NO_CHANGE`). Anything not explained by exactly one legal move, including missing pieces, returns NO_MATCH (`NO_LEGAL_MATCH`). Motion detection, deciding when a board has settled, and timeouts all belong to Phase 4.

**Alternatives considered:**
* **Option 1:** Treat missing pieces as WAIT, since a capture may be in progress
    * + Fewer flagged moves in normal play
    * - The matcher can't tell a capture in progress from a knocked piece or a missed detection
    * - A persistent misread would stall the game silently, breaking the "no silent failures" criterion

**Consequences:**
* Failures are loud: a mid-capture frame becomes a flagged move for a human, never a silent stall or a wrong move.
* Phase 4 can later reduce these flags (for example, by waiting longer) without the matcher changing.


## 008 — Promotions are assumed to be queens
**Date:**       2026-10-30
**Status:**     Accepted

**Context:**    Occupancy can't distinguish piece types, so all four promotions produce identical occupancy. With perfect readings, this is the only way two legal moves can produce the same after-state.

**Decision:**   The matcher only considers queen promotions. A matched promotion returns reason `PROMOTION_ASSUMED_QUEEN`. Confidence is not reduced.

**Alternatives considered:**
* **Option 1:** Return AMBIGUOUS for every promotion
    * - Flags every promotion, even though queen promotions are the overwhelming majority
* **Option 2:** Lower the confidence (for example, to 25%)
    * - Mixes up two different things: uncertainty about the evidence, and information the sensor can never see
    * - A cleanly observed promotion would look less trustworthy than a shaky occupancy reading
* **Option 3:** Work out the promoted piece later from how it moves
    * Parked as future work. Often impossible: a queen moving along a file looks exactly like a rook.

**Consequences:**
* An under-promotion is recorded wrongly, but always visibly marked for human review.
* AMBIGUOUS can't occur in Phase 1. It is kept for Phase 3, when uncertain readings may fit several moves.


## 009 — Phase 1 implementation choices
**Date:**       2026-10-30
**Status:**     Accepted

**Decisions:**
* **Each candidate move is tried on a fresh `board.copy()`**, so the caller's board is never modified. Push/pop on the caller's board was rejected: anything exiting between a push and its pop would leave a phantom move behind. The cost of copying is negligible, because the matcher runs once per settled position, not once per frame.
* **Confidence is always 1.0 and isn't asserted in tests.** With perfect inputs it carries no information. Its meaning will be defined once Phase 3 produces real readings.
* **Tests assert individual `Result` fields** rather than comparing whole objects, so giving confidence a real value in Phase 3 won't break every test.
* **Tests write every after-occupancy by hand**, rather than generating it by pushing moves with python-chess, so the expected results don't come from the same library the matcher uses.


## 010 — Overhead room lighting for baseline recordings
**Date:**       2026-11-13
**Status:**     Accepted

**Context:**    The first setup used a warm desk lamp, with dim daylight through thin curtains. The lamp lit the board unevenly and cast long piece shadows across neighbouring squares. Daylight drifts over a 1–2 hour game, which locked exposure would record as brightness change. The two sources also mixed warm and cool colour temperatures, so no single white balance suited the whole board.

**Decision:**   Use the overhead ceiling light only, with the lamp off and curtains drawn. Record in the evening where possible, to minimise daylight leaking through the thin curtains.

**Alternatives considered:**
* **Option 1: Desk lamp**
    * + Bright, easy to position
    * - Single close source, producing long directional shadows over neighbouring squares
    * - Warm colour temperature clashing with daylight
* **Option 2: Add a fill light**
    * + More light, allowing lower noise and fewer shadows
    * - Moves away from "ordinary room lighting", which the success criteria target
    * - Kept in reserve if Phase 3 shows that noise matters

**Consequences:**
* Piece shadows were negligible under the overhead light, compared with pronounced shadows under the lamp.
* This defines the "normal indoor lighting" baseline; Phase 6 varies lighting deliberately.
* An overhead source near the camera axis can cause glare, and the phone and arm can shadow the board. Check the preview before each recording.
* Daylight leakage isn't fully controlled; record the time of day in the manifest.


## 011 — Locked Pro Video camera configuration
**Date:**       2026-11-13
**Status:**     Accepted (orientation consequences superseded by 013)

**Context:**    Automatic exposure, focus and white balance re-adjust whenever the scene changes, for example a hand entering the frame. To the occupancy stage, any such adjustment looks like a change on the board. Calibration is also only valid for one fixed lens state.

**Decision:**   Galaxy S25 at ~75 cm in Pro video mode, with every automatic setting locked:
* 1× main lens, 1080p, 16:9, 30 fps, portrait orientation (aligns the long side of the frame with the desk edge; a constraint of the current space)
* Stabilisation off
* Manual focus 0.69; focus peaking showed both the board surface and the top of a bishop in focus
* Shutter 1/50 s: a whole number of 100 Hz flicker cycles from UK mains lighting
* ISO 800: the brightest setting that left comfortable headroom on the histogram
* White balance 2900 K, set against white paper

Settings were confirmed to persist after closing and reopening the camera app. Focus is never changed: intrinsics depend on the lens state (zoom and focus), not on mount position, so moving the stand only changes extrinsics, which the homography recomputes.

**Alternatives considered:**
* **Option 1: Automatic camera mode**
    * + No set-up
    * - Exposure, focus and colour shifts appear as false board changes
* **Option 2: Shutter 1/100 s**
    * + Less motion blur
    * - Half the light; motion blur barely matters, since only settled frames are analysed
* **Option 3: ISO 1600**
    * + Brighter image
    * - White pieces close to clipping; ISO is gain applied after capture, so it doesn't collect more photons
* **Option 4: Stabilisation on**
    * - Electronic stabilisation crops and shifts frames, changing the geometry from frame to frame and breaking calibration

**Consequences:**
* Calibration is valid only at focus 0.69 on the 1× lens. If the focus slider is knocked, it must be reset and checked before recording.
* ~~Calibration was done on portrait frames. Recordings must also be portrait, or the intrinsics must be rotated to match.~~ Superseded by 013: the pipeline reads raw sensor frames, so calibration no longer depends on how the phone tags orientation.
* Every recording's settings are recorded in `data/manifest.md`. Media stays out of git, so the manifest is the committed record of what each file is and how it was captured.
* ~~OpenCV 5.0.0 reads both clips as 1920×1080 portrait, matching the phone; whether to check frame shape in code is still open.~~ Superseded by 013: frames are read raw (1080×1920 landscape) and their shape is checked when each clip is opened.
* Sensor noise at this light level may affect variance-based occupancy detection. Revisit in Phase 3, either by averaging settled frames or by adding light.


## 012 — Calibration target: 25 mm chessboard, propped flat
**Date:**       2026-11-13
**Status:**     Accepted

**Context:**    Camera calibration needs a target with exactly known geometry that stays perfectly flat, viewed at many positions and tilts across the frame.

**Decision:**   An OpenCV chessboard of 10×7 squares (9×6 inner corners), with 25.0 mm squares and an overall size of 250 × 175 mm. It is taped by all edges to the closed folding chess board, so the pattern doesn't span the hinge, and **propped with its whole back supported, never hand-held**.

Square size was measured with a tape over the 200 mm span between the first and last inner corners, and cross-checked against the overall dimensions (249.5 × 175 mm). A first reading of 195 mm disagreed with the overall size by far more than tape error; the cross-check caught it, and re-measurement gave 200 mm.

Captured in two clips with identical settings: 16 poses, then 6 more to fill gaps at the top-right corner and the side edges. Each pose was held still for about 3 s. Together they cover the centre, all four corners, all four edges, two heights, and tilts about both axes.

**Alternatives considered:**
* **Option 1: Measure the square size with calipers**
    * + Higher precision
    * - Unnecessary: square size sets only the metric scale, not focal length, optical centre or distortion. ±0.5 mm over 200 mm (~0.25%) is ample
* **Option 2: Mount on thin card**
    * - Bends when picked up or tilted, silently degrading calibration
* **Option 3: Hand-hold the mounted target**
    * + Quick, and easy to reach every position
    * - A straight-edge test showed a visible bow when held by one edge at 30–45°
    * - Motion blur at 1/50 s

**Consequences:**
* Propping removes bending and motion blur, and makes each pose deliberate and repeatable.
* An odd × even corner count means the pattern can't be confused with itself rotated 180°.
* Pose lists are in `data/manifest.md`.
* Next step: extract one sharp frame per pose. Per-frame reprojection error will show weak poses, which can be dropped rather than re-recorded.


## 013 — Read raw sensor frames, ignoring the phone's rotation tag
**Date:**       2026-11-21
**Status:**     Accepted

**Context:**    The second calibration clip appeared upside down compared with the first. The phone stores landscape sensor pixels and writes a rotation tag telling players how to display them; pointing straight down, it can't tell which way is "up", so the tag differed between recordings (270° for test1, 90° for test2). OpenCV obeys the tag by default. With auto-rotation switched off, the raw frames of both clips were identical in orientation, so the flip existed only in the tag. Calibrating on a mix of rotated and unrotated frames would silently blend two inconsistent geometries, and any future recording could flip the same way.

**Decision:**   Every video is opened through one function, `open_video`, which switches OpenCV's auto-rotation off before reading anything. It then reads the first frame and raises an error unless its shape is exactly `(1080, 1920, 3)` (1080 high, 1920 wide, 3 channels). All processing happens in the sensor's own landscape orientation.

**Alternatives considered:**
* **Option 1: Keep auto-rotation and rotate test2 back by hand**
    * + Fixes today's clip
    * - A per-file patch: the next flipped recording needs another one
* **Option 2: Keep auto-rotation and normalise every clip to one chosen tag in code**
    * + Frames look the way they did on the phone
    * - Logic to undo the phone's guesswork, when the guesswork can simply be bypassed

**Consequences:**
* Intrinsics belong to the sensor, so one calibration stays valid however the phone was held or tagged. A user never has to say whether they recorded in portrait or landscape.
* Which corner is a1 is worked out later from the known starting position, not from frame orientation.
* Debug images look rotated compared with the phone's display. Pose names in the manifest describe the phone's view, not positions in the raw frame.
* The shape check catches a future OpenCV version or backend that ignores the auto-rotation setting.
* The expected shape is hard-coded to 1080p, matching the success criteria. Cameras recording at other resolutions are a known limitation.


## 014 — Calibration frame extraction from manual timestamps
**Date:**       2026-11-21
**Status:**     Accepted

**Context:**    Calibration needs one sharp, still frame per pose from the two clips. Calibration is part of the product, not a one-off chore: anyone using a different camera has to calibrate their own.

**Decision:**   `frame_extractor` (in `chess_vision/frames.py`) reads `data/timestamps.csv`, with columns `clip`, `time_s` (seconds, decimals allowed) and `pose`. For each clip named in the CSV it opens the clip once, clears that clip's old PNGs (only after it opens successfully), then saves one frame per pose as `data/frames/<clip>/<clip>-<time_s>-<pose>.png`, with spaces in pose names replaced by underscores. Problems with a clip or a pose are recorded with a reason and the run carries on; the function returns a report of saved paths and failures rather than printing.

**Alternatives considered:**
* **Option 1: Sample frames at intervals and keep those where the pattern is detected**
    * + Automatic
    * - Near-duplicate frames per pose (longer holds count for more) and blurry transition frames needing extra filtering
* **Option 2: Automatic stillness detection**
    * - Phase 4 machinery; over-engineering for calibration
* **Option 3: Timestamps inside the markdown manifest**
    * - Code would have to parse free-form prose; one reformatted line could silently skip a pose
* **Option 4: `mmss` timestamps such as `0136`**
    * - Ambiguous (1:36 or 136 s), mangled by spreadsheets, awkward with decimals
* **Option 5: Average several frames around each timestamp**
    * + Less sensor noise
    * - Any movement in the window blurs the corners; single frames with sub-pixel detection are standard. Revisit only if per-frame errors show noise matters
* **Option 6: JPEG output**
    * - Adds compression artefacts on exactly the edges where corners are detected; PNG is lossless
* **Option 7: Keep old frames (suffixes or `.old` backups) on re-run**
    * - Duplicates would be counted twice in calibration, silently biasing it; frames are derived data that the clip and CSV can always regenerate

**Consequences:**
* The CSV is committed (a `.gitignore` exception); frames are not.
* Re-running gives the same result: a mislabelled frame from an earlier run was removed automatically when the CSV was corrected.
* Every frame is still checked by eye. One frame with a hand over the pattern was fixed by moving its timestamp 1 s.
* Clip duration comes from metadata estimates (frame count ÷ fps), so a time near the very end can pass the range check and still fail to read; that is caught and reported.
* `frames.py` was refactored into plain, commented code with two small helpers (`read_timestamps`, `clear_old_frames`), with no change in behaviour.


## 015 — Calibration pattern detection with findChessboardCornersSB
**Date:**       2026-12-11
**Status:**     Accepted

**Context:**    Calibration needs all 54 inner corners of the pattern at sub-pixel accuracy in each frame, and a way to check the detections by eye.

**Decision:**   In `chess_vision/corners.py`:
* `detect_corners(img, pattern_size)` takes one image as a NumPy array, converts it to greyscale if it has 3 dimensions, runs `findChessboardCornersSB`, and returns the corners in OpenCV's own shape `(54, 1, 2)`, or `None` if the whole pattern wasn't found.
* `draw_corners` saves an overlay for every readable frame to `data/overlays/`: `<frame>-detected.png` with the corners drawn, or `<frame>-undetected.png` unmarked.
* `detect_corners_in_folder(img_dir="data/frames", pattern_size=(9, 6), overlay_dir="data/overlays")` clears old overlays once, processes every PNG one folder down in sorted order, and returns a report of `(path, corners)` for successes and `(path, reason)` for failures.

**Alternatives considered:**
* **Option 1: `findChessboardCorners` followed by `cornerSubPix`**
    * + The classic method used in most tutorials
    * - Two steps, with more parameters to choose (search window, stopping criteria); generally less robust to blur and noise
* **Option 2: Take a file path instead of an image array**
    * - Would only work on saved files; an array also works on frames straight from video and on synthetic test images
* **Option 3: Reshape corners to `(54, 2)`**
    * + Easier to read
    * - Every downstream OpenCV function expects `(N, 1, 2)`, so it would be reshaped straight back
* **Option 4: No overlay for failed frames**
    * - Saving them unmarked puts all results side by side and makes failures easy to inspect

**Consequences:**
* 20 of 22 frames detected, each with all 54 corners. Both failures (test1-177 and test1-187) had the pattern running off the frame edge.
* The report keeps each frame's corners, so calibration can use them without detecting again.
* Overlays live outside `data/frames/`, so they can never be read as calibration frames.
* Coverage must be judged in raw frame coordinates: test1-187 ("top left corner") actually sits at the top right of the raw frame. Whether that region needs re-recording is still to be decided.