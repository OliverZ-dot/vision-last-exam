# Can one image carry four dates?

D01 Physical Sciences / III. Super-Decoding. PR #208 uses a transit and a plate catalogue. PR #186 measures proper motion. Here an unresolved field serves as a clock. The exposures cannot be matched against retained frames, and the two integration lengths transfer different amounts of harmonic power.

## Measurement and data split

NASA TESS Sector 11, camera 2, CCD 4 via MAST TESScut. The truth comes from the FITS TIME column of the four short frames selected before fitting. Real FLUX measurements are combined into longer reference integrations and a single average. The lost labels are a constructed task. Quality flags, clock times and finite coverage determine eligibility. No solver result enters the sampling rule.

This is one proposed submission. Earlier private variants are not separate contributions. The initial four half-hour FLUX frames were fixed before testing inversions. The mission timestamp column supplies the target via the row indices in time_record.json. The early data use blocks of seven half-hour measurements in chronological order, each rounded once to an unsigned 16-bit image after averaging. This simulates integration while retaining actual measured noise. Incomplete blocks, blocks failing mission quality checks and padded panels are black. There are 69 usable panels. Selection accounts for the detector flags and finite pixel coverage only. Different reference exposure durations were tried on the same four target frames during design. The designer knew the timestamps. The blind testers did not receive them.

## Inference and its limits

Each long integration retains relative phases from several local pulsators, even when several illuminate a common pixel. Estimate their profiles and light curves with the seven-sample exposure response, then predict the single-sample sky under candidate times. Two exhaustive quadratic searches nominate candidates, then four robust pixel fits rescore their union after modeling pointing and stray light. The winning estimate recovers all four recorded slots and the shortlist perturbation checks agree within the one-slot tolerance.

For a sinusoid at g cycles per slot, a centred average of seven successive samples carries the factor sinc(7g)/sinc(g), where sinc(x) is sin(πx)/(πx). Recovering harmonics by fitting that response avoids dividing measured noise by a near-zero transfer coefficient. Background and pointing fluctuations affect many pixels at once. The first search estimates source fluxes and the second uses observed pixels. Both evaluate all 2,314,947,195 legal tuples under preliminary objectives. They retain candidate subsets. The costlier robust loss is evaluated only on the shortlist and a local integer neighbourhood.

For the submitted data, the robust fit selects the recorded four times. The next separated region is only about 1.86 loss units worse. These losses are not likelihood ratios. Another independently derived harmonic implementation picked an incorrect alias and ranked the true solution second. This is a real source of uncertainty. In a local sensitivity check on the fixed 846-tuple shortlist, all 16 choices of camera shift scale and residual basis give answers within one slot. This checks the last stage only. It does not establish absolute uniqueness over all models. The small shift in the reference implementation is an approximate nuisance estimate inherited from a prior pilot. A zero-shift control is included.

The absolute grid discrepancy in the archive is under 22 seconds. One nominal exposure lasts 30 minutes. A one-slot inclusive tolerance, unchanged since the first design, covers the integration width and observed local ambiguities. A uniform separated guess has success probability at most 81/2,314,947,195.

## Blind evaluations

Two fresh GPT-6 Codex sessions, separate working directories and conversations, local programming allowed. Web, source and other answer access prohibited by instruction. Shared host, no enforced air gap. J7 got 4/4 within tolerance, absolute errors [0, 0, 0, 0] slots and reward 1. K7 got 1/4 within tolerance, absolute errors [57, 76, 164, 0] slots and reward 0. No Astra evaluation. Both tests used the identical proposed prompt and three images. J7 recovered the correct quartet after reducing the weight of unstable pixels. K7 considered it among the leading alternatives but selected another quartet. Chronological scoring penalizes a missed early time even if the remaining three times are close to real exposures.

- J7 JSON SHA-256 `8ff1f2ae1ab7d6c2a9c8785bbe433c1fd9e792fbc6bbb804fb337d73c966f390`
- K7 JSON SHA-256 `38c44f8e72a7b1d14c25ef9238350ea304abe1801622fe00b0991c979bfa8ade`

### Separate offline code trial

A fresh GPT-6 Codex conversation received only the same instruction and three images. It ran Python in a non-root Docker container with `--network none`, 4 CPUs, 8 GiB RAM and the pinned task libraries. The host client provided the prompt, viewed the agent's plots and transferred scripts and the final JSON. The compute container had no network. Isolation of the client from external sources and other host files was by instruction (`web_search = 0`). The agent had no access to the archive or answers in its workspace.

It used differential photometry, harmonic fits and a search over separated quartets. Two competing estimates for the last exposure were 30 slots apart. A local background fit and comparison across weighting schemes resolved the ambiguity. A WSL error occurred when saving the already selected result, so the agent wrote the JSON directly via the host. The unchanged verifier gave 4/4, absolute errors [0, 0, 0, 0] slots, reward 1. Output SHA-256 `ffffef8ffd843d7b456159627b7465f0247792b81bedb7ecefeb877a9b8823b5`. These are three individual attempts in total, not an estimate of a model-wide pass rate.

## Reproduction

Get the [MAST cutout](https://mast.stsci.edu/tesscut/api/v0.1/astrocut?ra=201.697&dec=-47.48&y=56&x=56&units=px&sector=11). Use either the ZIP or its FITS file. Source pixels, the timings and original flags come from NASA TESS Sector 11 camera 2 CCD 4. See NOTICE and the [MAST data policy](https://archive.stsci.edu/publishing/data-use). The clock, quality and campaign ID must stay outside the evaluated environment. The public inputs have no timestamps or star labels attached to the individual pixels.

Tested with Python 3.12 and the versions pinned in the Dockerfile for recovery. For generation use Astropy 7.1.0 with NumPy 2.1.3 and Pillow 10.4.0. ZIP headers can change. Compare the numeric digests in time_record.json and decoded PNG values. Run from the task directory with a separate empty output directory.

```sh
python authoring/build.py /path/to/cutout.zip /tmp/cluster-replica
python authoring/archive_check.py /path/to/cutout.zip
sha256sum -c authoring/SHA256SUMS
python solution/recover.py environment/assets
python authoring/sensitivity.py
python authoring/tiles.py
```

## Independent archive check

The separate archive_check.py reads only the original FITS fluxes and times and the target PNG. It does not import the selector, truth or solver. Include all 628 later frames, even those with nonzero quality flags. Form 168,490 pairs with the required spacing. For any exact match to a rounded pixel value y, the sum of four raw intensities must fall within 2 of 4y. For every first pair, query a range tree for compatible second pairs on 12 varying pixels using this necessary condition. The implementation widens the bound by 0.0001 for floating point roundoff, then enforces the middle gap. This covers all 2,314,947,195 legal quartets. Just one survived and reproduced all 3,136 rounded pixels exactly. This establishes uniqueness within the withheld archive. An agent has no access to that archive, so recovery from the provided observations is evaluated separately.

## Spatial dependence of the public-data decision

Keeping the 846 shortlisted hypotheses and full-data fits fixed, omit one non-overlapping square at a time from the final pixel cost sum. Winners stay within one slot of the full-data winner in 14/16 deletions at side length 14, 46/49 at side 8, 61/64 at side 7 and 193/196 at side 4. Certain local observations do reverse the decision. These are correlated diagnostics on a fixed model, with no refit and no new blind trials.
