> **v0.8.1 update:** See RELEASE-0.8.1.txt for current UI. The descriptions of separate buttons and fourth creation mode below are historical.

# JXL Novorius Rebound v0.7.3

**Source patch based on JXL Novorius v0.6.1-buildfix**. This is **not** a prebuilt Windows binary and has **not** been tested in CorelDRAW. The existing host startup, panel diagnostics, PowerShell build/deployment, and decoder architecture are preserved.

## What is new?

| Workflow | What it does | Dependencies / notes |
|---|---|---|
| **Import JPEG XL** | Imports still `.jxl` as PNG bitmap into the active CorelDRAW layer | Existing behavior preserved. Does not restore native editable layers or animation. |
| **Convert JPEG XL** | Exports imported `.jxl` files to PNG, GIF, JPG, WebP, TIFF, BMP; **JXL** added as output type | Previous conversion preserved. JXL → JXL means re-encode, not copy. |
| **Create JPEG XL → Single** | Each PNG, JPG, GIF, WebP, TIFF, BMP or JXL input is saved as an individual `.jxl` | `pillow-jxl-plugin` bundled into engine; quality 100 requests lossless. Single mode rejects multi-frame inputs *recognized by its decoder*. |
| **Create JPEG XL → Animation** | Multiple selected images or frames from an animated GIF/APNG/WebP are assembled as a **single animated `.jxl`** | Uses automatically installed official **`cjxl.exe`** (libjxl). No silent conversion to static. |
| **Create JPEG XL → Composite** | Stacks multiple images at canvas origin and saves **one flattened `.jxl`** | Transparency retained when possible. This is **not** a native editable layer format. |

### JXL feature clarity

- **Animation / multi-frame:** Supported for **creation** only if an external `cjxl` encoder is available; up to 200 input frames, 20–60,000 milliseconds per frame, default 200 ms. Input source order is frame order. The existing Pillow JXL reader only returns a still image for a JXL animation; importing or converting animation to other formats does **not** guarantee preservation of the other frames.
- **Layers:** The JPEG XL format supports internal layered compositing, but Rebound's **Composite** mode flattens them. It **does not** save/edit CDR layers or PSD-style editable layer data. Do not use `.jxl` as a backup substitute for `.cdr`.
- **Multiple images in a file:** Rebound uses actual animated frames for this, **not** standalone pages/documents in a JXL container. Separate named page storage is not implemented.

## Installation on Windows x64

1. Close CorelDRAW. Extract the ZIP.
2. Install **Python 3.12 x64**, **Visual Studio 2022 Build Tools with C++ and Windows SDK**, and a compatible 64-bit CorelDRAW installation.
3. Run **INSTALL.bat**. The source installer recompiles the engine and add-on and backs up the previous Novorius installation. It does not overwrite JLX Converter.
4. The installer automatically obtains official libjxl Windows x64 tools and checks both executables. Internet required on first install; offline ZIP option documented in `engine/tools/ANIMATION-ENCODER.txt`.
5. Restart CorelDRAW; open **JXL Novorius** Docker. Use **CHECK.bat** for troubleshooting.

> Windows builds, CorelDRAW versions, native DLL integration, and actual animated JXL `cjxl` output **still require validation on a Windows machine**.

## Panel workflows

**Import JXL (old behavior):** Leave **CREATE JPEG XL** and **Save converted files** unchecked. Browse or drop `.jxl` files with an open document. Import outputs PNG into the active layer.

**Convert JXL (old behavior + JXL):** Leave CREATE unchecked, check **Save converted files beside originals**, choose PNG / GIF / JPG / WebP / TIFF / BMP / JXL; drop `.jxl` sources. Output files get unique names.

**Create static JXL:** Check **CREATE JPEG XL (.jxl) from images**, pick **Single**, set quality, drop PNG/JPG/WebP/etc. One `.jxl` file per source; existing files are not overwritten.

**Create animated JXL:** Check CREATE, choose **Animation**, set frame duration (ms), browse multiple frames in order (or supply a GIF/APNG with multiple frames). Creates one `*-animation.jxl` beside the first source. `cjxl` must be installed. The UI logs which encoder was used.

**Composite stack:** Check CREATE, choose **Composite**, browse several images; the last file overlays the previous images. A shared canvas uses the maximum input width and height, top-left aligned. Creates `*-composite.jxl`.

## CLI examples

```powershell
novorius.exe doctor
novorius.exe create output.jxl input.png --mode single --quality 100 --live
novorius.exe create animated.jxl frame01.png frame02.png frame03.png --mode animation --quality 95 --duration-ms 150 --live
novorius.exe create composite.jxl bottom.png top.png --mode composite --quality 100 --live
novorius.exe export input.jxl output.webp --format webp --quality 90 --live
novorius.exe export input.jxl reencoded.jxl --format jxl --quality 100 --live
```

## Quality and safety

- `quality=100` requests lossless JXL output; lower settings use lossy encoding. The `cjxl` adapter maps quality to encoder `distance` approximately, so its visual appearance is **not numerically identical** to JPEG/WebP's quality sliders.
- PNG transparency is retained in static output and flattened composite output. Multi-frame source files may be normalized to RGBA, and *not all source metadata* survives conversion.
- Outputs are written with exclusive creation; an existing file is never intentionally replaced. Invalid JXL signatures, missing sources, corrupted images, extreme image budgets and invalid quality/duration are rejected.
- No native CorelDRAW `.cdr` import/export filter is registered; this is a Docker-based workflow. Exporting CorelDRAW vector objects to `.jxl` directly is **not implemented**. First export artwork as PNG, then convert it with Rebound.

## Verification

Local Linux CLI test suite exercises static JPEG XL encoding via FFmpeg fallback (because Windows `pillow-jxl-plugin` was unavailable in this environment), composite blending, quality 100, output signatures, output refusal, and all existing converters. External `cjxl`, the Windows bundled plugin, the C# UI build, and runtime CorelDRAW compatibility have not been tested. See `tests/REBOUND-LOCAL-RESULT.txt`.

See the original README.md for the legacy version/SDK compatibility matrix and initial Novorius setup notes.
