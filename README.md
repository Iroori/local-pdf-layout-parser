# Unstructured 기반 PDF to Markdown 변환기 (레이아웃 분리 검증용)

이 도구는 PDF 내부의 **일반 텍스트, 표(HTML), 이미지 및 차트**를 원본의 레이아웃 구조를 최대한 훼손하지 않고 정확히 분할(Segmentation)하여 마크다운 형태로 변환하는 로컬 Python 유틸리티입니다.

본 도구는 **LLM Agent 및 RAG 파이프라인에서 복잡한 PDF 데이터를 수집하기 전 레이아웃 분류 품질을 사전 검증**하기 위해 최적화되었습니다.

---

## 1. 시스템 요구사항 및 설치 (Mac OS)

이 도구는 로컬에서 고해상도 시각 레이아웃 파싱(`hi_res` 전략) 및 한국어/영어 OCR을 직접 구동하므로, 컴퓨터에 반드시 다음 시스템 유틸리티가 설치되어 있어야 합니다.

터미널을 열고 다음 Homebrew 명령어를 실행하여 설치해 주세요:

```bash
# PDF 렌더러(Poppler) 및 OCR 엔진(Tesseract), 한글 언어팩 설치
brew install poppler tesseract tesseract-lang
```

---

## 2. 파이썬 로컬 실행 환경 구축

의존성 충돌을 방지하기 위해 가상환경(`venv`)을 생성하여 실행할 것을 적극 권장합니다.

```bash
# 1. '/Users/roor2i/Desktop/사부작' 디렉토리로 이동 후 가상환경 생성
python3 -m venv venv

# 2. 가상환경 활성화 (macOS/Linux)
source venv/bin/activate

# 3. 필수 패키지 설치
pip install --upgrade pip
pip install -r requirements.txt
```

---

## 3. 실행 방법

### 기본 모드 (대화형 실행)
변환을 원하는 PDF 파일을 이 디렉토리(`.pdf`)에 자유롭게 업로드(배치)합니다. 그 후 아래 명령어를 입력하면 폴더 내의 PDF 파일을 자동으로 검색하여 작동합니다:

```bash
python3 pdf_to_markdown.py
```
*   폴더에 PDF가 1개인 경우: 자동으로 파싱이 시작됩니다.
*   폴더에 PDF가 여러 개인 경우: 터미널에서 번호를 입력하여 선택할 수 있습니다.

### 파일 직접 지정 모드
특정 경로의 파일명을 아규먼트로 지정하여 실행할 수도 있습니다:

```bash
python3 pdf_to_markdown.py --input "이름.pdf" --output "출력명.md"
```

---

## 4. 결과물 특징 및 구조 분석

변환이 성공하면 다음과 같은 구조로 최종 파일이 분리 저장됩니다:

```text
사부작/
├── pdf_to_markdown.py
├── requirements.txt
├── README.md
├── [입력명].pdf
├── [입력명].md               <- 변환된 최종 마크다운 파일
└── extracted_images/          <- PDF에서 시각적으로 자동 격리 및 크롭된 이미지들
    ├── figure-1-1.png
    ├── figure-2-1.png
    └── ...
```

### 변환 마킹 상세
*   **표(Table)**: 원본 PDF 표의 깨짐을 최소화하기 위해, 아래와 같은 구조화된 주석 마킹 사이에 **정형 HTML `<table>` 레이아웃**이 그대로 담깁니다.
    ```html
    <!-- [ELEMENT:TABLE:b8f107ac] -->
    <table>
      <thead>...</thead>
      <tbody>...</tbody>
    </table>
    <!-- [ELEMENT_END:TABLE] -->
    ```
*   **이미지/차트(Image/Chart)**: 문서에서 단독 분리된 이미지나 차트 영역은 크롭되어 `extracted_images/` 폴더에 고유 파일로 저장되며, 마크다운 본문에는 다음과 같이 매핑됩니다.
    ```markdown
    <!-- [ELEMENT:IMAGE:c2b304de] -->
    ![Image](extracted_images/figure-1-1.png)
    *설명(Caption): 차트 1. 분기별 매출 성장 추이*
    <!-- [ELEMENT_END:IMAGE] -->
    ```
*   **텍스트(Text) 및 제목**: 레이아웃 엔진이 2단 구조 문서를 위에서 아래가 아닌 좌측 다단 $\rightarrow$ 우측 다단 순서로 시각 추적하여 올바른 순서의 마크다운 헤더(`#`, `##`) 및 단락 본문으로 저장해 줍니다.
