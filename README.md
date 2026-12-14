# EVIF — the Evil Image Format [![CI](https://img.shields.io/github/actions/workflow/status/imazen/evif/ci.yml?branch=main&style=flat-square&label=CI)](https://github.com/imazen/evif/actions/workflows/ci.yml) [![license](https://img.shields.io/badge/license-MIT%2FApache--2.0%20%C2%B7%20AGPL--3.0-blue?style=flat-square)](#license)

<p align="center"><img src="site/evif-banner.webp" width="960" alt="EVIF — the evil image format. A violet ghost-file with glowing green eyes floats over scattered pixels."></p>

An encoder can save bytes by starving color or texture and spending those bits on sharper luma edges. When automated tuning tries thousands of settings like that and a quality metric climbs, **did the picture get better—or did the search find a blind spot?**

EVIF pushes real encoders and pixel-corruption generators off their default settings, compares several pinned quality metrics at the same bitrate, and saves the sharpest disagreements as `.evif` files. Each file freezes the exact decoded pixels the metrics scored alongside the encoder recipe, bitrate, and scores so people and new metrics can inspect the same image later.

## Quick start

Use Rust 1.93+ and a fresh output directory. Save [this sample photograph](https://raw.githubusercontent.com/imazen/codec-corpus/f01dbfa2207670474b903708b991f43cf1e53829/gb82/baby-lossless.png) (or any 8-bit sRGB PNG) as `photo.png`:

```sh
cargo build --release --locked -p evif-probe
target/release/evif list
target/release/evif probe --family zenjpeg-expert --target ssim2     --samples 64 --keep 1 --out out/run1 photo.png
target/release/evif inspect out/run1/*/*.evif
target/release/evif verify  out/run1/*/*.evif
target/release/evif extract out/run1/*/*.evif out/unpacked
```

`inspect` prints the kept JPEG's recipe and how each metric judged the decoded pixels:

```text
  576x576 Rgb U8
  bitstream: jpeg 15721 bytes  (interior bpp: 0.3791)
  reference decode: Png 173830 bytes
  recipe: zenjpeg-expert via zenjpeg 0.9.0 (a2a128ab), target: ssim2
  zensim              59.9908  (Higher, zensim@2b840717)
  ssim2               56.4325  (Higher, fast-ssim2@54fabca9)
  butteraugli          6.9929  (Lower,  butteraugli@02b570b4)
  butteraugli/3-norm   3.1060  (Lower,  butteraugli@02b570b4)
  disagreement: 0.4225
  gain_vs_baseline: {"butteraugli":-1.272,"butteraugli/3-norm":-1.272,"ssim2":-0.574,"zensim":-0.443}
```

EVIF first sweeps the same encoder's default quality settings (`q5` to `q95`) to measure an honest rate-distortion curve for every score key, then maps each candidate's score back to the byte size a default encode would need to match it. `gain` is `log2(equivalent_bytes / actual_bytes)`: `+1.0` means a metric rates the candidate like a default file twice its size, `0.0` matches the same size, and `-1.0` matches half its size. Equivalent size stops at the ends of the measured quality sweep rather than extrapolating: on the sample above, the kept **15,721-byte JPEG** matches a **10,564-byte** default JPEG under SSIMULACRA2 (`-0.574`), while both Butteraugli norms rate it worse than even the smallest default JPEG in the sweep (**6,508 bytes**, clamping at `-1.272`).

`disagreement` (`+0.423`) is the target's gain minus the mean of the other three score keys. A positive score flags a case to inspect, not ground truth—open the extracted PNG in `out/unpacked/` next to `photo.png` (keep `photo.png`, as the probe file stores only a fingerprint of the original) and look at the edges and color around them. Full baseline and sample tables are written to `out/run1/ledger.tsv` and `out/run1/summary.md`.

## What it found

In [luma-for-chroma trade runs](docs/trade-ladders.md) across 173 reserved sources and 1.95 million scored rows, encoders slightly sharpened luma while progressively coarsening chroma across JPEG (YCbCr and XYB) and SVT-AV1. Across [18,267 adjacent pairs](benchmarks/trade-gauntlet-2026-10-30.md) above 64 px where at least two of SSIMULACRA2, Butteraugli, and ColorVideoVDP agreed quality degraded, two evaluated perceptual metric profiles still rated the degraded step equal or better **7.61% and 9.02%** of the time overall—and **15.5% to 20.0%** when raw XYB chroma quantization went past normal encoder caps. Across 51,361 pairs matched in file size within 1%, **1.19% and 1.38%** inverted.

The same multi-resolution runs exposed an algorithmic cliff in `SSIMULACRA2` (confirmed against the C++ reference): on chroma-subsampled encodes, median scores drop abruptly by **15.6 to 18.5 points** when the image long edge crosses from 128 px to 64 px, while `4:4:4` JPEG, `Butteraugli`, and `CVVDP` stay smooth.

In a 41,310-encode [guided chroma search](docs/adversarial-pilot.md), differential evolution found more multi-metric disagreements than equal-budget random sampling across [all six codec and target combinations](benchmarks/adversarial-pilot-2026-10-29.pointer.md). Re-running [control views](benchmarks/trade-f3-search-2026-11-01.md) reproduced all **124,593** baseline encodes and **28,800** search encodes bit-for-bit.

## Testing your own metric or encoder

You do not need Rust to test an external metric. Render a default quality curve as lossless PNGs with byte counts in `out/curve/render.tsv`, score `photo.png` against the extracted PNG in Python or C++, and bind your versioned score back to the two pixel fingerprints in `*.digests.json` (see the [import schema and tests](evif-probe/tests/storage.rs)):

```sh
target/release/evif render --family zenjpeg-expert --qualities 10,30,50,70,90 --format png --out out/curve photo.png
target/release/evif score-import specimen.evif my-scores.json specimen-scored.evif
```

The default build includes JPEG (`zenjpeg-expert`, `zenjpeg-color`), lossy palette PNG (`zenpng-palette`), and structural pixel defects (`corruption`), scored by [pinned revisions](evif-probe/src/pins.rs) of `zensim`, `fast-ssim2`, and `butteraugli` (plus `cvvdp` under `--features trade`). You can enable [AV1, JPEG XL, JPEG AI, and Cool-chic](docs/possession.md) with `--features possession`, or [register your own codec or metric](docs/codec-injection.md) in a few lines of Rust.

## Inside the file

Different decoders can round pixel values differently in IDCT or chroma upsampling, so `.evif` stores a lossless PNG (or IMIJ) rendition of the already-distorted pixels that were scored. Bitrate always counts the real codec stream; `--omit-bits` (or `evif repack --omit-bits`) drops the raw codec bytes while keeping their recorded size and checksum.

The [version 1 wire specification](SPEC.md) (`evif::wire` and [`evif wire` commands](docs/wire-tools.md)) packages reference and candidate symmetrically for SDR or HDR stills and frame sequences, with append-only evaluations, [shared reference-predicted bundles](docs/imij-bundles.md), and [portable XXH3-128 sample digests](benchmarks/hash-portability-2026-10-25.md). Today's `probe` and `render` commands still emit the [version 0 still-image container](docs/legacy-wire-0.md) for 8-bit sRGB images; see the [HDR and video evaluation design](docs/hdr-video-evaluations.md) and [VDP input audit](docs/vdp-input-audit.md) for sequence requirements.

## License

The `evif` container library (Rust 1.89+, `no_std` + `alloc`, `#![forbid(unsafe_code)]`, zero codec dependencies) is dual-licensed under [MIT](LICENSE-MIT) or [Apache-2.0](LICENSE-APACHE). The `evif-probe` search engine and CLI are available under [AGPL-3.0-only](evif-probe/LICENSE-AGPL3) or permissive-like commercial terms starting at $1 and scaling with organization revenue and/or employee count ([commercial license](evif-probe/LICENSE-COMMERCIAL), [pricing](https://www.imazen.io/pricing)).
