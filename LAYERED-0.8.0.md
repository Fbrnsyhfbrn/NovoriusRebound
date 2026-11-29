> **v0.8.1 update:** See RELEASE-0.8.1.txt for current UI. The descriptions of separate buttons and fourth creation mode below are historical.

# JXL Novorius Rebound v0.8.0 — Layer-preserving JPEG XL

Based on the user-supplied source ZIP v0.7.5. **Source installer**, not a Windows binary. Windows installer, SDK compatibility, Docker UI and CorelDRAW runtime are **not verified here**.

## Why this new option?

`Composite: flattened stack` from older versions is *destructive*. Once source photos have been alpha-composited into a flattened JXL preview, pixels hidden by upper layers are lost. There is no reliable conversion that regenerates the source photos from that old file. v0.8.0 **does not claim to recover lost sources**.

A new `Layered: separable images / Corel objects` mode proactively embeds the original source images (lossless PNG RGBA) inside a private `nvrL` box of a standards-compatible JPEG XL **container**, alongside the flattened preview image. General JXL readers see the preview; v0.8.0 can unpack the individual images again. This application-level metadata is **not native CDR, PSD layers, JXL animation, vector objects or a generic standard JXL layer scheme**. Unrelated apps may discard it when re-encoding.

Layer count 1–200 in engine (UI currently asks for two or more). Canvas maximum normalized across images; composite alignment matches old mode: top-left, source order bottom to top. Names are taken from source filenames. PNG layers are always preserved losslessly even if the JXL *preview* uses a lower quality slider setting. Image metadata, editable text and native vector geometry from original CDR files are not recovered.

## New CorelDRAW panel workflow

1. Close CorelDRAW, extract ZIP, run `INSTALL.bat` from an Administrator-capable Windows account and choose a detected CorelDRAW version with a complete SDK. The installer builds separately for each version and automatically obtains the official libjxl CLI tools.
2. Restart CorelDRAW. In the **JXL Novorius** Docker, check `CREATE JPEG XL (.jxl) from images`, choose **Layered: separable images / Corel objects**, and browse/drop **multiple separate image files**. The resulting `*-layered.jxl` is placed next to the first source.
3. For plain PNG assets: click **JXL -> PNG parts (separate files)** and choose a layer-preserving JXL. Output goes to a new `name-parts` folder with transparent `part-0001-...png`, etc. Files retain each original bitmap size, one image per PNG.
4. For CorelDRAW: **open a document**, click **JXL -> Corel objects (separate bitmaps)** and select the JXL. Each part imports through the existing PNG import filter as an **independent, movable, resizable bitmap object**. The layer overlay/order is source order. These are bitmaps, not editable text/vector paths. Save your CorelDRAW document as CDR afterwards.
5. For **animated JXL** without embedded layers, the same buttons can extract all visible frames using `djxl.exe`. These are **complete animation frames**, not original composition layers. An ordinary static or previously flattened Composite without embedded sources correctly refuses to pretend layers were recovered.

Old buttons and workflows (Single, Animation, Composite, JXL to GIF, general JXL import/conversion) are retained. The new `Layered` choice does NOT silently replace the older `Composite` option.

## CLI (developer / support)

```powershell
novorius.exe create artwork-layered.jxl background.png logo.png text-overlay.png --mode layered --quality 100 --live
novorius.exe unpack artwork-layered.jxl artwork-parts --live
```

`unpack` requires the destination folder NOT to exist, to avoid destroying existing work. File source names (not full paths) are preserved in embedded metadata. Custom payload may increase file size significantly because all original PNG pixel data are retained. Do not run arbitrary untrusted JXL files without up-to-date application security protections.

## Implementation details & current validation

- `engine/tools/layers.py`: standards-compatible JPEG XL container and private `nvrL` application box before the codestream; ZIP/manifest, PNG data and per-image SHA-256 integrity validation.
- `engine/tools/encode.py`: `layered` creation mode; every other mode unchanged.
- `engine/deck.py`: new `unpack` CLI.
- `host/DockerUI.cs`: new dropdown item plus 2 buttons, bulk PNG import to active CorelDRAW layer, separate bitmap objects.
- `install.ps1`: additional creation/unpack smoke check before deploying the addon.
- `tests/test_layered80.py`: roundtrip, real FFmpeg/libjxl preview decoding, lossless source PNG pixel check, CLI, overwrite refusal, and animated frames fallback with mock `djxl` decoder.

Local Linux verification: Python compilation and **18 unit tests passed**. A real sample with two images generated one JPEG XL preview with the private box before `jxlc`; FFmpeg/libjxl successfully decoded the preview, and two independent transparent PNGs were extracted. CorelDRAW runtime/import alignment, Windows C# compilation, actual `djxl` animation fallback, and SDK versions **still need on-machine validation**. No compiled Windows EXE is provided in this source ZIP.
