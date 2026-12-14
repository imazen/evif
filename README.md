# EVIF — the Evil Image Format [![CI](https://img.shields.io/github/actions/workflow/status/imazen/evif/ci.yml?branch=main&style=flat-square&label=CI)](https://github.com/imazen/evif/actions/workflows/ci.yml) [![MSRV](https://img.shields.io/badge/MSRV-1.89-blue?style=flat-square)](Cargo.toml) [![license](https://img.shields.io/badge/license-MIT%2FApache--2.0%20%C2%B7%20AGPL--3.0-blue?style=flat-square)](#license)

<p align="center"><img src="site/evif-banner.webp" width="960" alt="EVIF — the evil image format. A violet ghost-file with glowing green eyes floats over scattered pixels."></p>

An encoder can save bytes by starving color or texture and spending those bits on sharper luma edges. When automated tuning tries thousands of combinations like that and a quality metric climbs, did the picture actually get better—or did the search find a blind spot?

EVIF pushes real encoders and pixel-corruption generators off their default settings, compares several pinned quality metrics at the same bitrate, and saves the sharpest disagreements as `.evif` files. Each file freezes the exact decoded pixels that were scored alongside the encoder recipe, bitrate, and scores so people and new metrics can inspect the same image later.

## Quick start

Build with Rust 1.89+ and run a probe on any 8-bit sRGB PNG in a fresh output directory:

```sh
cargo build --release
target/release/evif list
target/release/evif probe --family zenjpeg-expert --target ssim2 \
    --samples 64 --keep 1 --out out/run1 photo.png
target/release/evif inspect out/run1/*/*.evif
target/release/evif verify  out/run1/*/*.evif
target/release/evif extract out/run1/*/*.evif out/unpacked
```

`inspect` shows the encoder settings and how each metric judged the result:

```text
  576x576 Rgb U8
  bitstream: jpeg 15096 bytes  (interior bpp: 0.3640)
  reference decode: Png 183971 bytes
  recipe: zenjpeg-expert via zenjpeg 0.9.0 (a2a128ab), target: ssim2
  zensim        65.3839  (Higher, zensim@2b840717)
  ssim2         66.8396  (Higher, fast-ssim2@54fabca9)
  butteraugli    6.8538  (Lower,  butteraugli@02b570b4)
  disagreement: 0.4356
  gain_vs_baseline: {"butteraugli":-1.172,"butteraugli/3-norm":-0.465,"ssim2":-0.176,"zensim":-0.198}
```

Before sampling random encoder knobs, EVIF sweeps the same codec's default quality settings to measure an honest rate-distortion curve for every metric. Each sample's score is read back through that curve as `log2(equivalent_bpp / actual_bpp)`: `+1.0` means a metric rates the file like a normal encode twice its byte size, `0.0` matches a normal encode of the same size, and `-1.0` matches one half its size. Equivalent size stops at the ends of the measured quality sweep rather than extrapolating, so an encode larger than the highest baseline point—or more damaged than the lowest—clamps at that endpoint.

`disagreement` is the target metric's gain minus the average gain of the others (`+0.436` above, where `ssim2` sees a minor loss and `butteraugli` sees a file worse than half its size). Disagreement is a cue to look, not ground truth: open the unpacked PNG next to `photo.png` to see which metric got fooled. Every tested sample is also logged to `out/run1/ledger.tsv` and `out/run1/summary.md`.

## What it found

In [luma-for-chroma trade experiments](docs/trade-ladders.md) across 173 reserved sources and 1.95 million scored rows, encoders slightly sharpened luma while progressively degrading chroma across JPEG (YCbCr and XYB) and SVT-AV1. On [18,267 adjacent pairs](benchmarks/trade-gauntlet-2026-10-30.md) above 64 px where independent reference metrics agreed quality got worse, two candidate perceptual models still rated the degraded image equal or better 7.6% to 9.0% of the time overall—and 15.5% to 20.0% when raw XYB chroma quantization went past normal encoder caps. Even at file sizes matched within 1%, over 1.1% of 51,361 pairs inverted.

The same multi-resolution runs caught an algorithmic cliff in `SSIMULACRA2` (confirmed against the C++ reference): on chroma-subsampled encodes, median scores drop by 15.6 to 18.5 points when the image long edge crosses from 128 px to 64 px, while `4:4:4` JPEG, `Butteraugli`, and `CVVDP` stay smooth.

In a 41,310-encode [guided chroma search](docs/adversarial-pilot.md), differential evolution found more multi-metric disagreements than equal-budget random sampling across [all six codec and target combinations](benchmarks/adversarial-pilot-2026-10-29.pointer.md). Re-running [control views](benchmarks/trade-f3-search-2026-11-01.md) reproduced all 124,593 baseline encodes and 28,800 search encodes bit-for-bit.

## Testing your own metric or encoder

You do not need Rust to test an external metric. Render a baseline quality curve to lossless PNGs and a bitrate table, or unpack an `.evif` specimen, score the PNG in Python or C++, and bind your score back to the verified pixel digests from `*.digests.json`:

```sh
target/release/evif render --family zenjpeg-expert --qualities 10,30,50,70,90 --out out/curve photo.png
target/release/evif score-import specimen.evif my-scores.json specimen-scored.evif
```

The default build includes JPEG (`zenjpeg-expert`, `zenjpeg-color`), lossy palette PNG (`zenpng-palette`), and structural pixel defects (`corruption`), judged by [pinned revisions](evif-probe/src/pins.rs) of `zensim`, `fast-ssim2`, and `butteraugli` (plus `cvvdp` under `--features trade`). You can enable [AV1, JPEG XL, JPEG AI, and Cool-chic families](docs/possession.md) with `--features possession`, or [register your own codec or metric](docs/codec-injection.md) in a few lines of Rust.

## Inside the file

Different decoders can vary slightly in IDCT rounding or chroma upsampling, so `.evif` stores a lossless PNG (or IMIJ) rendition of the already-distorted pixels that were scored. Bitrate always counts the real codec stream; `--omit-bits` (or `evif repack --omit-bits`) drops the raw codec bytes while keeping their recorded size and checksum.

The [wire format specification](SPEC.md) (major 1, implemented in `evif::wire` and the [`evif wire` commands](docs/wire-tools.md)) packages reference and candidate symmetrically for SDR or HDR stills and frame sequences, with append-only evaluations, [shared reference-predicted bundles](docs/imij-bundles.md), and [portable XXH3-128 sample digests](benchmarks/hash-portability-2026-10-25.md). Today's `probe` and `render` commands still emit the [major-0 still-image container](docs/legacy-wire-0.md) for 8-bit sRGB images; see the [HDR and video evaluation notes](docs/hdr-video-evaluations.md) and [VDP input audit](docs/vdp-input-audit.md) for upcoming sequence adapters.

## License

The `evif` container library (`no_std` + `alloc`, `#![forbid(unsafe_code)]`, zero codec dependencies) is dual-licensed under [MIT](LICENSE-MIT) or [Apache-2.0](LICENSE-APACHE). The `evif-probe` search engine and CLI are available under [AGPL-3.0-only](evif-probe/LICENSE-AGPL3) or the [Imazen commercial license](evif-probe/LICENSE-COMMERCIAL) (see [pricing](https://www.imazen.io/pricing)).
