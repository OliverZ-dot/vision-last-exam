# Where did two solar eclipses cross?

An annular eclipse and a total eclipse crossed the same region months apart. All twelve satellite scans have been reduced to a single image. The place where the two central paths intersect has been erased. Locate the crossing and find the tilt of each path there.

For each event the same satellite took six blue-light scans at five-minute intervals. Each scan took a little over two minutes. The cloud cover, terrain brightness and illumination affect the measurements. There are no simulated clouds or shadows.

For a given ground cell, let A be the natural logarithm of the brightest measurement divided by the dimmest over the six annular scans. Define B the same way over the six total scans. The single 16-bit grayscale file /workspace/contrast.png stores round(32768 + 4096 |A - B|). Zero denotes unavailable cells, including a central blind square. Only the absolute difference survives. Nothing marks which eclipse produced the larger contrast at a cell. The individual extrema and their times are unavailable.

Report on the underlying 1000 by 1000 grid in the orientation of the image, with x right, y down and (0,0) at the centre of the top left grid pixel. Each stored cell (column j, row i) in the 125 by 125 PNG summarizes an 8 by 8 block centred at (8j + 3.5, 8i + 3.5). Spatial medians were taken before measuring the temporal contrasts. The fixed blind square covers grid rows and columns 333 through 666 inclusive. A block dominated by missing values or nearly black at any scan was withheld.

The targets are the intersection of the two central shadow axes on the ground, projected to the image, and their local tangent angles. Use clockwise angles from image right, modulo 180 degrees, with no distinction between opposite directions. The reference is obtained independently from astronomical path predictions.

Write only {"crossing":[x,y,annular_angle,total_angle]} to /workspace/answer.json. Use integer literals with x and y in [0,999] and angles in [0,179]. Score 1 when Euclidean error from the rounded crossing is at most 16 grid pixels (two stored cell widths) and each circular angle error modulo 180 is at most 4 degrees. Otherwise score 0. Use one regular UTF-8 JSON file at most 65536 bytes with no duplicate keys or extra fields.
