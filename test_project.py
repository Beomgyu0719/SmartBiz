import csv

import pytest

import main


def test_analyze_sales():
    """전체 매출과 업종별 매출을 계산하는지 검사합니다."""

    data = [
        {"년": 2021, "월": 1, "업종명": "음식점", "매출액": 1000},
        {"년": 2021, "월": 1, "업종명": "음식점", "매출액": 2000},
        {"년": 2021, "월": 1, "업종명": "편의점", "매출액": 3000},
    ]

    total, top_categories = main.analyze_sales(data)

    assert total == 6000
    assert top_categories[0] == ("음식점", 3000)
    assert top_categories[1] == ("편의점", 3000)


def test_search_category():
    """검색어에 맞는 업종을 찾는지 검사합니다."""

    data = [
        {"년": 2021, "월": 1, "업종명": "일반음식점", "매출액": 1000},
        {"년": 2021, "월": 2, "업종명": "일반음식점", "매출액": 2000},
        {"년": 2021, "월": 1, "업종명": "편의점", "매출액": 3000},
    ]

    category_sales, monthly_sales = main.search_category(data, "음식점")

    assert category_sales["일반음식점"] == 3000
    assert monthly_sales[(2021, 1)] == 1000
    assert monthly_sales[(2021, 2)] == 2000


def test_search_category_empty_keyword():
    """검색어가 비어 있으면 오류가 발생하는지 검사합니다."""

    with pytest.raises(ValueError):
        main.search_category([], "   ")


def test_search_category_no_result():
    """검색 결과가 없으면 빈 목록을 반환하는지 검사합니다."""

    data = [
        {"년": 2021, "월": 1, "업종명": "편의점", "매출액": 1000},
    ]

    assert main.search_category(data, "서점") == []


def test_compare_monthly_sales():
    """월별 증감액과 증감률을 계산하는지 검사합니다."""

    monthly_sales = {
        (2021, 1): 1000,
        (2021, 2): 1500,
        (2021, 3): 1200,
    }

    results = main.compare_monthly_sales(monthly_sales)

    assert results[0] == ((2021, 1), 1000, None, None)
    assert results[1] == ((2021, 2), 1500, 500, 50.0)
    assert results[2] == ((2021, 3), 1200, -300, -20.0)


def test_compare_monthly_sales_year_change():
    """12월에서 다음 해 1월로 넘어갈 때도 비교하는지 검사합니다."""

    monthly_sales = {
        (2020, 12): 1000,
        (2021, 1): 1200,
    }

    results = main.compare_monthly_sales(monthly_sales)

    assert results[1] == ((2021, 1), 1200, 200, 20.0)


def test_export_results(tmp_path, monkeypatch):
    """분석 결과가 CSV 파일로 저장되는지 검사합니다."""

    monkeypatch.setattr(main, "RESULT_DIR", tmp_path)

    category_sales = {"음식점": 3000, "편의점": 2000}
    comparisons = [
        ((2021, 1), 1000, None, None),
        ((2021, 2), 1500, 500, 50.0),
    ]

    category_file, monthly_file = main.export_results(
        category_sales, comparisons
    )

    assert category_file.exists()
    assert monthly_file.exists()

    with open(category_file, encoding="utf-8-sig") as file:
        rows = list(csv.reader(file))

    assert rows[0] == ["업종명", "총매출액"]
    assert rows[1] == ["음식점", "3000"]

    with open(monthly_file, encoding="utf-8-sig") as file:
        rows = list(csv.reader(file))

    assert rows[0] == ["년", "월", "매출액", "증감액", "증감률(%)"]
    assert rows[2] == ["2021", "2", "1500", "500", "50.0"]


def test_compare_monthly_sales_previous_zero():
    """이전 달 매출이 0원이면 증감액은 계산하고 증감률은 생략하는지 검사합니다."""

    monthly_sales = {
        (2021, 1): 0,
        (2021, 2): 1000,
    }

    results = main.compare_monthly_sales(monthly_sales)

    assert results[0] == ((2021, 1), 0, None, None)
    assert results[1] == ((2021, 2), 1000, 1000, None)

def test_load_sales_data_skips_empty_values(tmp_path, monkeypatch):
    """필수 값이 비어 있는 행을 건너뛰는지 검사합니다."""

    csv_file = tmp_path / "sales.csv"

    csv_file.write_text(
        "년,월,업종코드,업종명,매출액\n"
        "2021,1,1101,음식점,1000\n"
        "2021,2,1101,음식점,\n",
        encoding="utf-8-sig"
    )

    monkeypatch.setattr(main, "DATA_FILE", csv_file)

    data = main.load_sales_data()

    assert len(data) == 1
    assert data[0]["매출액"] == 1000

def test_search_category_with_spaces():
    """검색어 앞뒤 공백을 제거하고 검색하는지 검사합니다."""
    data = [
        {"년": 2021, "월": 1, "업종명": "음식점", "매출액": 1000},
    ]

    result = main.search_category(data, " 음식점 ")

    assert result[0]["음식점"] == 1000
