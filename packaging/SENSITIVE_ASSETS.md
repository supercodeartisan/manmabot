# Sensitive assets & backup policy

고객 배포본에서 맵 PNG·오프셋 텍스트 등을 **폴더 브라우징으로 바로 열어보지 못하게** 하는 계층입니다.  
완벽한 비밀 유지가 아닙니다. 실행 중인 클라이언트에서 메모리/캐시를 덤프하면 복구 가능합니다.

일상 배포 절차: [`INCREMENTAL_RELEASE.md`](INCREMENTAL_RELEASE.md) (pack-only).  
첫 빌드: [`RELEASE_PLAYBOOK.md`](RELEASE_PLAYBOOK.md).

---

## 1. 무엇을 보호하는가

| 자산 | 라이선스(MMB2) 고객 zip | 런타임 |
|------|-------------------------|--------|
| `Engine/data/**` (맵 PNG, cursors, catalog, world JSON 등) | **`Engine/data.pack`** + `Engine/BUILD.json` pin | `ensure_packed_assets()` RAM mount / logo TEMP |
| `Engine/analysis/**` 민감 텍스트 (+ `.csv`) 및 `analysis/dll/*.dll` | `Engine/analysis_text.pack` (MMB2) | `%TEMP%/manmabot_an_*` text+`dll/` materialize + overlay. `analysis_registry_file` / `analysis_dll_path`. 정상 종료 시 TEMP 삭제. 빈 analysis 하위 폴더 붕괴 (RBF-010) |
| `Engine/analysis/bin/*.exe` | 평문 (화이트리스트만) | `realtime_monitor_full.exe` + `inventory_listen.exe`만. 나머지 연구용 `*_930.exe`는 deny (RBF-010) |
| Nuitka `.pyd` / WinNotify 드라이버 | 평문 유지 | `LoadLibrary` / 드라이버 설치 모델 |

**Legacy unpack** 경로만: Stage 5 후 `unpack_customer_data.py`가 `data.pack`을 풀어 평문 `Engine/data/`를 두고 팩을 지운다. 상점 zip에는 쓰지 않는다.

의도적으로 **보호하지 않는 것**:

- 고객이 편집하는 `UserData/` (스케줄, 계정, 맵 오버레이)
- 번들 `python/`
- Authenticode 서명 키 / PFX (빌드 PC에만, 저장소에 커밋 금지)
- `Seller\SellerData` (판매자 PC 전용 — 고객 zip 금지)

---

## 2. 솔직한 한계 (기대치)

- 팩 키는 장치에 wrap된 CEK로 풀린다 (티켓+DeviceKey). 숙련된 RE는 실행 중 덤프가 가능하다.
- 목표: zip을 열거나 탐색기에서 맵/오프셋 폴더를 복사하는 **캐주얼 유출**을 막는 것. DRM 대체가 아님.

---

## 3. 개발 트리 vs 릴리스

| | 개발 저장소 | `release/portable/ManmabotV1` (licensed) |
|--|-------------|------------------------------------------|
| `Engine/data/` | **항상 평문 유지** (편집·디버그) | Stage 5 후 **`data.pack`만** (평문 폴더 삭제) |
| `Engine/analysis/*` | 평문 유지 | Stage 5 후 **`analysis_text.pack`만** (dll/csv 포함) |
| `Engine/BUILD.json` | 없음(또는 무시) | **필수** — 두 팩 sha256 + `cek_id` |
| 백업 | git / 로컬 백업의 정본 | 배포 zip은 pack-only |

**금지:** 개발 트리의 `Engine/data`를 Stage 5로 지우거나 팩만 남기지 말 것.  
`packaging/pack_assets.py` 는 `release/portable/...` 만 수정합니다. analysis 스냅샷은 **repo** `Engine/analysis` 기준이다.

---

## 4. 백업 정책

1. **정본** — 맵/커서/카탈로그: 개발 `Engine/data/`; 오프셋·DLL: 개발 `Engine/analysis/` (+ Research)
2. **릴리스 아티팩트** — `release/portable/ManmabotV1/` (+ `release/checksums/SHA256SUMS`)
3. **SellerData** — 별도 보안 백업 (다른 빌드 노트북으로 이전 시 필수)
4. **`signeddrv.sys`** — gitignored; Defender가 격리하기 쉬움. 백업 경로를 알아 두고 제품/`Drivers\SignedDriver`에 복구
5. **고객 PC** — 맵은 팩에서 마운트; 오프셋/DLL은 TEMP overlay. 강제 종료 잔여 TEMP는 다음 기동 stale wipe

유실 시: 개발 트리에서 증분 또는 Stage 1→5 재빌드 후 새 portable 배포.

---

## 5. 빌드 순서 (중요)

**Licensed pack-only (일상):**

```
incremental_release (또는 Stage 1→2→3→5) → verify_stage5 → Stage 4
```

`verify_stage5.py`는 **`data.pack`이 있을 때**만 의미가 있다. unpack 한 뒤에는 실패하는 것이 맞다.

**Legacy unpack:**

```
Stage 1 → 2 → 3 → 5 → verify_stage5 → unpack_customer_data.py → smoke → 4
```

체크섬(Stage 4)은 최종 고객 트리 기준. 절차: `INCREMENTAL_RELEASE.md` / `RELEASE_PLAYBOOK.md`.  
`run.py` → `ensure_packed_assets()` 이므로 Stage 2에 `session/asset_pack*.py`가 포함되어야 한다.

```bat
"%MANMABOT_BUILD_PYTHON%" packaging\verify_stage5.py
```

---

## 6. 런타임 훅

- `run_entry.main` → `ensure_packed_assets()` → `body_pose.refresh_offsets()`
- `session.asset_store` — `data.pack`이 있으면 `Engine/data` 읽기를 RAM으로
- Analysis: TEMP overlay (`RUNTIME_TEMP.md`). disk-only `Engine/analysis/registry`는 pack-only에서 깨짐 (RBF-008)
- 개발 트리에 평문 `Engine/data`가 있으면 data 마운트는 하지 않음

---

## 7. 관련 파일

| 파일 | 역할 |
|------|------|
| `Engine/session/asset_pack_format.py` | 팩 포맷 / 빌드·해제 |
| `Engine/session/asset_pack.py` | 기동 시 RAM 마운트 + 오프셋 임시 기록 |
| `Engine/session/asset_store.py` | 디스크에 풀지 않는 읽기 훅 |
| `packaging/pack_assets.py` | Stage 5 빌더 |
| `packaging/mmb2_stage5.py` | publish + carry-forward |
| `packaging/verify_stage5.py` | 팩 존재·라운드트립 검증 |
| `packaging/build_release.py --stage 5` | 엔트리 |
| `packaging/INCREMENTAL_RELEASE.md` | 다른 노트북 일상 재배포 |
