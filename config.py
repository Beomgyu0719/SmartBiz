from pathlib import Path

# 프로젝트 기본 경로
BASE_DIR = Path(__file__).resolve().parent

# 매출 데이터 파일 경로
DATA_FILE = BASE_DIR / "data" / "sales.csv"

# CSV 파일 설정
CSV_ENCODINGS = ["utf-8-sig", "cp949"]

# 데이터에 반드시 있어야 하는 열
REQUIRED_COLUMNS = [
    "년",
    "월",
    "업종코드",
    "업종명",
    "매출액"
]

# 화면에 표시할 상위 업종 개수
TOP_CATEGORY_COUNT = 5
