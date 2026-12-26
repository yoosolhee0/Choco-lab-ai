# CHOCO-LAB-AI 개발 안전망

확장 개발 중에도 기존 기능과 데이터가 보존되는지 매번 확인하기 위한 폴더입니다.
**기존 245개 테스트가 깨지지 않는 것이 첫 번째 원칙입니다.**

## 폴더 구성
| 경로 | 내용 | 수정 |
|---|---|---|
| `frozen/choco-lab-ai.v2-frozen.html` | 확장 전 동작 버전(v2) 동결본 | 금지 |
| `frozen/MANIFEST.json` | 파일별 SHA-256·MD5·크기 | 금지 |
| `frozen/verify_frozen.py` | 동결본 변조 검사(0=정상) | - |
| `golden/legacy-app.pre-reliability.html` | 신뢰성 개선 이전 버전. 구버전 저장 형식 데이터를 만들어 보존 여부를 시험하는 용도 | 금지 |
| `archive/*.tar.gz` | 동결본·구버전·테스트·문서 일괄 보관본 + `ARCHIVE.sha256` | 금지 |
| `tests/` | 테스트 5묶음(245개), `baseline.json`, 실행기 | 사양 변경 시에만(규칙 2) |
| `results/` | 실행 결과 기록(JSON·로그) | 추가만 |
| `TEST_REPORT.md` | 최신 결과 보고서 | 갱신 |

## 사전 준비
python3, playwright, chromium 브라우저
    pip install playwright && playwright install chromium

## 실행 방법
1. 동결본 무결성: `python3 -I frozen/verify_frozen.py`  → "결과: 정상"
2. 빠른 검사(통과/실패만): `APP_URL=file:///경로/앱.html python3 -I tests/run_all.py`
3. 기록용 실행(항목별 결과 저장): `APP_URL=file:///경로/앱.html python3 -I tests/record_results.py <라벨>`
   → `results/<라벨>.json`, `results/<라벨>.log`
- `APP_URL` 생략 시 `/mnt/user-data/outputs/choco-lab-ai.html`
- `LEGACY_URL` 생략 시 `golden/legacy-app.pre-reliability.html`(test5가 사용)
- 소요: 전체 약 35초. 종료코드 0=전부 통과, 1=실패 또는 개수 불일치
- 테스트 임시 이미지는 `/tmp/choco_tests_out/`에 생기며 outputs를 건드리지 않음

## 테스트 구성(기준선 245개)
| 파일 | 개수 | 범위 |
|---|---|---|
| test.py | 65 | 기본 동작, AI 분석(모의 응답), 저장·가져오기·내보내기, 모바일 레이아웃 |
| test2.py | 30 | 배합·영양 계산(표시 기준량 환산, 누락=0 아님, 추정치 표시) |
| test3.py | 34 | 관능평가(평균/개인별 구분, 그래프, 개선 항목) |
| test4.py | 39 | 1·2차 비교(완성 수량·완제품 중량 분리, 개선율, 원인 분해) |
| test5.py | 77 | 데이터 신뢰성(확정본, 삭제 차단, 백업 검증, 이상값 경고, 구버전 데이터 보존) |

## 규칙
1. 확장 개발 후에도 `run_all.py`가 245개 전부 통과해야 한다.
2. 테스트 수를 줄이지 않는다. 사양 변경으로 테스트를 바꿔야 하면 사유를 `CHANGELOG.md`에 적고 `baseline.json`을 함께 갱신한다. 실패를 임의로 통과 처리하지 않는다.
3. 확장 개발은 **운영 파일이 아닌 별도 사본**에서 하고, 245개 통과를 확인한 뒤에만 운영에 반영한다.
4. 테스트는 가상 데이터와 모의 AI 응답을 쓴다. 실제 AI 호출·실제 휴대폰·실제 배포 환경은 별도 확인이 필요하다.
5. 새 기능은 기존 테스트를 고치지 말고 **새 테스트 파일**로 추가한다(`test6.py` …).

## 알려진 제약
- outputs 저장소는 파일 권한 변경(읽기 전용)을 지원하지 않는다. 동결본은 권한이 아니라 **해시 검증**과 보관본으로 보호한다. 가능하면 보관본을 내려받아 별도 보관한다.
- 앱에 미사용 구버전 함수 5개(vSensOld, vCmpOld, snapHTMLOld, expOld, impOld)가 남아 있다. 이번 단계에서는 정리하지 않았다.
