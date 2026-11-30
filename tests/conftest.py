"""
Pytest configuration and shared fixtures for the Chinese-Vietnamese Parallel Corpus E2E Test Suite.
"""

import os
from pathlib import Path
import pytest
import openpyxl


def pytest_addoption(parser):
    """Register custom CLI options for test suite."""
    parser.addoption(
        "--use-example",
        action="store_true",
        default=False,
        help="Run tests against reference example files (example/example.tsv and example/example.xlsx) to validate test harness logic."
    )


def pytest_configure(config):
    """Register custom markers for test suite execution."""
    config.addinivalue_line("markers", "tier1: Tier 1 Feature Coverage tests")
    config.addinivalue_line("markers", "tier2: Tier 2 Boundary & Corner Case tests")
    config.addinivalue_line("markers", "tier3: Tier 3 Cross-Feature & Parity tests")
    config.addinivalue_line("markers", "tier4: Tier 4 Real-World Workload Acceptance tests")


def pytest_collection_modifyitems(config, items):
    """Dynamically assign tier markers to tests based on docstring or location."""
    for item in items:
        doc = (item.obj.__doc__ or "") if hasattr(item, "obj") else ""
        nodeid = item.nodeid
        if "Tier 1" in doc:
            item.add_marker(pytest.mark.tier1)
        elif "Tier 2" in doc:
            item.add_marker(pytest.mark.tier2)
        elif "Tier 3" in doc or "test_parity.py" in nodeid:
            item.add_marker(pytest.mark.tier3)
        elif "Tier 4" in doc or "test_real_world_workload.py" in nodeid or "scenario" in nodeid:
            item.add_marker(pytest.mark.tier4)


@pytest.fixture(scope="session")
def project_root() -> Path:
    """Return the absolute path to the project root directory."""
    return Path("/home/nhankuun2006/Documents/NLP/Project_CV03").resolve()


@pytest.fixture(scope="session")
def target_tsv_path(project_root: Path) -> Path:
    """Return path to target TSV corpus deliverable."""
    return project_root / "viet_dien_u_linh_parallel_corpus.tsv"


@pytest.fixture(scope="session")
def target_xlsx_path(project_root: Path) -> Path:
    """Return path to target XLSX corpus deliverable."""
    return project_root / "viet_dien_u_linh_parallel_corpus.xlsx"


@pytest.fixture(scope="session")
def example_tsv_path(project_root: Path) -> Path:
    """Return path to reference example TSV file."""
    return project_root / "example" / "example.tsv"


@pytest.fixture(scope="session")
def example_xlsx_path(project_root: Path) -> Path:
    """Return path to reference example XLSX file."""
    return project_root / "example" / "example.xlsx"


@pytest.fixture(scope="session")
def chinese_ocr_path(project_root: Path) -> Path:
    """Return path to raw Chinese OCR source text."""
    return project_root / "VN_VietNam_HanVan_TieuThuyet_TapThanh_ChiVer_02_OCR_pages_54_to_145.txt"


@pytest.fixture(scope="session")
def vietnamese_pdf_path(project_root: Path) -> Path:
    """Return path to raw Vietnamese translation source PDF."""
    return project_root / "viet-dien-u-linh-tap-ly-te-xuyen.pdf"


@pytest.fixture(scope="session")
def is_example_mode(request) -> bool:
    """Return True if running with --use-example."""
    return request.config.getoption("--use-example")


@pytest.fixture(scope="session")
def active_tsv_path(is_example_mode: bool, target_tsv_path: Path, example_tsv_path: Path) -> Path:
    """Return the TSV path currently under test."""
    if is_example_mode:
        return example_tsv_path
    return target_tsv_path


@pytest.fixture(scope="session")
def active_xlsx_path(is_example_mode: bool, target_xlsx_path: Path, example_xlsx_path: Path) -> Path:
    """Return the XLSX path currently under test."""
    if is_example_mode:
        return example_xlsx_path
    return target_xlsx_path


@pytest.fixture(scope="session")
def raw_tsv_bytes(active_tsv_path: Path) -> bytes:
    """Read and return raw bytes of active TSV file."""
    assert active_tsv_path.exists(), (
        f"Active TSV file does not exist: {active_tsv_path}. "
        "If testing implementation deliverables, run build_corpus.py first. "
        "If validating test harness logic, pass --use-example."
    )
    return active_tsv_path.read_bytes()


@pytest.fixture(scope="session")
def tsv_lines(raw_tsv_bytes: bytes) -> list[str]:
    """Return text lines from active TSV, decoded with UTF-8 and stripped of line endings."""
    text = raw_tsv_bytes.decode("utf-8")
    # Split into lines preserving content without trailing \r or \n
    lines = [l.rstrip("\r") for l in text.split("\n")]
    # Drop trailing empty line if standard terminating newline was present
    if lines and lines[-1] == "":
        lines.pop()
    return lines


@pytest.fixture(scope="session")
def tsv_pairs(tsv_lines: list[str], is_example_mode: bool) -> list[tuple[str, str]]:
    """Parse active TSV into list of (chinese, vietnamese) pairs."""
    pairs = []
    for idx, line in enumerate(tsv_lines):
        if "\t" in line:
            parts = line.split("\t", 1)
            pairs.append((parts[0], parts[1]))
        elif is_example_mode and idx == 0 and "   " in line:
            # Documented reference defect in example.tsv line 1 (Survey 1)
            parts = line.split("   ", 1)
            pairs.append((parts[0], parts[1]))
        else:
            raise AssertionError(f"TSV line {idx + 1} does not contain tab delimiter: {repr(line[:50])}")
    return pairs


@pytest.fixture(scope="session")
def xlsx_workbook(active_xlsx_path: Path) -> openpyxl.Workbook:
    """Load and return openpyxl Workbook for active XLSX file."""
    assert active_xlsx_path.exists(), (
        f"Active XLSX file does not exist: {active_xlsx_path}. "
        "If testing implementation deliverables, run build_corpus.py first. "
        "If validating test harness logic, pass --use-example."
    )
    return openpyxl.load_workbook(str(active_xlsx_path), data_only=True)


@pytest.fixture(scope="session")
def xlsx_pairs(xlsx_workbook: openpyxl.Workbook) -> list[tuple[str, str]]:
    """Extract list of (chinese, vietnamese) pairs from Sheet1 of XLSX."""
    assert "Sheet1" in xlsx_workbook.sheetnames, (
        f"Worksheet 'Sheet1' not found in XLSX workbook. Available sheets: {xlsx_workbook.sheetnames}"
    )
    ws = xlsx_workbook["Sheet1"]
    pairs = []
    for row_idx in range(2, ws.max_row + 1):
        val_a = ws.cell(row=row_idx, column=1).value
        val_b = ws.cell(row=row_idx, column=2).value
        if val_a is not None or val_b is not None:
            # Both cells must exist for a valid data pair
            val_a_str = "" if val_a is None else str(val_a)
            val_b_str = "" if val_b is None else str(val_b)
            pairs.append((val_a_str, val_b_str))
    return pairs


@pytest.fixture(scope="session")
def chinese_ocr_text(chinese_ocr_path: Path) -> str:
    """Read and return full Chinese OCR source text."""
    assert chinese_ocr_path.exists(), f"Chinese OCR file missing: {chinese_ocr_path}"
    return chinese_ocr_path.read_text(encoding="utf-8")


@pytest.fixture(scope="session")
def thematic_38_units() -> list[dict[str, any]]:
    """Return catalog of all 38 thematic units spanning pages 54 to 145."""
    return [
        {"idx": 1, "title_zh": "嘉應善感靈武大王", "title_vi": "Gia Ứng Thiện Cảm Linh Vũ Đại Vương", "zh_kw": "士名燮", "vi_kw": "Sĩ Nhiếp"},
        {"idx": 2, "title_zh": "士王廟碑文", "title_vi": "Văn bia đền Sĩ Vương (1706)", "zh_kw": "阮侯", "vi_kw": "Nguyễn Hầu"},
        {"idx": 3, "title_zh": "士王祠碑文", "title_vi": "Văn bia Sĩ Vương (1779)", "zh_kw": "阮廷簡", "vi_kw": "Nguyễn Đình Giản"},
        {"idx": 4, "title_zh": "布蓋大王", "title_vi": "Bố Cái Đại Vương", "zh_kw": "布蓋大王", "vi_kw": "Phùng Hưng"},
        {"idx": 5, "title_zh": "趙越王、李南帝", "title_vi": "Triệu Việt Vương, Lý Nam Đế", "zh_kw": "趙越王", "vi_kw": "Triệu Quang Phục"},
        {"idx": 6, "title_zh": "天祖地主社稷帝君", "title_vi": "Thiên Tổ Địa Chủ Xã Tắc Đế Quân", "zh_kw": "天祖地主", "vi_kw": "Xã Tắc"},
        {"idx": 7, "title_zh": "二徵夫人", "title_vi": "Nhị Trưng Phu Nhân", "zh_kw": "二徵夫人", "vi_kw": "Trưng Trắc"},
        {"idx": 8, "title_zh": "協正祐善貞烈真猛夫人", "title_vi": "Hiệp Chính Hựu Thiện Trinh Liệt Chân Mãnh Phu Nhân", "zh_kw": "真猛夫人", "vi_kw": "Mỵ Ê"},
        {"idx": 9, "title_zh": "威明勇烈顯忠佐聖孚佑大王", "title_vi": "Uy Minh Dũng Liệt... Lý Hoảng", "zh_kw": "威明勇烈", "vi_kw": "Lý Hoảng"},
        {"idx": 10, "title_zh": "校尉威猛英烈輔信大王", "title_vi": "Hiệu Úy Uy Mãnh... Lý Ông Trọng", "zh_kw": "李翁仲", "vi_kw": "Lý Ông Trọng"},
        {"idx": 11, "title_zh": "太尉忠輔勇武威勝公", "title_vi": "Thái Úy Trung Phụ... Lý Thường Kiệt", "zh_kw": "李常傑", "vi_kw": "Lý Thường Kiệt"},
        {"idx": 12, "title_zh": "保國鎮靈定邦國都城隍大王", "title_vi": "Bảo Quốc Trấn Linh... Tô Lịch", "zh_kw": "蘇歷", "vi_kw": "Tô Lịch"},
        {"idx": 13, "title_zh": "洪聖匡國忠武佐治大王", "title_vi": "Hồng Thánh Khuông Quốc... Phạm Cự Lạng", "zh_kw": "范巨", "vi_kw": "Phạm Cự Lượng"},
        {"idx": 14, "title_zh": "都統匡國佐聖王", "title_vi": "Đô Thống Khuông Quốc... Lê Phụng Hiểu", "zh_kw": "黎奉曉", "vi_kw": "Lê Phụng Hiểu"},
        {"idx": 15, "title_zh": "太尉忠惠武亮公", "title_vi": "Thái Úy Trung Huệ... Mục Thận", "zh_kw": "穆慎", "vi_kw": "Mục Thận"},
        {"idx": 16, "title_zh": "卻敵善佑助順大王、威敵勇敢顯勝大王", "title_vi": "Trương Hống, Trương Hát", "zh_kw": "張吼", "vi_kw": "Trương Hống"},
        {"idx": 17, "title_zh": "證安明應佑國公", "title_vi": "Chứng An Minh Ứng... Lý Phục Man", "zh_kw": "李復蠻", "vi_kw": "Lý Phục Man"},
        {"idx": 18, "title_zh": "回天忠烈威武助順王", "title_vi": "Hồi Thiên Trung Liệt... Lý Đô Úy", "zh_kw": "李都尉", "vi_kw": "Lý Đô Úy"},
        {"idx": 19, "title_zh": "果毅剛正威惠王", "title_vi": "Quả Nghị Cương Chính... Cao Lỗ", "zh_kw": "高魯", "vi_kw": "Cao Lỗ"},
        {"idx": 20, "title_zh": "應天化育元忠后土地祇元君", "title_vi": "Ứng Thiên Hóa Dục... Hậu Thổ", "zh_kw": "后土地祇", "vi_kw": "Hậu Thổ"},
        {"idx": 21, "title_zh": "盟主靈應昭感保佑大王", "title_vi": "Minh Chủ Linh Ứng... Đồng Cổ", "zh_kw": "銅鼓", "vi_kw": "Đồng Cổ"},
        {"idx": 22, "title_zh": "廣利聖佑威濟孚應大王", "title_vi": "Quảng Lợi Thánh Hựu... Long Đỗ", "zh_kw": "龍肚", "vi_kw": "Long Đỗ"},
        {"idx": 23, "title_zh": "開元威顯隆著忠武大王", "title_vi": "Khai Nguyên Uy Hiển Long Trứ Trung Vũ", "zh_kw": "開元威顯", "vi_kw": "Khai Nguyên"},
        {"idx": 24, "title_zh": "衝天勇烈昭應威信大王", "title_vi": "Xung Thiên Dũng Liệt... Phù Đổng", "zh_kw": "扶董", "vi_kw": "Phù Đổng"},
        {"idx": 25, "title_zh": "傘圓佑聖匡國顯應王", "title_vi": "Tản Viên Hựu Thánh... Sơn Tinh", "zh_kw": "傘圓", "vi_kw": "Tản Viên"},
        {"idx": 26, "title_zh": "開天鎮國忠輔佐翊大王", "title_vi": "Khai Thiên Trấn Quốc... Đằng Châu", "zh_kw": "藤州", "vi_kw": "Đằng Châu"},
        {"idx": 27, "title_zh": "忠翊武輔威顯王", "title_vi": "Trung Dực Vũ Phụ... Bạch Hạc", "zh_kw": "白鶴", "vi_kw": "Bạch Hạc"},
        {"idx": 28, "title_zh": "善護靈應彰武國公", "title_vi": "Thiện Hộ Linh Ứng... Hải Thanh", "zh_kw": "海清", "vi_kw": "Hải Thanh"},
        {"idx": 29, "title_zh": "利濟靈通惠信王", "title_vi": "Lợi Tế Linh Thông... Nam Hải", "zh_kw": "南海", "vi_kw": "Nam Hải"},
        {"idx": 30, "title_zh": "朔天王事迹記", "title_vi": "Bài ký sự tích Sóc Thiên Vương", "zh_kw": "朔天王", "vi_kw": "Sóc Thiên Vương"},
        {"idx": 31, "title_zh": "青山大王", "title_vi": "Thanh Sơn Đại Vương", "zh_kw": "青山大王", "vi_kw": "Thanh Sơn"},
        {"idx": 32, "title_zh": "乾海門祠", "title_vi": "Kiền Hải Môn Từ", "zh_kw": "乾海門", "vi_kw": "Kiền Hải"},
        {"idx": 33, "title_zh": "英烈正氣段將軍", "title_vi": "Anh Liệt Chính Khí Đoàn Tướng Quân", "zh_kw": "段尚", "vi_kw": "Đoàn Thượng"},
        {"idx": 34, "title_zh": "清錦廟靈神", "title_vi": "Linh Thần Miếu Thanh Cẩm", "zh_kw": "清錦廟", "vi_kw": "Thanh Cẩm"},
        {"idx": 35, "title_zh": "陳朝興道大王", "title_vi": "Trần Triều Hưng Đạo Đại Vương", "zh_kw": "興道大王", "vi_kw": "Hưng Đạo"},
        {"idx": 36, "title_zh": "徐道行大聖事迹實錄", "title_vi": "Chép rõ sự tích Từ Đạo Hạnh", "zh_kw": "徐道行", "vi_kw": "Từ Đạo Hạnh"},
        {"idx": 37, "title_zh": "靈彰靈應大王自然芳容公主", "title_vi": "Linh Chương Linh Ứng... Triệu Xương", "zh_kw": "趙昌", "vi_kw": "Triệu Xương"},
        {"idx": 38, "title_zh": "重補越甸幽靈集全編跋", "title_vi": "Bài bạt tùng bổ... Ngô Giáp Đậu", "zh_kw": "吳甲豆", "vi_kw": "Ngô Giáp Đậu"},
    ]
