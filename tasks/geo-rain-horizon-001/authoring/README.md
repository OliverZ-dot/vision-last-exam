# Where is the radar with no range labels?

D05 Civil & Earth Sciences, III. Super-Decoding. The second observer reports a distribution for each ray, without the order of the range gates. Two views have no pixel correspondence. This differs from [#630](https://github.com/vision-last-exam/vision-last-exam/pull/630) on reassembling sectors and [#743](https://github.com/vision-last-exam/vision-last-exam/pull/743) on Doppler aliasing. The task is observer localization from a changing shared rain field.

## Independent record

The source is [NOAA NEXRAD Level II](https://registry.opendata.aws/noaa-nexrad/), lowest elevation, 20 May 2013. KTLX provides reflectivity and KFDR provides differential phase. All four pairs in sources.json are used, with start-time differences of 62, 55, 55 and 50 seconds. Both positions are read from the volume headers. Longitude and latitude differences are converted to local east and north distances at the first site's latitude. An orthonormal map rotation preserves displacement length. The relative angle and direction are from the deterministic reindexing in build.py. The real observations, geometry and transformations are distinct from the inferred solution. The reviewer can run generation without importing a solver.

The derived product is constructed. It retains real phase changes and removes range correspondence, panel times and north references. Missing unit phasors are set to zero. The Gaussian is truncated at four standard deviations, with constant zero padding and no missing-value renormalization. Both smoothed phasor magnitudes must exceed 0.6. Source reflectivity is averaged over available pairs of quarter-km gates then quantized to half dB. No synthetic storm, location or noise is inserted.

## Evidence and ambiguity

The [NWS explanation of differential phase](https://www.weather.gov/jan/dualpolupgrade-products) motivates a rain proxy. The positive tail of a radial phase-change histogram can reveal heavy rain along the ray. Reflectivity also responds to ice, and the two radars sample different heights. Convert the first station's polar image to an area-weighted proxy and integrate it along rays from each trial site, accounting for the range-dependent width of bins. Match circular angular profiles for every possible scan pair and both sweep senses. The four rotations are nuisance variables except for the first histogram's orientation. Optimize the shared location subject to a one-to-one pairing. Freeze the best separate basins on a 5 km grid and refine on a 1 km grid. No site names or external maps enter recovery.

The reference is 3.61 km from the recorded rounded site, 0.5 degrees from the row-zero orientation, with the correct handedness. The best refined correlation is 0.83068. The best other pairing scores 0.82209 and the best site over 24 km away in the refined set scores 0.81062. These are scores for a specific observation model, not likelihoods or a proof of uniqueness. The 9 km tolerance is approximately three coarse 3 km weather cells. The angular allowance of 2.5 degrees spans about 8 km at the interstation distance. Both account for beam spread, differing acquisition times and the width of the rain features. One random integer site inside the search disc has about a 0.1% chance of passing the position check alone.

In controls.py, coverage alone misses by about 90 km and reverses the sweep. Both changes in the reflectivity response and a phase cutoff of 5 degrees pass. At 8 degrees the site still passes but the first ray misses by 3 degrees. Highly selective weighting discards the weaker part of the signal. These are within-scene diagnostics. The data and labels were visible during development. All variants use the same four pairs. No station pair or timestamp was removed based on an error.

## Interleaved data check

After fixing the solver and the input transformation, we selected four other pairs by index (1, 4, 8, 12 counting from zero within each 20 UTC hourly listing, compared with 0, 6, 10, 13 for the task). No new location, ordering or angle was fitted from the task answers. The extra scans are listed in other_scans.json. They are for a transfer check only. On those scans the same code and grader give 5.10 km, 2 degrees, correct direction and reward 1. This is a correlated same-storm check with different observations, not evidence of generalization to arbitrary storms or another benchmark item. No extra images enter the model workspace.

## Reproduction

Download each URL in sources.json to its named file under one directory. The build verifies each digest. Use MetPy 1.7.1 (NEXRAD reader), Python 3.12, NumPy 2.1.3, SciPy 1.14.1 and Pillow 10.4.0 for generation. Compare decoded arrays and parsed JSON. Use the pinned Docker environment for recovery. Run the following from the task directory with a fresh output directory. Keep the raw volumes and authoring files out of the solver workspace.

```sh
python authoring/build.py /path/to/volumes /tmp/rebuild-radar/assets
sha256sum -c authoring/SHA256SUMS
python solution/recover.py environment/assets
python authoring/controls.py
python authoring/holdout.py /path/to/other_volumes
```

## Blind self-evaluation

Each trial used a fresh GPT-6 Codex conversation, no inherited messages and only the English prompt and input images in its working directory. Numerical code ran as a non-root user inside Docker with `--network none`, 3 CPUs, 6 GiB RAM, NumPy 2.2.6, SciPy 1.15.3 and Pillow 11.3.0. The client transferred scripts, inspected local plots and saved the response. The client had instruction-level restrictions on other files, external knowledge and web access (`web_search = 0`). The computing container was offline, the orchestration host was shared. Timings are not an official harness result. No Astra test was performed. GPT-6 Codex also helped design and implement the task in separate conversations.

An earlier private version kept scan order and a shared zero. It passed with a 2 km position error, a 1 degree bearing error and the correct sense. An earlier design supplied full range data at additional stations and was also solved. These development versions are excluded from the following two trials, which used the identical final public files.

- Trial 1. Position error 4.47 km, first-ray error 1 degree, correct handedness, reward 1. A ray-integral model and circular matching were followed by local range-dependent comparisons. Output SHA-256 `280f71ffb8470cd7f5542fdee9648e5ebfcddf6ca74e5d615bb3a2d797705225`.
- Trial 2. Position error 6.08 km, first-ray error 2.5 degrees, correct handedness, reward 1. Another tester used range-weighted angular projections, a capped reflectivity proxy, multiscale correlations and leave-one-out checks. The angular estimate sits exactly on the inclusive tolerance boundary. Output SHA-256 `2302362e6d18a12f56dc538633a87542213660b65d3e74d54f9f2e28ad7b84c2`.

Both final attempts passed. This is evidence of solvability and a genuine difficulty-screening risk. No claim of a model failure on this version is made.
