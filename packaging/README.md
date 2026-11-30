# Manmabot V1 — packaging

개발 저장소(이 폴더 전체)는 **그대로 유지**합니다.  
고객용 산출물은 `release/` 아래에만 생성됩니다.

**다른 노트북에서 일상 재배포 (같은 CEK · pack-only):**  
→ [`INCREMENTAL_RELEASE.md`](INCREMENTAL_RELEASE.md) ← **여기부터**

**첫 고객 폴더 / `--force-full`:**  
→ [`RELEASE_PLAYBOOK.md`](RELEASE_PLAYBOOK.md)

**라이선스·CEK·고객 zip 형태:**  
→ [`../Engine/crypto/LICENSE_HANDBOOK.md`](../Engine/crypto/LICENSE_HANDBOOK.md)

**MMB2 Stage 5 상세:**  
→ [`STAGE5_MMB2.md`](STAGE5_MMB2.md)

**패키징 버그 수정 이력 (수동 패치 없이 재빌드만):**  
→ [`RELEASE_BUGFIX_LOG.md`](RELEASE_BUGFIX_LOG.md)

**민감 자산(맵 PNG·오프셋) 팩 / 백업 정책:**  
→ [`SENSITIVE_ASSETS.md`](SENSITIVE_ASSETS.md)

**TEMP overlay / body_pose refresh:**  
→ [`RUNTIME_TEMP.md`](RUNTIME_TEMP.md)

**고객 설치 EXE / Interception 자동 등 (미구현 로드맵):**  
→ [`CUSTOMER_HARDENING_ROADMAP.md`](CUSTOMER_HARDENING_ROADMAP.md)

**Commercial Nuitka POC (일상 배포 아님):**  
→ [`COMMERCIAL_NATIVE_POC.md`](COMMERCIAL_NATIVE_POC.md)

**keep-script / `__init__.py` 슬림 정책 검사:**  
→ `python\python.exe packaging\verify_shims.py`

## Decisions (locked)

| Item | Choice |
|------|--------|
| Compile strategy | In-place `.pyd` / Nuitka `--module` (Stage 2+) |
| Tools | Customer pack excludes `Tool_*.bat` and entire `Tools/` |
| Dev tree | Never deleted or replaced by release |
| Licensed customer zip (current) | **Pack-only:** `Engine/data.pack` + `analysis_text.pack` + `Engine/BUILD.json`. No `unpack_customer_data`. See INCREMENTAL_RELEASE.md + LICENSE_HANDBOOK |
| Legacy / trial unpack path | Stage 5 → verify → unpack → plain `Engine/data`, delete `data.pack`. Playbook only |
| Routine rerelease driver | Full CPython via `MANMABOT_BUILD_PYTHON` (not portable `python\`) |

## Stages

| Stage | Command | What it does |
|-------|---------|--------------|
| 0 | `python packaging/build_release.py --stage 0` | Validate manifests; write `release/version-info/` |
| 1 | `python packaging/build_release.py --stage 1` | Clean portable copy (no compile yet) |
| 2 | `python packaging/build_release.py --stage 2` | In-place Nuitka `--module` compile inside portable |
| 3 | `python packaging/build_release.py --stage 3` | Copy pruned `python\` (drop torch/ultralytics/build tools) |
| 5 | `python packaging/build_release.py --stage 5` | Obfuscated `Engine/data.pack` + `analysis_text.pack`; strip plain assets |
| 4 | `python packaging/build_release.py --stage 4` | SHA256 checksums + optional Authenticode signing |

**일상 재배포**는 위 전체 Stage가 아니라 [`INCREMENTAL_RELEASE.md`](INCREMENTAL_RELEASE.md)다.

첫 빌드(또는 `--force-full`) — **pack-only 라이선스**로 끝낼 때:

```bat
set MANMABOT_CEK_ID=4d6dcda5-0ff2-490f-80c2-d4b8e365df4b
set MANMABOT_SELLER_DATA=%CD%\Seller\SellerData
set MANMABOT_BUILD_PYTHON=<full-python-3.14\python.exe>
"%MANMABOT_BUILD_PYTHON%" packaging\build_release.py --stage 1 --skip-python --no-checksums
"%MANMABOT_BUILD_PYTHON%" packaging\build_release.py --stage 2 --no-checksums
"%MANMABOT_BUILD_PYTHON%" packaging\build_release.py --stage 3 --no-checksums
"%MANMABOT_BUILD_PYTHON%" packaging\build_release.py --stage 5 --no-checksums
"%MANMABOT_BUILD_PYTHON%" packaging\verify_stage5.py
"%MANMABOT_BUILD_PYTHON%" packaging\build_release.py --stage 4 --skip-sign
```

(Legacy unpack 경로가 필요하면 Stage 5 검증 뒤 `unpack_customer_data.py` → `smoke_portable.py` → Stage 4. 자세한 표는 INCREMENTAL §3 / playbook.)

Stage 2 smoke test (one module):

```bat
python\python.exe packaging\build_release.py --stage 2 --packages session --limit 1 --no-checksums
```

### Stage 2 requirements

- Full CPython **3.14** with `include\Python.h` (set `MANMABOT_BUILD_PYTHON` if auto-detect fails)
- Build deps: `python -m pip install -r packaging\requirements-build.txt` on that full interpreter
- MSVC (`cl`) or MinGW — Nuitka uses these for the C backend
- Portable tree from Stage 1 already present under `release\portable\ManmabotV1`

Stage 2 compiles each `.py` to a sibling `.pyd` (keeps `Path(__file__)` layouts), then deletes the `.py` except scripts listed in `manifests/keep_scripts.txt` (`run.py`, `launcher_manmabot.py`, `Engine/autologin/bot/bot2.py`).

Fast check without copying the ~1.8 GB `python\` tree:

```bat
python\python.exe packaging\build_release.py --stage 1 --skip-python
```

Dry-run (list actions only):

```bat
python\python.exe packaging\build_release.py --stage 1 --dry-run
```

Verify a Stage 1 portable folder:

```bat
python\python.exe packaging\verify_portable.py
```

Verify Stage 2 compiled imports:

```bat
python\python.exe packaging\verify_stage2.py
```

### Stage 3 notes

- Copies `python\` into the portable folder **without** torch / ultralytics / pytest / Nuitka / PyInstaller / matplotlib, etc.
- Keeps runtime needs: PySide6, numpy, OpenCV, PyYAML, mss/dxcam/keyboard/interception, onnxruntime/RapidOCR, scipy, pywin32, **`cryptography`**, **`rfc8785`**, …
- Repo embeddable `python\` must already have those license deps; Stage 3 / incremental recopy runs `verify_runtime_imports` (RBF-011)
- Manifest: `manifests/prune_site_packages.txt`
- Typical size drop observed: ~1890 MB → ~1050 MB

### Stage 4 notes

Checksums (always). Incremental release already runs Stage 4 at the end.

```bat
"%MANMABOT_BUILD_PYTHON%" packaging\build_release.py --stage 4 --skip-sign
"%MANMABOT_BUILD_PYTHON%" packaging\verify_checksums.py
```

**Pack-only (licensed):** Stage 5 → `verify_stage5` → Stage 4. Checksums **include** both `.pack` files and `Engine/BUILD.json`.  
**Legacy unpack:** Stage 5 → `verify_stage5` → `unpack_customer_data` → smoke → Stage 4 (then `data.pack` is gone).

Defender may quarantine `Drivers\SignedDriver\signeddrv.sys` during hashing — exclude that path; packaging skips unreadable files with a warning.

### Stage 5 notes

```bat
set MANMABOT_CEK_ID=4d6dcda5-0ff2-490f-80c2-d4b8e365df4b
set MANMABOT_SELLER_DATA=%CD%\Seller\SellerData
"%MANMABOT_BUILD_PYTHON%" packaging\build_release.py --stage 5
"%MANMABOT_BUILD_PYTHON%" packaging\verify_stage5.py
```

- Builds / carry-forwards `Engine/data.pack` and `Engine/analysis_text.pack` (MMB2, same CEK). Publishes **`Engine/BUILD.json`** with both sha256 pins.
- Analysis pack: offset text/json/csv **and** `dll/*.dll` from **repo** `Engine/analysis` (skips `*.new.dll`). Plain copies stripped from portable; empty dirs collapsed (RBF-009/010).
- **Licensed zip keeps both packs** — do not run `unpack_customer_data` for shop customers.
- Runtime: `ensure_packed_assets()` → TEMP overlay; `body_pose.refresh_offsets()` after ensure (`RUNTIME_TEMP.md`).
- Dev tree `Engine/data` / `Engine/analysis` are never touched.
- Policy: [`SENSITIVE_ASSETS.md`](SENSITIVE_ASSETS.md), [`STAGE5_MMB2.md`](STAGE5_MMB2.md)

Outputs:
- `release/portable/ManmabotV1/Engine/BUILD.json` — customer MMB2 pin (required)
- `release/portable/ManmabotV1/Engine/*.pack`
- `release/checksums/SHA256SUMS`
- `release/portable/ManmabotV1/SHA256SUMS.txt`
- `release/version-info/BUILD.json` — packaging stage record (not the CEK pin)

Optional Authenticode signing (build machine only — **do not commit certs/passwords**):

```bat
set MANMABOT_SIGN=1
set MANMABOT_SIGN_PFX=C:\secure\codesign.pfx
set MANMABOT_SIGN_PASSWORD=***
python\python.exe packaging\build_release.py --stage 4
```

Or use a store certificate:

```bat
set MANMABOT_SIGN=1
set MANMABOT_SIGN_THUMBPRINT=YourCertSha1Thumbprint
```

Without those env vars, Stage 4 still writes checksums and skips signing safely.  
`signtool.exe` was detected on this machine under Windows Kits when present.

- Compiles **per `.py` file** to a sibling `.pyd` (preserves `Path(__file__)` data paths)
- Leaves `__init__.py` / `__main__.py` as thin shims (Nuitka cannot `--module` those as single files)
- Keeps `run.py`, `launcher_manmabot.py`, `Engine/autologin/bot/bot2.py` as scripts
- Build interpreter must be full CPython 3.14 with headers (`MANMABOT_BUILD_PYTHON`); portable `python\` is embeddable and cannot compile
- Customer runtime still uses portable `python\` to load the `.pyd` files

## Output layout

```
release/
  portable/ManmabotV1/     customer folder
  checksums/               SHA256SUMS (Stage 1+)
  version-info/            BUILD.json
```

## Manifests

- `manifests/root_files.txt` — root files to copy
- `manifests/allow_roots.txt` — top-level directories to copy
- `manifests/deny_globs.txt` — paths/patterns never shipped

## New dependencies

Stage 0–1: **none** (stdlib only).  
Stage 2 build machine: see `requirements-build.txt` (`nuitka`, `ordered-set`, `zstandard`) installed into the **full** CPython 3.14 used for compiling (not required inside the customer `python\` tree at runtime).

## Rollback

Delete `release\`. The development tree is untouched.
