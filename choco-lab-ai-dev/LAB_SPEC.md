# 이미지 인식 검증 도구(recog-lab) 명세

## 1. 독립성
| 항목 | 규칙 | 시험으로 확인 |
|---|---|---|
| 코드 | `spikes/recog-lab/index.html` 단일 파일. 기존 `choco-lab-ai.html`을 읽거나 불러오지 않음 | 파일 분리 |
| 저장 | IndexedDB `choco_recog`만 사용. **localStorage 미사용**, 기존 앱 키(`chocolab_v1*`) 접근 0 | test_lab.py: localStorage 접근 0, IndexedDB 이름 1개 |
| 네트워크 | 외부 요청 0 | test_lab.py |
| 게시 | 기존 앱과 별도의 비공개 페이지(본인에게만 보임) | - |
| 기존 앱·동결본 | 변경 없음(해시 검증) | verify_frozen.py, 245개 테스트 |

## 2. 실제 검증 성과의 기준
- 사진을 추가할 때 **"실제 제품 사진입니다"를 체크한 사진만** `real=true`이며 통계·보고서 수치·요약에 집계됩니다.
- 체크하지 않은 사진은 `시험용`으로 표시되고 통계에서 제외됩니다. 내보내기에는 `real=false`로 구분되어 담깁니다.
- 가상 이미지를 만드는 기능은 이 도구에 없습니다.
- 실제 사진 결과가 0건이면 보고서에 "실제 사진 검증 결과가 아직 없습니다"가 표시됩니다.

## 3. 입력(정답)
제품 종류, 브랜드, 제품명, 바코드 숫자, 실제 표시 영양정보(열량, 탄수화물, 당류, 단백질, 지방, 나트륨), 표시 기준량 글자(기록용), 사진 구분(앞면/뒷면/바코드/낱개 등), 그리고 이 사진에서 글자가 **보이는지**(브랜드/제품명/바코드/영양표).

## 4. 채점
정답 / 오답(확신 오답 별도 집계) / 놓침 / 미확인(정상) / 근거 없는 답. 원본과 앱 정책 적용 후(확신 기준 미만, 무효 체크디지트는 미확인)를 나란히 계산한다. 자세한 정의는 VERIFICATION_PLAN.md §3.

## 5. 영양 DB 비교(선택)
공공 DB CSV를 올리면 AI가 읽은 브랜드·제품명으로 후보 3개를 만든다(자동 확정 없음). 정답 제품이 후보에 있으면 DB 영양값과 사용자가 입력한 실제 영양값을 항목별로 비교한다. 표시 기준량이 같은지는 사용자가 확인해야 한다.

## 6. 내보내기 형식
**JSON** `choco-recog-lab-results.json`
```
tool, version, exportedAt, note
settings: { confidence_threshold, tiers[] }
counts: { real, real_done, test_only }
summary: { raw: {필드: {correct,wrong,miss,unk,unsupported,na,confWrong}}, policy_applied: {...} }   // 실제 사진만
cases[]: { id, file, real, tag, truth{}, visible{brand,product,barcode,label}, ai{}, discarded_keys[], ms, tier, error, at,
           verdict{필드:{raw,policy}}, db_top3[]|null }
```
사진 원본은 포함하지 않는다.
**CSV** `choco-recog-lab-results.csv` (UTF-8 BOM, 엑셀에서 한글 정상 표시): 한 행 = 사례 × 항목
`file, real, tag, field, truth, visible, ai_value, ai_confidence, raw_verdict, policy_verdict, ms, tier, error`
다운로드가 막히는 환경에서도 같은 내용이 화면의 텍스트 칸에 표시되어 복사할 수 있다.

## 7. 기존 앱과 통합하기 전 조건
통합은 아래가 모두 충족되고 **사용자가 명시적으로 승인한 뒤에만** 진행한다.
1. 실제 사진 검증 완료(`real=true` 사례로 결과 보고서 작성)
2. 합격 기준에 대한 사용자 합의(VERIFICATION_PLAN.md §5는 제안값)
3. 통합 설계서와 영향 범위 보고(IMPACT_ANALYSIS.md 기준)
4. 개발 사본에서만 통합하고, 기존 245개 테스트 전부 통과, 동결본 해시 유지

## 8. 자체 시험
`tests/lab/test_lab.py`(30개, 가상 데이터·모의 AI만 사용, **실제 검증 성과가 아님**): 독립성, 실제/시험용 구분, 채점, 영양 비교, 일괄 실행 중단, 내보내기, XSS, 새로고침 유지, 폰·태블릿 폭.
`LAB_URL=file:///…/spikes/recog-lab/index.html python3 -I tests/lab/test_lab.py`
