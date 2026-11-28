# UPDATE STATUS — Engine/analysis (2026-11-28)

> 선택 갱신. `D:\11-27analysis` + `D:\11_27` → 현재 트리. **통째 덮어쓰기 안 함.**
> 키트 오버레이 패키지 버그(`ST_BLOCK=0`, `INV_VEC=0x3D8`, `HSD_ADJ=0xD8`)는 정본에 맞게 보정.

| 항목 | 값 |
|---|---|
| 대상 | LC.exe **26.11.27.2001** |
| registry | **v41** · hash `28D538ADC825469A` |
| MGR | `0x17583F0` |
| PLAYER_X / ST_BLOCK | `0x17582A0` |
| ExperiencePct64 | `0x16A9B18` |
| MapSubsystemVftRva | `0x127DEC0` · MapIdOff `0x718` |
| INV_VEC / HSD_ADJ | `0x498` / `0x198` (구조 시프트 변동 없음) |
| 백업 | `Engine/analysis.bak_v39_*` |

## 검증

| 항목 | 결과 |
|---|---|
| `_build/check_configs.py` | **PASS** |
| 재빌드 DLL | shop / attacks_me / contested / realtime_monitor / hotbar |
| party/partyhud/uimsg | 키트 v41 바이너리 복사 |

## 남은 제한

- `Ent*VftRva` 등 미검증 절대주소는 0 격리 또는 구값 유지 (추정 금지)
- 의사결정/로그인/이동/전투/HP 로직은 변경 없음
- 인게임 스모크는 봇 재시작 후 확인
