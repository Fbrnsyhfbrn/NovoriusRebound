# Rebound patch notes — v0.7.0

Based on the uploaded v0.6.1-buildfix source ZIP. Only the original project is patched; the older project wasn't overwritten.

## Modified
- `host/DockerUI.cs`: original dark Docker maintained; adds Create JXL checkbox, Single / Animation / Composite selector, frame duration and JXL export option.
- `engine/deck.py`: adds `create` command and optional animation encoder diagnosis.
- `engine/tools/export.py`: adds JXL output to the original format set.
- `install.ps1`: builds the modified engine, tests JPEG XL creation, detects and optionally copies cjxl.exe plus adjacent DLLs, updates release number.
- `check.ps1`: engine/encoder diagnosis.
- `README.md`: links the Rebound user guide, keeps original historical documentation.
- `tests/test_exports.py`: includes verification of JXL export with local available tools.

## Added
- `engine/tools/encode.py`: static JXL encoding, animated JXL via external libjxl cjxl, flattened image stacking, format validation, safety budgets, no overwrite, output verification, FFmpeg fallback if no Python plugin.
- `engine/tools/ANIMATION-ENCODER.txt`: safe optional installation steps.
- `tests/test_rebound.py`: test creation, alpha compositing, no overwrite, failure if encoder missing, CLI and parameter validation.
- `tests/REBOUND-LOCAL-RESULT.txt`: actual local test output.
- `REBOUND-README.md`: detailed usage, known limitations and Windows validation status.

## Deliberately unchanged
- `host/startup.cpp`, `host/AppUI.xslt`, `host/UserUI.xslt`, `host/Coreldrw.addon`
- `engine/tools/jxl.py`, `engine/tools/jxl.json`, `engine/requirements.txt`
- `discovery.ps1`, `uninstall.ps1`, batch launchers and existing static JXL fixtures

## Known limitations
- No Windows C# / MSVC CorelDRAW build or runtime test has been performed.
- `pillow-jxl-plugin==1.3.8` does not expose JXL animation frames. Animated JXL creation needs external `cjxl`; created animation output was not tested locally without this tool.
- Composite mode flattens alpha layers and cannot preserve CorelDRAW vector objects or editable PSD/CDR layers.
- One file containing unrelated separate page images, distinct from animation frames, is not implemented.
