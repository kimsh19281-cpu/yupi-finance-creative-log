# YUPI FINANCE & CREATIVE LOG

스카이블루·화이트 테마의 개인 금융 및 창작 활동 대시보드입니다.

> 주의: `data/sample_data.json`의 투자·수입·지출 데이터는 전부 가상 데이터입니다. 실제 금융정보가 아닙니다.

## 현재 구현된 기능
- 가상 투자 종목 5개의 매입금액, 평가금액, 손익, 수익률 자동 계산
- 월별 수입·지출·순수익 집계
- 투자 자산 배분 파이차트
- 종목별 손익 차트
- 월별 현금흐름 차트
- 창작 프로젝트 진행 현황
- GitHub Actions에서 매시 30분 자동 재생성

## 실행 방법
Python 3.10 이상 권장.

```bash
pip install -r requirements.txt
python src/build_dashboard.py
```

생성된 `index.html`을 브라우저에서 열면 대시보드를 확인할 수 있습니다.

## GitHub 업로드 및 자동 실행
1. GitHub에서 새 저장소 `yupi-finance-creative-log`를 생성합니다.
2. 이 폴더의 전체 파일을 저장소에 업로드합니다.
3. 저장소 Settings → Actions → General에서 Workflow permissions가 허용되는지 확인합니다. 워크플로 파일에는 `contents: write`가 설정되어 있습니다.
4. Actions 탭에서 `Build YUPI dashboard`를 선택하고 Run workflow를 눌러 테스트합니다.
5. 성공하면 `index.html`과 `charts/`가 자동 갱신됩니다.
6. Settings → Pages → Deploy from a branch → `main` / `/ (root)`를 선택하면 공개 대시보드 URL을 만들 수 있습니다.

## 데이터 수정
`data/sample_data.json`을 편집합니다.
- `investments`: 종목명, 분류, 수량, 매입단가, 가상 현재가
- `transactions`: 날짜, 수입/지출, 카테고리, 내용, 금액
- `monthly_goals`: 월간 목표
- `projects`: 개인 프로젝트 진행률

현재 가격은 가상 데이터의 `current_price` 값을 사용합니다. 실제 시세 API는 연결되어 있지 않습니다.

## Notion 연동 단계
이 첫 버전은 Notion과 연결하기 전의 실행 가능한 대시보드 베이스입니다. 교수님 실습처럼 Notion에 자동 반영하려면 다음이 추가로 필요합니다.
- Notion Integration 생성 및 대상 페이지 공유
- Notion API token을 GitHub Secrets에 `NOTION_TOKEN`으로 등록
- 대상 Notion page/database ID 설정
- Python Notion 동기화 모듈 구현 및 API 테스트

토큰이나 비밀번호를 코드 파일에 직접 입력하거나 공개 저장소에 올리지 마세요.

## 제출 체크리스트
- [ ] GitHub 저장소에 전체 파일 업로드
- [ ] Actions 실행 성공 화면 캡처
- [ ] GitHub Pages 대시보드 실행 확인
- [ ] Notion에 최종 대시보드 구성
- [ ] Notion 전체 페이지를 PDF 한 파일로 내보내기
- [ ] PDF와 프로젝트 전체 폴더를 하나의 ZIP으로 압축
