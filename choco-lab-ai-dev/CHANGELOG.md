# 변경 기록

## 2026-12-25 — nutri-app 확장 1~3단계 (운영 앱 변경 없음)
식약처 CSV 가져오기(출처·수집일·기준량 보존, 중복 방지) / 바코드(ZXing 내장, 체크숫자·DB 일치·연결 CSV) / 성분표 읽기(AI 전사 → 검산 → 사용자 확정). 새 시험 31+50+44, 기존 245·77·76·21 전부 통과. 상세: EXPANSION_STAGES.md

## 2026-12-24 — 안전망 구축 (앱 코드 변경 없음)
- 동결본 MANIFEST·검증 스크립트·보관본(tar.gz) 생성
- 컨테이너 교체 후 245개 재실행: 운영 앱·동결본 모두 245/245 통과, 항목별 결과 일치
- `tests/record_results.py`, `results/`, `TEST_REPORT.md` 추가, README 전면 갱신
- 발견: outputs 저장소가 읽기 전용 권한을 지원하지 않아 해시 검증 방식으로 보호
- 운영 파일 SHA-256 변화 없음 (`f9121c6d…`)

## 2026-12-23 — 안전망 폴더 생성
- 앱 코드 변경 없음. 기준선 245개 통과.

<!-- 이후 항목 형식: 날짜 / 변경 내용 / 테스트 수정이 있으면 사유 / 245개 결과 -->

## 2026-12-24 — 영향 관계 분석 추가
- `IMPACT_ANALYSIS.md` 추가(앱 코드 변경 없음). 동결본에서 알 수 없는 새 필드의 저장·내보내기·병합 동작을 실측.
- 발견: 병합 가져오기(`mergeData`)는 새 필드를 가져오지 않음. 확장 시 연결 지점으로 처리 필요.

## 2026-12-24 — 이미지 인식 개발 설계서
- DESIGN_IMAGE_RECOGNITION.md 추가(앱 코드 변경 없음)

## 2026-12-24 — 스파이크 페이지 추가 (운영 앱 변경 없음)
- `spikes/published/index.html`: 환경 점검용 별도 페이지(별도 artifact, 본인에게만 보임). 기존 앱·저장 키 미사용, IndexedDB 이름 `choco_spike`.
- 확정된 결정: 로컬 저장(IndexedDB, 서버·계정 없음) / 제품 DB는 식약처 공공 DB 기본 + CSV·직접 입력 병행 + 출처 구분 / 로그인 없는 공개형, 데이터는 브라우저별 독립.
- 245/245 통과 유지.

## 2026-12-24 — 이미지 인식 검증 도구·계획 (운영 앱 변경 없음)
- spikes/recog-lab, VERIFICATION_PLAN.md 추가. 채점 로직은 모의 응답 6가지 시나리오로 확인. 실제 사진 결과는 사용자 실행 대기.

## 2026-12-24 — 검증 도구 v1.1 (운영 앱 변경 없음)
- recog-lab: 실제 사진 체크 게이트(시험용은 통계 제외), 실제 영양정보 입력 확대, DB 영양값 비교, JSON/CSV 내보내기 추가
- tests/lab/test_lab.py 30개(도구 자체 시험, 기존 245개와 별개) 통과. LAB_SPEC.md 추가
- 시험 작성 오류 4건 정정(영양표 보임 체크 누락, 항목 수 9→10, BOM은 바이트로 확인): 앱 기준 변경 없음

## 2026-12-24 — 검증 도구 첫 실행 기록 (앱 변경 없음)
- results/lab-run-001-2026-12-24.json: 사진 8장, 실제 1장·AI 실행 2건(실제 1·시험용 1), 정답 입력 0건 → 정확도 판정 불가. 호출 가능성과 응답 시간(3.0·3.7초)만 확인.

## 2026-12-24 — 검증 도구 v1.2 (운영 앱 변경 없음)
- 채점 불가 표시, 정보 없음/인식 불가 구분·확신도 통일. CHANGES_v1.2.md 참조. v1.1 보관: spikes/recog-lab/archive
- tests/lab/test_lab_v12.py 37개 + 기존 test_lab.py 30개 통과(가상 데이터, 실제 성과 아님). test_lab.py는 버튼 선택자만 수정(요약 줄과 글자 겹침)

## 2026-12-24 — 검증 도구 이미지 읽기 안정성 (운영 앱 변경 없음)
- index.html: readable()/checkImg()/imgNote() 추가. 백업 archive/index.v1.2.html. tests/lab/test_lab_img.py 25개(가상 데이터, 실제 iPhone 시험 아님)

## 2026-12-24 — nutri-lab v1.0 신규 (운영 앱 변경 없음)
- spikes/nutri-lab/(index.html, product_template.csv), tests/lab/test_nutri.py(66개, 가상 데이터), NUTRI_LAB_SPEC.md 추가

## 2026-12-25 — nutri-lab: CSV 붙여넣기 가져오기 추가, 파일 선택 accept 제한 제거 (운영 앱 변경 없음). test_nutri.py 68개 통과(가상 데이터)

## 2026-12-25 — nutri-lab: 제품 별칭(alias) 추가(열린 방식 연결 개선), 재가져오기 시 별칭만 병합. test_nutri.py 71개 통과(가상 데이터). 운영 앱 변경 없음

## 2026-12-25 — nutri-lab: 미리보기 불가 시 무한 다시 그리기(렉) 결함 수정, 내 제품 2종 버튼 추가. test_nutri.py 75개 통과(가상 데이터). recog-lab에도 같은 패턴 존재(미수정). 운영 앱 변경 없음

## 2026-12-25 CHOCO SCAN(nutri-app) 신규 추가 — 사용자용 자동 분석 화면
- 새 파일: `spikes/nutri-app/index.html`(조립 결과), `spikes/nutri-app/src/*`(원본 조각), `spikes/nutri-app/build.py`. nutri-lab에서 검증된 순수 함수(CSV 가져오기·이름 매칭·AI 응답 정규화·사진 읽기)를 읽기 전용으로 가져와 사용. nutri-lab·기존 앱 파일은 수정하지 않음(nutri-lab 백업: `archive/nutri-lab.index.before_app.html`, 해시 일치 확인).
- 저장소: IndexedDB `choco_scan`(nutri-lab `choco_nutri`와 분리). 아티팩트 슬러그 130cb60c-bba1-4386-ad12-a3437ef2aadd.
- 기능: 사진 업로드만으로 AI 식별(목록 기반 → 실패 시 자유 식별) → DB 자동 연결 → 영양 분석·제품 비교. 정답 입력·제품 선택은 일반 화면에서 제거, 검증 모드에만 유지.
- 시험: `tests/lab/test_app.py`(+test_app_s2/s3/s4.py, fixtures/real_export_6photos.json) 74개 통과. 기존 245, nutri-lab 77 통과, 기존 앱 해시 불변.
