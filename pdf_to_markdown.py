#!/usr/bin/env python3
import os
import sys
import shutil
import glob
import uuid
import argparse
from unstructured.partition.pdf import partition_pdf

def check_system_dependencies():
    """시스템에 Poppler(pdftoppm) 및 Tesseract OCR이 설치되어 있는지 확인합니다."""
    missing = []
    if not shutil.which("pdftoppm"):
        missing.append("Poppler (pdftoppm이 필요합니다)")
    if not shutil.which("tesseract"):
        missing.append("Tesseract OCR (tesseract가 필요합니다)")
        
    if missing:
        print("=" * 60)
        print("[오류] 필수 시스템 패키지가 누락되었습니다:")
        for item in missing:
            print(f"  - {item}")
        print("\nmacOS에서는 다음 명령어로 설치할 수 있습니다:")
        print("  brew install poppler tesseract tesseract-lang")
        print("=" * 60)
        return False
    return True

def scan_pdf_files():
    """현재 디렉토리에서 PDF 파일 목록을 검색합니다."""
    pdf_files = glob.glob("*.pdf")
    return sorted(pdf_files)

def parse_pdf_to_markdown(pdf_path, output_md_path, image_dir="extracted_images"):
    """PDF 파일을 unstructured 라이브러리를 사용하여 파싱하고 마크다운으로 변환합니다."""
    print(f"\n[1/3] PDF 파일 분석을 시작합니다: '{pdf_path}'")
    print("      (hi_res 전략을 사용하여 레이아웃 분석 및 표/이미지 추출을 수행하므로 시간이 소요될 수 있습니다...)")
    
    # 이미지 추출 디렉토리 생성
    os.makedirs(image_dir, exist_ok=True)
    
    # unstructured partition_pdf 실행
    elements = partition_pdf(
        filename=pdf_path,
        strategy="hi_res",
        languages=["kor", "eng"],  # 한국어와 영어 혼용 OCR
        extract_images_in_pdf=True,
        extract_image_block_output_dir=image_dir,
        infer_table_structure=True,  # 테이블 구조 분석 활성화 (HTML 반환 목적)
    )
    
    print(f"[2/3] 파싱 완료. 총 {len(elements)}개의 문서 요소를 감지했습니다.")
    print("[3/3] 구조화된 Markdown 변환 및 태깅 작업을 시작합니다.")
    
    markdown_lines = []
    markdown_lines.append(f"<!-- PDF 파싱 보고서: {os.path.basename(pdf_path)} -->\n")
    
    for idx, el in enumerate(elements):
        category = el.category
        text = el.text.strip()
        el_id = getattr(el, "id", str(uuid.uuid4())[:8])
        
        # 1. 표(Table) 처리
        if category == "Table":
            html_table = getattr(el.metadata, "text_as_html", None)
            if html_table:
                markdown_lines.append(f"\n<!-- [ELEMENT:TABLE:{el_id}] -->")
                markdown_lines.append(html_table)
                markdown_lines.append("<!-- [ELEMENT_END:TABLE] -->\n")
            else:
                # HTML 구조가 확보되지 않은 경우 텍스트로 폴백
                markdown_lines.append(f"\n```\n{text}\n```\n")
                
        # 2. 이미지 / 차트 처리
        elif category in ["Image", "FigureCaption"]:
            image_path = getattr(el.metadata, "image_path", None)
            if image_path:
                # 마크다운 파일 위치 기준 상대경로화
                markdown_dir = os.path.dirname(os.path.abspath(output_md_path))
                rel_path = os.path.relpath(image_path, start=markdown_dir)
                markdown_lines.append(f"\n<!-- [ELEMENT:IMAGE:{el_id}] -->")
                markdown_lines.append(f"![Image]({rel_path})")
                if text:
                    markdown_lines.append(f"\n*설명(Caption): {text}*")
                markdown_lines.append("<!-- [ELEMENT_END:IMAGE] -->\n")
            else:
                # 이미지 파일 경로가 없지만 객체로 감지된 경우
                markdown_lines.append(f"\n<!-- [ELEMENT:IMAGE_PLACEHOLDER:{el_id}] -->")
                if text:
                    markdown_lines.append(f"\n*이미지 캡션 감지: {text}*")
                markdown_lines.append("<!-- [ELEMENT_END:IMAGE_PLACEHOLDER] -->\n")
                
        # 3. 텍스트 요소 (제목, 헤더, 본문 등) 처리
        elif category == "Title":
            markdown_lines.append(f"\n# {text}\n")
        elif category == "Header":
            markdown_lines.append(f"\n## {text}\n")
        elif category == "ListItem":
            markdown_lines.append(f"- {text}")
        else:
            # NarrativeText, UncategorizedText 등은 일반 본문 단락으로 변환
            if text:
                markdown_lines.append(f"\n{text}\n")

    # 마크다운 파일 저장
    with open(output_md_path, "w", encoding="utf-8") as f:
        f.write("\n".join(markdown_lines))
        
    print(f"\n[성공] Markdown 파일이 생성되었습니다: '{output_md_path}'")
    print(f"       추출된 이미지들은 '{image_dir}' 폴더에 저장되었습니다.\n")

def main():
    parser = argparse.ArgumentParser(description="Unstructured 기반 PDF to Markdown 레이아웃 세그멘테이션 변환기")
    parser.add_argument("--input", help="변환할 PDF 파일명 또는 경로")
    parser.add_argument("--output", help="저장할 마크다운 파일명 (기본값: [입력명].md)")
    args = parser.parse_args()
    
    # 1. 시스템 의존성 자가 진단
    if not check_system_dependencies():
        sys.exit(1)
        
    pdf_path = args.input
    
    # 2. 입력 파일 자동 검사 및 선택 모드
    if not pdf_path:
        pdf_files = scan_pdf_files()
        if not pdf_files:
            print("[알림] 현재 디렉토리에 PDF 파일(*.pdf)이 존재하지 않습니다.")
            print("변환을 원하시는 PDF 파일을 이 폴더('/Users/roor2i/Desktop/사부작')에 업로드하신 후 다시 실행해 주세요.")
            sys.exit(0)
        elif len(pdf_files) == 1:
            pdf_path = pdf_files[0]
            print(f"[알림] 디렉토리 내 유일한 PDF 파일 발견: '{pdf_path}'를 자동으로 로드합니다.")
        else:
            print("\n이 디렉토리에서 여러 개의 PDF 파일이 검색되었습니다:")
            for idx, filename in enumerate(pdf_files):
                print(f"  [{idx + 1}] {filename}")
            try:
                choice = int(input("\n변환할 파일의 번호를 입력하세요: ")) - 1
                if 0 <= choice < len(pdf_files):
                    pdf_path = pdf_files[choice]
                else:
                    print("[오류] 잘못된 선택 번호입니다.")
                    sys.exit(1)
            except ValueError:
                print("[오류] 숫자 번호를 입력해 주세요.")
                sys.exit(1)
                
    if not os.path.exists(pdf_path):
        print(f"[오류] 입력한 PDF 파일이 존재하지 않습니다: '{pdf_path}'")
        sys.exit(1)
        
    output_path = args.output
    if not output_path:
        base_name = os.path.splitext(os.path.basename(pdf_path))[0]
        output_path = f"{base_name}.md"
        
    # 아웃풋 경로의 부모 폴더명을 구하여 이미지 추출 폴더도 자동으로 분리 격리
    output_dir = os.path.dirname(output_path)
    if output_dir:
        image_dir = os.path.join(output_dir, "extracted_images")
    else:
        image_dir = "extracted_images"
        
    parse_pdf_to_markdown(pdf_path, output_path, image_dir=image_dir)

if __name__ == "__main__":
    main()
