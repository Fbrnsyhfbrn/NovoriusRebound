> **v0.8.1 update:** See RELEASE-0.8.1.txt for current UI. The descriptions of separate buttons and fourth creation mode below are historical.

# JXL Novorius Rebound v0.8.0

**v0.8.0 NEW:** See [LAYERED-0.8.0.md](LAYERED-0.8.0.md) for layer-preserving JPEG XL and separated CorelDRAW bitmap objects. All v0.7.5 modes remain; default Composite still flattens. See [REBOUND-README.md](REBOUND-README.md) for the new JPEG XL export, animated JXL creation, composite mode, dependencies and test status. The sections below are the historical **v0.6.1 baseline documentation**, retained for backwards-compatibility reference; its claims about unchanged sources and supported workflows describe the old release, not the Rebound patch.

---

# JXL Novorius

Experimental multi-version build of the JPEG XL extension for CorelDRAW on Windows x64. Built through vibe coding and AI-assisted development, based on the user-tested JLX Converter v0.4.1 host. Novorius v0.5.1 was user-tested on CorelDRAW 2026 Windows (JPG quality 100 export and live log). This v0.6.0-compat installer is experimental on all target versions; host and decoder source remain byte-identical to v0.5.1.

## Install
Close CorelDRAW, extract the ZIP and run `INSTALL.bat`. The build PC needs Python 3.12 x64, Visual Studio 2022 Build Tools (C++ x64 and Windows SDK), and the selected CorelDRAW x64 installation. The installer builds a separate engine and CPG/DLL, tests the decoder and deploys to `Programs64/Addons/JXLNovorius`. Select a detected version by its list index, or A (or Enter) to install on all detected versions with complete SDKs, including 2026. After installation, open the selected CorelDRAW. The native startup host requests the Novorius Docker; it should also be available under Window > Dockers. Run CHECK.bat if it fails. UNINSTALL.bat removes only Novorius. No shared engine or GUID with JLX Converter.

## Use
Drop one or more .jxl files into the dark Novorius panel or browse. Default mode imports a static PNG into the current document. Enable **Save converted files beside originals** for PNG, GIF, JPG, WebP, TIFF or BMP. Existing filenames are not overwritten. JPG/BMP flatten transparency on white; GIF has palette and binary-alpha limitations. JPG/WebP quality is adjustable; WebP quality 100 requests lossless. TIFF, PNG and WebP retain alpha where supported. Color profiles and DPI are passed when supported by the encoder; no guarantee of identical color in CorelDRAW. Animated JXL export is experimental and depends on the Python decoder exposing all frames and timing; import rejects multi-frame input exposed by the decoder. No native canvas drop or Ctrl+I filter. No reverse conversion or arbitrary input formats.

## CLI
`novorius.exe export input.jxl output.gif --format gif --quality 95`

## Development
`host/DockerUI.cs` is the WPF design; `host/startup.cpp` loads the Docker; `host/*.xslt` register its menu. `engine/tools/export.py` implements output encoders. Use a distinct branch; the original JLX Converter remains unchanged. See NOTICE for third-party attribution. No project license selected.

## Validation
Local tests use FFmpeg/libjxl for static fixtures and Pillow for output encoding, not the Windows bundled decoder. Windows compilation, coexistence, startup, menu, visual rendering and animation require target testing. See tests/LOCAL-RESULT.txt.

## Live diagnostics (v0.5.1)
The Docker has a collapsible live conversion log, copy and clear-view buttons, real decoder events, effective quality, output size, elapsed time, exit code and verified Corel object counts. The log persists under `%LOCALAPPDATA%\JXLNovorius\conversion.log` even when hidden. Clear view does not erase the disk log. Logs contain local filenames/paths; review before sharing. Quality applies only to JPG/WebP save mode; WebP 100 uses lossless encoding. PNG import remains lossless irrespective of slider. Progress is indeterminate because the decoder does not expose a reliable percentage. The installer rebuilds the engine and backs up the previous Novorius installation; do not pass an old engine EXE. CPG and UI registration are unchanged.

## Multi-version compatibility (v0.6.0-compat)

| Release | SDK major | Status |
| --- | --- | --- |
| 2026 | 27 | v0.5.1 user-tested baseline; new installer untested |
| 2025 | 26 | Candidate |
| 2024 | 25 | Candidate |
| 2022–2023 | 24 | Candidate |
| 2021 | 23 | Candidate |
| 2020 | 22 | Candidate |
| 2019 | 21 | Candidate |
| 2018 | 20 | Experimental legacy |
| 2017 | 19 | Experimental legacy |
| X8 | 18 | Experimental legacy |
| X7 | 17 | Experimental legacy |
| X6 and earlier / x86 / ARM64 | — | Out of scope |

The installer detects executable PE architecture and version, builds a separate CPG and WPF assembly using the selected installation's interop and type library, then tests the engine before deployment. It refuses ambiguous SDK paths rather than borrowing a newer SDK. Multiple target installs build independently; failures are reported. Existing installations are backed up. Do not assume that an SDK method's presence guarantees ABI or workspace compatibility. The existing Docker XSLT and CPG startup behavior are unchanged, including any unresolved menu registration differences. UI footer remains v0.5.1 because the runtime source is unchanged. Logs are shared across installed versions; test one CorelDRAW version at a time. No change to JLX Converter or macOS edition.

For a custom installation, run from PowerShell in the project directory:

```powershell
.\install.ps1 -CorelPrograms 'D:\CorelDRAW\Programs64'
```

Use a 64-bit Windows PowerShell session. Legacy CorelDRAW installations must run on a Windows version compatible with the Python 3.12 decoder and modern MSVC runtime build; no support for obsolete Windows releases is promised. The compiler, .NET Framework 4.x, Python and Windows SDK must be installed on the build machine.

### Testing each version
1. Close all CorelDRAW instances. Install only the desired target.
2. Launch that version with a blank document. Verify Docker auto-load.
3. Import `tests/fixtures/alpha_lossless.jxl`; verify 40×24 px and transparency.
4. Export JPG quality 20 and 95; inspect live log, file and dimensions. Test PNG, WebP, TIFF, GIF and BMP.
5. Drop `invalid.jxl`; ensure error, no new object, no crash.
6. Close and reopen CorelDRAW; verify startup. Close Docker and test reopening via menu if available.
7. Run CHECK.bat and report CorelDRAW version, `build-info.json`, logs, and compiler error if any. The build directory is printed in errors.

References: [X7 AddDocker](https://community.coreldraw.com/sdk/api/draw/17/m/framework.adddocker), [X7 IVGAppPlugin](https://community.coreldraw.com/sdk/api/draw/17/i/ivgappplugin), [2025 AddDocker](https://community.coreldraw.com/sdk/api/draw/26/m/framework.adddocker).

No actual Windows compilation or old CorelDRAW runtime tests were performed for this package. Local regression tests cover the unchanged engine only. PowerShell installer execution remains unverified.

## v0.6.1 build fix
Native build now runs from its own directory using CMD /d and captures stderr inside CMD before PowerShell reads the log. MSVC initialization, compiler lookup, source checks and native exit status are recorded. This is a targeted installer fix, not proof of compatibility with older CorelDRAW versions. If it fails, send the full native-build.log path printed by the installer.
