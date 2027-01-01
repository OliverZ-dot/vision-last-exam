# A crossing from an unsigned contrast image

D01 Physical Sciences, III. Super-Decoding. Unlike [#709](https://github.com/vision-last-exam/vision-last-exam/pull/709) on lunar-eclipse observer localization and [#319](https://github.com/vision-last-exam/vision-last-exam/pull/319) on cyclone synchronization, the goal here is to separate two unlabelled spatial effects and extrapolate their local tangents across missing observations. The dates and coastlines are unnecessary for recovery.

## Independent ground truth

Twelve [GOES-16 ABI](https://registry.opendata.aws/noaa-goes/) blue-light scans provide measured radiances represented as scaled reflectance. The spatial crop, rotation, central mask and unsigned contrast reduction are deliberate. Each scan is first averaged in 2 by 2 detector blocks and rounded. The 1000 by 1000 grid is masked and reduced using 8 by 8 medians. Values at or below 3 raw reflectance units in any reduced frame are withheld. The two six-frame log ranges are subtracted, with only the magnitude stored. No cloud texture or shadow is simulated.

The ground truth does not use brightness fitting. The eight central-line positions in build.py come from the [NASA annular table](https://eclipse.gsfc.nasa.gov/SEpath/SEpath2001/SE2023Oct14Apath.html) at 16:48–16:54 UT on 14 October 2023 and [NASA total table](https://eclipse.gsfc.nasa.gov/SEpath/SEpath2001/SE2024Apr08Tpath.html) at 18:30–18:36 UT on 8 April 2024. Intersect the local line segments after projecting into the fixed grid and rotate to the displayed orientation. There is one intersection. Tangents are two-minute secants through the bracketing samples. Reversing a path leaves the temporal contrast invariant, hence the explicitly unoriented 180-degree angles. A line fit to all samples and a cubic interpolant agree with the label within one underlying pixel and one degree. See crosscheck.py. Nearly black cells can reveal a partial track in the missing-data mask. Their principal angle outside the central exclusion is about 45.4 degrees. This cue does not supply the second track and misses the total tangent tolerance on its own.

## Public-input inference

A total eclipse creates a sharp central light deficit, while an annular eclipse retains a floor. Use multiple candidate pairs of axes to initialize two moving elliptical profiles. Their positions, velocities, shapes and amplitudes are free. Recreate the unsigned difference of the temporal ranges, then fit against the whole valid image with a robust loss. A perpendicular start is an initialization, never an imposed constraint. Swapping the event labels matters because the two physical core profiles differ.

The final estimate misses the rounded crossing by 11.66 underlying pixels (1.46 stored cells) and the two tangents by 2 and 1 degrees. The two-cell tolerance covers coarse sampling, moving clouds, the finite scan duration and the straight-track approximation. Four degrees corresponds to a transverse displacement of about 14 pixels over 200 pixels of path. The reference objective is 60.29 versus 74.75 for a competing swapped-axis fit. All five alternative robust-loss scales in controls.py pass. Uniformly guessing the two angles alone succeeds with probability 0.25%. Model fit and these sensitivity checks provide empirical evidence on this event pair. They cannot prove uniqueness for arbitrary cloud fields. The designer knew the labels, and changed the representation while retaining the input scans and physical targets.

## Independent check against the omitted signs

The solver fits the unsigned PNG first. The authoring-only script sign_check.py then opens the original scans. On the 13,648 valid cells with unequal physical log ranges, the fitted sign of the annular-minus-total difference agrees with the omitted sign on 94.58% (majority class 53.59%). That rises to 98.81% of 11,438 cells at absolute contrast above 0.25. The respective correlations of fitted and original event-specific ranges are 0.946 and 0.978. These are dependent spatial samples from the same observations, a diagnostic of physical separation. They do not define the score or replace the independent ephemeris.

## Reproduction

Use the URLs in sources.json and save each response under its specified name. Check SHA-256 digests before use. Run build.py in a fresh directory with Python 3.12, h5py 3.13.0, NumPy 2.1.3 and Pillow 10.4.0. Compare decoded arrays and parsed JSON. Use the Dockerfile versions for recovery. Keep the dates, projection, original images and labels outside the model environment.

```sh
task="$PWD"
mkdir /tmp/rebuild-shadow
(cd /tmp/rebuild-shadow && python "$task/authoring/build.py" /path/to/netcdf)
sha256sum -c authoring/SHA256SUMS
python authoring/crosscheck.py
python solution/recover.py environment/assets
python authoring/controls.py
python authoring/sign_check.py /path/to/netcdf
```

## Blind self-evaluation

Each trial used a fresh GPT-6 Codex conversation, no inherited messages and only the English prompt and input images in its working directory. Numerical code ran as a non-root user inside Docker with `--network none`, 3 CPUs, 6 GiB RAM, NumPy 2.2.6, SciPy 1.15.3 and Pillow 11.3.0. The client transferred scripts, inspected local plots and saved the response. The client had instruction-level restrictions on other files, external knowledge and web access (`web_search = 0`). The computing container was offline, the orchestration host was shared. Timings are not an official harness result. No Astra test was performed. GPT-6 Codex also helped design and implement the task in separate conversations.

A private version retained the sign of the difference. The tester passed with a 1 pixel error and two 1 degree errors. Earlier tests with separate time-resolved log changes were also solved. These development versions are excluded from the following two trials, which used the identical final public files.

- Trial 1. Position error 1.00 underlying pixel, annular and total tangent errors 0° and 1°, reward 1. A disk overlap model with limb darkening and an estimate from the missing-data region were combined. Output SHA-256 `15b10fb3a9afaf64d5b36785c2dd720e2aca8c3b1b173b8e34f24ae5d8bd0445`.
- Trial 2. Position error 2.00 underlying pixels, annular and total tangent errors 1° and 1°, reward 1. A second tester independently fit curved paths, eclipse light profiles and the missing-data contour. The result remained stable under spatial reweighting. Output SHA-256 `e1550e3ed63239306dd7dfca010deadc464a7d2859846cb8c7d89230d77c6c91`.

Both final attempts passed. This is evidence of solvability and a genuine difficulty-screening risk. No claim of a model failure on this version is made.
