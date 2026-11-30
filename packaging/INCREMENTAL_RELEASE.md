# 바뀐 파일만 다시 릴리스 (일상 재배포)

다른 노트북에서도 **이 문서만** 따라가면 된다.  
첫 고객 폴더는 [`RELEASE_PLAYBOOK.md`](RELEASE_PLAYBOOK.md)의 전체 Stage다.  
`release\portable\ManmabotV1`이 **이미 있으면** Stage 1을 다시 돌리지 말고 여기로 온다.

현재 **라이선스(MMB2) 고객 zip**은 **pack-only**다:

- 유지: `Engine\data.pack` + `Engine\analysis_text.pack` + `Engine\BUILD.json`
- **하지 않음:** `unpack_customer_data.py` (평문 `Engine\data`로 풀지 않음)
- 라이선스/키 교환: [`Engine/crypto/LICENSE_HANDBOOK.md`](../Engine/crypto/LICENSE_HANDBOOK.md)

개발 트리의 로그인·이동·전투·HP **동작 코드**는 이 도구가 바꾸지 않는다.  
소스를 이미 바꾼 뒤에, 그 바이트를 고객 폴더에 반영하는 일만 한다.  
의사결정/로그인/이동/전투/HP를 **새로 고치려면** 배포 전에 별도 동의 + `Docs/decision_change_log.md` 기록이 필요하다 (문서만 갱신하는 것은 OK).

---

## 0. 다른 노트북 사전 준비 (한 번)

| 항목 | 내용 |
|------|------|
| OS | Windows 10/11 x64, 여유 디스크 ≥ 8 GB |
| 제품 트리 | 이 저장소 전체 (dev `Engine/`, `UI/`, `Drivers/`, `python/`, `Seller/SellerData`, `packaging/`) |
| 고객 폴더 | `release\portable\ManmabotV1` (없으면 플레이북 첫 빌드부터) |
| 빌드 파이썬 | **정식** CPython 3.14 + `include\Python.h` (embeddable `python\` 아님) |
| Nuitka/빌드 deps | 그 정식 파이썬에서 `pip install -r packaging\requirements-build.txt` |
| MSVC | `cl` (VS 2022 Build Tools). 없으면 스크립트가 `vcvars64.bat`로 재실행 |
| SellerData | `Seller\SellerData` 전체 (CEK vault, 서명키). **고객 zip에 넣지 말 것** |
| 라이선스 런타임 | 저장소 `python\`에 `cryptography` + `rfc8785` (없으면 License「요청 실패」— RBF-011) |
| Defender | `Drivers\SignedDriver` (및 가능하면 제품 루트) **제외**. `signeddrv.sys`는 PUA로 격리되기 쉬움 |

`signeddrv.sys`가 없으면 백업/다른 PC의 동일 바이너리로 `Drivers\SignedDriver\`와 포터블 쪽에 복구한 뒤, 제외를 넣고 Stage 4를 다시 돌려 체크섬에 포함시킨다.

---

## 1. 일상 재배포 체크리스트 (pack-only · 같은 CEK)

### 1.1 환경 (PowerShell / cmd)

CEK를 **새로 만들지 않는다** (`cek create` 금지). 현재 상점 에포크:

```bat
cd /d <product-root>
set MANMABOT_CEK_ID=4d6dcda5-0ff2-490f-80c2-d4b8e365df4b
set MANMABOT_SELLER_DATA=<product-root>\Seller\SellerData
set MANMABOT_BUILD_PYTHON=C:\Users\<you>\AppData\Local\Python\pythoncore-3.14-64\python.exe
set PYTHONPATH=Engine;packaging
```

`MANMABOT_BUILD_PYTHON` 경로는 그 PC의 정식 3.14로 바꾼다.  
**증분 스크립트 자체도 이 인터프리터로 실행한다.**  
포터블 `release\portable\ManmabotV1\python\python.exe`로 돌리면 python recopy 중 `libcrypto` 잠금으로 실패할 수 있다 (2026-11-22).

### 1.2 사전 확인

```bat
"%MANMABOT_BUILD_PYTHON%" -c "import sys; print(sys.version)"
python\python.exe -c "import cryptography, rfc8785; print('ok', cryptography.__version__)"
dir Drivers\SignedDriver\signeddrv.sys
dir release\portable\ManmabotV1\python\python.exe
```

- ZF / smoke / 포터블 파이썬을 쓰는 프로세스는 끈다.
- CEK·SellerData·빌드 파이썬이 위와 맞는지 확인한다.

### 1.3 dry-run → 적용

```bat
"%MANMABOT_BUILD_PYTHON%" packaging\incremental_release.py --dry-run
"%MANMABOT_BUILD_PYTHON%" packaging\incremental_release.py
```

`--dry-run`은 계획만 보여 주고 쓰지 않는다.  
인자 없이 실행하면 바뀐 파일만 반영하고, **끝에서 Stage 4**(deny prune + 빈 폴더 붕괴 + 체크섬)까지 한다.  
고객 zip은 자동으로 만들지 않는다.

### 1.4 검증 (필수)

```bat
"%MANMABOT_BUILD_PYTHON%" packaging\verify_stage5.py
```

그다음 **직접** 연다: `release\portable\ManmabotV1\Engine\BUILD.json`

- `cek_id` = `4d6dcda5-…` (같음)
- `packs`에 **`data.pack`과 `analysis_text.pack` 둘 다** (sha256 / pack_id_hex)
- 새 `build_id`가 생겼는지 기록

스모크 (선택·권장):

```bat
release\portable\ManmabotV1\python\python.exe -c "import cryptography, rfc8785; print('crypto_ok')"
dir release\portable\ManmabotV1\Engine\*.pack
dir release\portable\ManmabotV1\Drivers\SignedDriver\signeddrv.sys
```

평문 `Engine\analysis\dll` / 민감 `.csv` / `body_pose.py`가 고객 트리에 **없어야** 한다 (팩·`.pyd`만).

### 1.5 고객에게 줄 것

1. Zip **오직** `release\portable\ManmabotV1`
2. (선택) `release\checksums\SHA256SUMS`
3. 라이선스 키 + OOB 요청/응답 절차 → `LICENSE_HANDBOOK.md`

### 1.6 기록

`Docs\decision_change_log.md` 맨 위에 짧게:

- Intent / Shared(패키징만인지) / Consent / Result(`build_id`, CEK)

### 1.7 하지 않는 것 (일상)

- CEK 회전 / `cek create`
- Stage 1 `--force-full` (폴더가 멀쩡하면)
- Commercial Nuitka / `COMMERCIAL_NATIVE_POC.md` 통합
- `unpack_customer_data.py` (pack-only zip이면)
- 의사결정·로그인·이동·전투·HP 코드를 동의 없이 손보기

---

## 2. 무엇을 비교하는가

`git diff`는 쓰지 않는다. 배포 대상 파일을 모두 해시한다 (gitignored `*.png` / `*.dll` / `*.sys` 포함).

| 종류 | 바뀌었을 때 |
|------|-------------|
| `.py` 모듈 | 그 파일만 Nuitka `.pyd` |
| `__init__.py`, `run.py`, `bot2.py` | `.py` 그대로 복사 |
| 맵 PNG, yaml, DLL, EXE, bat | 그 파일만 복사 |
| `Engine\analysis` (텍스트/json/csv/`dll/*.dll`) | **repo** 스냅샷으로 `analysis_text.pack` 재암호화; 평문은 고객 폴더에 안 남김 (`*.new.dll` 제외) |
| `Engine\data` 내용 불변 | 기존 `data.pack`을 BUILD에 **carry-forward** |
| `Engine\data` 내용 변경 | `data.pack` 재빌드 (analysis는 carry-forward 가능) |
| 묶인 `python\` | fingerprint가 다르면 런타임 재복사 + `verify_runtime_imports` |

해시가 같으면 건너뛴다. 계획 전체는 `release\version-info\incremental-plan.txt`.  
기준 해시: `release\version-info\INPUTS.json` (끝나면 Stage 4가 갱신).

읽기 실패(Defender가 `signeddrv.sys`를 잠금/격리) 시 그 파일은 해시에서 **skip** 하고 경고만 낸다. 제외를 넣은 뒤 파일이 살아 있으면 다음 Stage 4에서 체크섬에 들어간다.

고객 폴더 `UserData`의 이 PC 계정·로그·스케줄은 체크섬 전에 지운다. 개발 `UserData`는 그대로. `defaults`만 남긴다.

Stage 4 직전: `prune_denied_from_portable` — `**/tests` 등 deny 잔여 삭제, **빈 폴더 붕괴** (`UserData/`·`python/` 유지). 팩에 빠진 뒤 남은 `Engine/analysis` 빈 껍데기는 여기서 사라진다 (RBF-010).

websocket 등 `compile_packages.txt`에 있는 패키지는 `.pyd`로 나간다 (RBF-009).

---

## 3. 두 가지 고객 형태 (헷갈리지 말 것)

| 형태 | 폴더 내용 | 절차 |
|------|-----------|------|
| **Licensed MMB2 (현재 일상)** | `data.pack` + `analysis_text.pack` + `Engine\BUILD.json` | 이 문서 §1. **unpack 없음** |
| **Legacy / trial unpack** | 평문 `Engine\data`, `data.pack` 없음 | 플레이북 Stage 5 → `verify_stage5` → `unpack_customer_data` → smoke → 4 |

`smoke_portable.py`는 unpack 경로를 가정한다(평문 data, `data.pack` 없음). pack-only에서는 §1.4의 import/팩/`BUILD.json` 확인을 쓴다.

---

## 4. 전체를 다시 만드는 경우

- 고객 폴더가 없다 / 깨졌다
- 컴파일·deny 목록을 바꿨는데 증분으로 맞출 수 없다

```bat
"%MANMABOT_BUILD_PYTHON%" packaging\build_release.py --stage 1 --skip-python --no-checksums --force-full
```

그 다음은 [`RELEASE_PLAYBOOK.md`](RELEASE_PLAYBOOK.md) Stage 2부터.  
`--force-full`은 고객 폴더를 **지운다**. 라이선스 pack-only로 끝낼지, unpack 경로로 끝낼지 플레이북 서두의 표를 따른다.

---

## 5. 관련 문서

| 문서 | 역할 |
|------|------|
| [`RELEASE_PLAYBOOK.md`](RELEASE_PLAYBOOK.md) | 첫 전체 빌드 / `--force-full` |
| [`STAGE5_MMB2.md`](STAGE5_MMB2.md) | MMB2 publish · carry-forward |
| [`SENSITIVE_ASSETS.md`](SENSITIVE_ASSETS.md) | 무엇을 팩에 넣는지 |
| [`RUNTIME_TEMP.md`](RUNTIME_TEMP.md) | TEMP overlay / `refresh_offsets` |
| [`RELEASE_BUGFIX_LOG.md`](RELEASE_BUGFIX_LOG.md) | RBF-008…012 |
| [`../Engine/crypto/LICENSE_HANDBOOK.md`](../Engine/crypto/LICENSE_HANDBOOK.md) | 키·Fulfill·고객 zip |
| [`../Docs/decision_change_log.md`](../Docs/decision_change_log.md) | 배포/로직 변경 기록 |
