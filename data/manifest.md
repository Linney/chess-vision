Camera settings:
Mode: Pro video, 1× lens
Resolution: FHD 1080p, 16:9, 30 fps
Stabilisation: off
Focus: manual, 0.69
Shutter: 1/50 s
ISO: 800
White balance: 2900 K
Lighting: overhead light on, lamp off, curtains drawn

Pattern: 
Chessboard, 10×7 squares, 9×6 inner corners
Square size: 25.0 mm
Overall size: 250 × 175 mm
Measured by tape over a 200 mm span and cross-checked against the overall size.


test1.mp4
Created: 13/11/26
Frame count:6034
Duration: 3:21

Poses:
1. center flat
2. bottom flat
3. top flat
4. top angled-in
5. bottom right angled-in
6. bottom left angled-in
7. bottom middle angled-in
8. bottom left corner angled-in
9. top middle flat elevated
10. bottom middle flat elevated
11. top middle angled-in
12. bottom right corner angled-in
13. bottom right corner angled-in extreme
14. top middle angled-out
15. bottom right corner flat
16. top left corner angled-in

test2.mp4
Created: 13/11/26
Frame count: 1839
Duration: 1:01

Poses:
1. top right corner angled-in
2. top right corner flat
3. middle left flat
4. middle left angled-in
5. middle right angled-out
6. middle right flat

Timestamps for both test videos can be found in data/timestamps.csv

Orientation:
The phone tags test1 as rotated 270° and test2 as rotated 90°; the raw pixels are identical in orientation.
The pipeline reads raw frames with auto-rotation off (decision 013): 1080 high × 1920 wide, landscape.
Pose names describe the phone's portrait view, so positions in the raw frames are rotated from the names
(e.g. test1 pose 16 "top left corner" sits at the top right of the raw frame).

Frame extraction (decision 014):
22 frames extracted to data/frames/test1/ and data/frames/test2/ (not in git).
One test2 timestamp moved +1 s to avoid a hand over the pattern.

Corner detection (decision 015):
Pattern found in 20 of 22 frames, all with 54 corners. Overlays in data/overlays/ (not in git).
Not detected (pattern runs off the frame edge):
- test1 pose 15, bottom right corner flat (test1-177)
- test1 pose 16, top left corner angled-in (test1-187)

Backup: raw videos backed up to [location].