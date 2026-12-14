# EVIF — the Evil Image Format [![CI](https://img.shields.io/github/actions/workflow/status/imazen/evif/ci.yml?branch=main&style=flat-square&label=CI)](https://github.com/imazen/evif/actions/workflows/ci.yml)

An encoder can spend fewer bytes on color and more on sharp edges. After trying thousands of settings, it finds one that raises the quality score. **Did the picture get better, or did the search find a blind spot?**

EVIF searches for encoder settings that make image quality metrics disagree. It saves the strongest disagreements as `.evif` files. Each file keeps the exact pixels the metrics saw, the encoder settings and the scores. You can inspect the image, share it or test a new metric on the same pixels.

[Try it](#quick-start) · [Results](#what-it-found) · [Test your metric](#testing-your-own-metric-or-encoder) · [File format](#inside-the-file)

<p align="center"><img src="site/evif-banner.webp" width="640" alt="A violet ghost-file with glowing green eyes floats over scattered pixels."></p>

## Quick start

From the repository root, use Rust 1.93 or newer and a fresh `out/` directory. Save [this sample](https://raw.githubusercontent.com/imazen/codec-corpus/f01dbfa2207670474b903708b991f43cf1e53829/gb82/baby-lossless.png) or your own 8-bit sRGB PNG as `photo.png`.

This tries 64 JPEG settings and keeps the one that SSIMULACRA2 (`ssim2`) rates most favorably relative to the other scores.

```sh
cargo build --release --locked -p evif-probe
target/release/evif list
target/release/evif probe --family zenjpeg-expert --target ssim2 \
    --samples 64 --keep 1 --out out/run1 photo.png
target/release/evif inspect out/run1/*/*.evif
target/release/evif verify  out/run1/*/*.evif
target/release/evif extract out/run1/*/*.evif out/unpacked
```

**Open the PNG in `out/unpacked/` next to `photo.png`.** Look at the edges and the color around them. Would you make the same trade? Keep `photo.png` for future comparisons. The probe saves only a fingerprint of the original.

### Reading a result

On the sample above, the probe kept a **15,721-byte JPEG**. According to SSIMULACRA2, a default JPEG of about **10,564 bytes** would score just as well. Butteraugli rated the result worse than even the smallest default JPEG tested, **6,508 bytes**. Both saw a loss. They disagreed about how much.

EVIF first encodes the same photo at a range of default quality settings. For each metric it asks how many bytes a default encode would need to match the candidate's score. It estimates between measured points and stops at the ends of the range.

`gain` is `log2(equivalent bytes / actual bytes)`. A gain of +1 means the candidate scored like a default file twice its size. A gain of −1 means half its size.

`disagreement` subtracts the mean of the other gains from the target's gain. Here it was **+0.423**. The default comparison counts Zensim and both Butteraugli scores separately. A positive result tells you where to look. It cannot tell you which image people prefer.

`out/run1/summary.md` shows the retained results. `out/run1/ledger.tsv` lists the full baseline and every scored sample.

## What it found

In a [test across 173 source images](docs/trade-ladders.md), we asked encoders to preserve more brightness detail while progressively discarding color detail. We compared each step with the one before it. Among images with a long edge above 64 pixels, we found 18,267 pairs where at least two of SSIMULACRA2, Butteraugli and ColorVideoVDP rated the next step worse.

Zensim E rated that step equal or better in **7.61%** of those pairs. Zensim ECodec did so in **9.02%**. In a separate test of 51,361 pairs where each file came within 1% of the same byte budget, the figures were **1.19% and 1.38%**. The [full results](benchmarks/trade-gauntlet-2026-10-30.md) include uncertainty intervals. No human ratings went into those counts.

[Guided search](docs/adversarial-pilot.md) found more disagreements than random sampling at the same encoding budget in [all six combinations tested](benchmarks/adversarial-pilot-2026-10-29.tsv). See also the [repeatability checks](benchmarks/trade-f3-search-2026-11-01.md).

## Testing your own metric or encoder

Run your scorer on `photo.png` and the extracted PNG. To get a comparison curve for your metric, render five default JPEGs as lossless PNGs with their encoded sizes in `out/curve/render.tsv`.

```sh
target/release/evif render --family zenjpeg-expert \
    --qualities 10,30,50,70,90 --format png --out out/curve photo.png
```

To add your score to a copy of the file, use `evif score-import` with the two fingerprints from the extracted `*.digests.json`. The [import example](evif-probe/tests/storage.rs) shows the JSON fields and how the tool rejects mismatched images.

The default build includes JPEG, palette PNG and simulated image corruption. Run `evif list` to see the available metrics and encoders. You can enable [AV1, JPEG XL, JPEG AI and Cool-chic](docs/possession.md) or [register your own codec or metric](docs/codec-injection.md).

## Inside the file

Different JPEG decoders can round pixel values differently. The [still-image format used by the probe](docs/legacy-wire-0.md) stores a lossless copy of the decoded image, compression artifacts included. The JPEG's byte count determines its bitrate. The size of the PNG and the container overhead never enter the calculation. `--omit-bits` drops the original JPEG bytes while keeping their size and checksum.

The [version 1 specification](SPEC.md) and [`evif wire` commands](docs/wire-tools.md) support storing the original and candidate together, including [HDR images and video](docs/hdr-video-evaluations.md). You can append new evaluations without rewriting the media. The quick start uses the version 0 still-image format.

## License

The `evif` container library supports Rust 1.89 and `no_std` with `alloc`. It is available under [MIT](LICENSE-MIT) or [Apache-2.0](LICENSE-APACHE). The `evif-probe` search engine and CLI are available under [AGPL-3.0-only](evif-probe/LICENSE-AGPL3) or the [Imazen commercial license](evif-probe/LICENSE-COMMERCIAL).
