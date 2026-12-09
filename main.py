import csv
from collections import defaultdict

from config import DATA_FILE, CSV_ENCODING, REQUIRED_COLUMNS, TOP_CATEGORY_COUNT

RESULT_DIR = DATA_FILE.parent.parent / "results"


def load_sales_data():
    """CSV 파일을 읽고 매출 데이터를 반환합니다."""

    if not DATA_FILE.exists():
        raise FileNotFoundError(f"데이터 파일을 찾을 수 없습니다: {DATA_FILE}")

    rows = None

    for encoding in [CSV_ENCODING, "cp949"]:
        try:
            with open(DATA_FILE, "r", encoding=encoding, newline="") as file:
                reader = csv.DictReader(file)

                if not reader.fieldnames:
                    raise ValueError("CSV 파일에 열 이름이 없습니다.")

                missing = [
                    column for column in REQUIRED_COLUMNS
                    if column not in reader.fieldnames
                ]

                if missing:
                    raise ValueError(f"필수 열이 없습니다: {missing}")

                rows = list(reader)
                break

        except UnicodeDecodeError:
            continue

    if rows is None:
        raise ValueError("CSV 파일의 인코딩을 확인할 수 없습니다.")

    sales_data = []

    for row in rows:
        try:
            if None in row:
                continue
            year = int(row["년"])
            month = int(row["월"])
            sales = int(row["매출액"].replace(",", "").strip())
            category = row["업종명"].strip()

            if not 1 <= month <= 12 or not category:
                continue

            sales_data.append({
                "년": year,
                "월": month,
                "업종명": category,
                "매출액": sales
            })

        except (ValueError, AttributeError):
            continue

    if not sales_data:
        raise ValueError("분석할 수 있는 매출 데이터가 없습니다.")

    return sales_data


def analyze_sales(data):
    """전체 매출과 업종별 매출을 분석합니다."""

    total_sales = sum(row["매출액"] for row in data)
    category_sales = defaultdict(int)

    for row in data:
        category_sales[row["업종명"]] += row["매출액"]

    top_categories = sorted(
        category_sales.items(),
        key=lambda item: item[1],
        reverse=True
    )[:TOP_CATEGORY_COUNT]

    return total_sales, top_categories


def search_category(data, keyword):
    """검색어가 포함된 업종의 매출을 검색합니다."""

    keyword = keyword.strip()

    if not keyword:
        raise ValueError("검색어를 입력해 주세요.")

    matched = [
        row for row in data
        if keyword.lower() in row["업종명"].lower()
    ]

    if not matched:
        return []

    category_sales = defaultdict(int)
    monthly_sales = defaultdict(int)

    for row in matched:
        category_sales[row["업종명"]] += row["매출액"]
        month_key = (row["년"], row["월"])
        monthly_sales[month_key] += row["매출액"]

    return category_sales, monthly_sales


def compare_monthly_sales(monthly_sales):
    """월별 매출과 전월 대비 증감액 및 증감률을 계산합니다."""

    months = sorted(monthly_sales.items())
    results = []

    for index, (current_month, current_sales) in enumerate(months):
        if index == 0:
            results.append((current_month, current_sales, None, None))
            continue

        previous_month, previous_sales = months[index - 1]

        is_consecutive = (
            (current_month[0] - previous_month[0]) * 12
            + current_month[1] - previous_month[1]
        ) == 1

        if not is_consecutive:
            results.append((current_month, current_sales, None, None))
            continue

        change = current_sales - previous_sales

        if previous_sales == 0:
            rate = None
        else:
            rate = change / previous_sales * 100

        results.append((current_month, current_sales, change, rate))

    return results


def export_results(category_sales, comparisons):
    """업종별 및 월별 분석 결과를 CSV 파일로 저장합니다."""

    RESULT_DIR.mkdir(parents=True, exist_ok=True)

    category_file = RESULT_DIR / "category_results.csv"
    monthly_file = RESULT_DIR / "monthly_results.csv"

    with open(category_file, "w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["업종명", "총매출액"])

        for category, sales in sorted(
            category_sales.items(),
            key=lambda item: item[1],
            reverse=True
        ):
            writer.writerow([category, sales])

    with open(monthly_file, "w", encoding="utf-8-sig", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(["년", "월", "매출액", "증감액", "증감률(%)"])

        for month, sales, change, rate in comparisons:
            writer.writerow([
                month[0],
                month[1],
                sales,
                change if change is not None else "",
                round(rate, 2) if rate is not None else ""
            ])

    return category_file, monthly_file


def main():
    """SmartBiz 프로그램을 실행합니다."""

    print("=" * 45)
    print("          SmartBiz 매출 분석 프로그램")
    print("=" * 45)

    try:
        data = load_sales_data()
        total_sales, top_categories = analyze_sales(data)

        print(f"\n분석 데이터 건수: {len(data):,}건")
        print(f"전체 매출액: {total_sales:,}원")

        print("\n[업종별 매출 TOP 5]")

        for rank, (category, sales) in enumerate(top_categories, start=1):
            print(f"{rank}위. {category}: {sales:,}원")

        print("\n[업종 검색]")
        keyword = input("검색할 업종명을 입력하세요: ")

        result = search_category(data, keyword)

        if not result:
            print("검색 결과가 없습니다.")
            return

        category_sales, monthly_sales = result

        print("\n[검색 결과]")
        for category, sales in sorted(
            category_sales.items(),
            key=lambda item: item[1],
            reverse=True
        ):
            print(f"{category}: {sales:,}원")

        comparisons = compare_monthly_sales(monthly_sales)

        print("\n[월별 매출 및 전월 대비]")

        for month, sales, change, rate in comparisons:
            label = f"{month[0]}년 {month[1]}월"
            print(f"{label}: {sales:,}원")

            if change is None:
                print("  증감 비교: 비교 기준 없음")
            else:
                print(f"  증감액: {change:+,}원")
                print(f"  증감률: {rate:+.2f}%")

        category_file, monthly_file = export_results(
            category_sales, comparisons
        )

        print("\n[CSV 저장 완료]")
        print(f"업종별 결과: {category_file}")
        print(f"월별 결과: {monthly_file}")

        print("\n분석이 완료되었습니다!")

    except (FileNotFoundError, ValueError, OSError) as error:
        print(f"\n오류: {error}")


if __name__ == "__main__":
    main()

