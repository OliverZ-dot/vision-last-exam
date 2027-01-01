# Can you read four times from a single photograph of a star cluster?

A telescope lost the dates of four exposures. All that remains of them is one image, their arithmetic mean. The four individual frames are **not** in the reference album. Recover the time of each exposure.

The same camera observed this crowded field earlier. Many stars here pulsate with different periods, often just part of a day. Several stars can light the same detector pixel. The camera pointing, stray light and the shapes of stellar images can vary. These are real measurements.

Use integer time slots, nominally 30 minutes apart. The actual observation times depart from this grid by less than 0.02 slot relative to slot 0. Files /workspace/log00.png through log01.png each contain 64 frames in an 8 by 8 contact sheet, in reading order from top left. The early survey simulates long exposures by combining actual consecutive frames. Panel j (zero-based) on sheet i averages SEVEN consecutive half-hour frames starting at slot 7*(64*i+j). Each frame is 56 by 56 pixels. An all-zero panel means at least one frame in the block was unavailable, or it lies beyond the reference run. The reference run ends at slot 619.

In /workspace/stack.png, each pixel is the equal-weight average of the corresponding detector pixel in the four lost frames, each lasting only ONE half-hour slot. All four slots lie between 673 and 1300 inclusive, with every pair separated by at least 48 slots. No artificial motion or noise was added. All PNGs are single-channel 16-bit images on the same linear brightness scale. The references and the mean are rounded to the nearest integer after averaging. No external catalog or sky coordinates are needed.

Write only {"slots":[<earliest>,<second>,<third>,<latest>]} to /workspace/answer.json as a regular UTF-8 JSON file of at most 65,536 bytes, using four integer literals in strictly increasing order, within the stated range and satisfying the minimum separation. No duplicate keys, extra fields or extra entries. Score 1 if all four estimates are within one slot (inclusive) of their corresponding true slots, otherwise 0.
