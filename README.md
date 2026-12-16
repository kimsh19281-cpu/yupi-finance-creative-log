# YUPI FINANCE & CREATIVE LOG

스카이블루·화이트 테마의 개인 금융 및 창작 활동 통합 대시보드입니다.

> **데모 데이터 안내:** 투자 종목, 가격, 수입·지출은 기능 시연을 위한 가상 데이터입니다. 실제 금융 시세나 투자 권유가 아닙니다.

## 주요 기능

- 국내·해외 주식, ETF, 채권 ETF, 예금으로 구성한 혼합형 가상 포트폴리오
- 매입금액, 평가금액, 평가손익, 종목별 수익률 및 포트폴리오 비중 자동 계산
- 월별 수입·지출·순현금흐름 분석
- 커미션, 일러스트 외주, 굿즈 판매 등 창작 수입과 제작비·재료비 등 창작 지출 분리
- 창작 수입원별 분석 및 프로젝트 진행률 관리
- 거래 내역 영역/수입·지출 필터와 검색
- Matplotlib 기반 한글 차트 생성
- GitHub Actions를 통한 자동 차트 및 대시보드 재생성
- GitHub Pages 배포

## 파일 구조

```text
.github/workflows/build.yml  # 자동 빌드 워크플로우
charts/                      # 자동 생성 차트 이미지
data/sample_data.json        # 시연용 가상 데이터
src/build_dashboard.py       # 계산·차트·HTML 생성 코드
index.html                   # GitHub Pages 시작 페이지
requirements.txt             # Python 패키지
```

## 로컬 실행

```bash
pip install -r requirements.txt
python src/build_dashboard.py
```

한글 차트 글꼴은 실행 환경에 Noto Sans CJK KR, Noto Sans KR, 나눔고딕 또는 맑은 고딕이 설치되어 있으면 자동 선택합니다. GitHub Actions에서는 `fonts-noto-cjk`를 설치합니다.

## 자동화

GitHub Actions는 수동 실행, 데이터/코드 변경 시, 매시간 30분(UTC 기준)에 실행됩니다. 생성된 `index.html`과 `charts/`를 저장소에 반영합니다.
