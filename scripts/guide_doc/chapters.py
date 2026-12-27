"""Nội dung chữ, sơ đồ luồng Mermaid, danh sách kịch bản chụp ảnh, quy tắc nghiệp vụ và phụ lục của tài liệu HDSD Cá Về.

Mọi quy tắc nghiệp vụ trích đúng mã và ý từ ``doc/business-process-spec.md``, ``doc/decisions.md``, ``AGENTS.md`` (bất biến),
các hồ sơ tính năng đã duyệt trong ``doc/features/`` (kèm đường dẫn nguồn ngắn ngay sau câu quy tắc) và ``doc/thuat-ngu-va-trang-thai.md``.
Không chứa dữ liệu cá nhân thật, không chứa URL môi trường thật hay khoá bí mật.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class RuleItem:
    """Một quy tắc nghiệp vụ trong hộp 'Quy tắc cần nhớ'."""

    code: str
    summary: str


@dataclass(frozen=True)
class SectionSpec:
    """Một tiểu mục thao tác gắn với kịch bản chụp ảnh trong ``scripts/guide_video/sessions/``."""

    number: str
    title: str
    who: str
    when: str
    description: str
    session_name: str | None = None
    steps_attr: str = "steps"
    notes: tuple[str, ...] = field(default_factory=tuple)


@dataclass(frozen=True)
class ReferenceTable:
    """Bảng dữ liệu tham chiếu ở Chương 0 hoặc Chương 7 (Phụ lục)."""

    title: str
    note: str
    headers: tuple[str, ...]
    rows: tuple[tuple[str, ...], ...]


@dataclass(frozen=True)
class FaqFigure:
    """Ảnh minh hoạ màn hình trong câu trả lời Câu hỏi thường gặp (đường dẫn tương đối trong ``img/``)."""

    rel_image: str
    alt: str
    caption: str


@dataclass(frozen=True)
class FaqItem:
    """Một câu hỏi thường gặp trong Phụ lục (mục 7.3), chia theo nhóm chủ đề và ghi rõ nguồn đối chiếu (HD-3)."""

    question: str
    answer: str
    group: str = ""
    checklist: tuple[str, ...] = field(default_factory=tuple)
    example: str = ""
    source: str = ""
    figures: tuple[FaqFigure, ...] = field(default_factory=tuple)


FAQ_GROUPS: tuple[str, ...] = (
    "Mặt hàng và hiện trên web",
    "Giá, khuyến mãi, Hot deal, mã giảm giá",
    "Đơn và thanh toán",
    "Gọi xác nhận và giao hàng",
    "Kho, lô, kiểm kê, hàng hoàn",
    "Nhân sự, đăng nhập, phân quyền",
    "Cài app và tài liệu",
)


@dataclass(frozen=True)
class ChapterSpec:
    """Cấu trúc đầy đủ của một chương trong tài liệu HDSD Cá Về."""

    index: int
    code: str
    aliases: tuple[str, ...]
    title: str
    who: str
    when: str
    overview: str
    mermaid: str
    sections: tuple[SectionSpec, ...] = field(default_factory=tuple)
    rules: tuple[RuleItem, ...] = field(default_factory=tuple)
    tables: tuple[ReferenceTable, ...] = field(default_factory=tuple)
    faqs: tuple[FaqItem, ...] = field(default_factory=tuple)


MASTER_FLOWCHART = """flowchart TD
  A["1. Cài đặt nhân sự, nhóm hàng, món, giá và nội dung"] --> B["2. Mua hải sản tại cảng, lập phiếu nhập lô"]
  B --> C["3. Quản lý kho theo lô, mở bán lên Shop"]
  C --> D["4. Khách chọn món, đặt đơn và quét mã QR"]
  D --> E{"Đủ tiền đúng hạn?"}
  E -- "Quá hạn, chưa có tiền" --> F["Tự huỷ đơn, nhả hàng về kho"]
  E -- "Chuyển thiếu" --> F2["Giữ đơn và hàng chờ xử lý bù hoặc hoàn"]
  F2 -- "Khách bù đủ" --> G["5. Gọi xác nhận, soạn lô, in tem và giao"]
  F2 -- "Huỷ đơn thiếu" --> J["6. Duyệt hàng hoàn, Chủ hoàn tiền"]
  E -- "Đủ tiền" --> G
  G --> H{"Giao thành công?"}
  H -- "Đã giao" --> I["Đơn hoàn tất"]
  H -- "Thất bại / Huỷ" --> J
  I --> K["Chủ chốt lô đã hết, xem báo cáo lãi lỗ"]
  J --> K
"""


CHAPTERS: tuple[ChapterSpec, ...] = (
    # =========================================================================
    # CHƯƠNG 0 — TỔNG QUAN VÀ VAI TRÒ
    # =========================================================================
    ChapterSpec(
        index=0,
        code="ch0",
        aliases=("0", "ch0", "overview", "0-overview"),
        title="Tổng quan và vai trò",
        who="Chủ vựa, Quản lý, Nhân viên kho, Nhân viên gọi xác nhận, Nhân viên giao hàng",
        when="Đọc đầu tiên khi nhận tài khoản làm việc hoặc khi cần tra ranh giới trách nhiệm giữa các bộ phận",
        overview=(
            "Cá Về vận hành theo mô hình mua hải sản trực tiếp theo từng lô tại cảng, quản lý tồn kho và giá vốn "
            "theo đúng lô nhập trên trang quản lý nội bộ (ERP), đồng thời mở bán trực tuyến cho khách lẻ trên cửa "
            "hàng trực tuyến (Shop). Hệ thống phân quyền ba tầng với năm nhóm vai trò cộng dồn để mỗi người chỉ thấy "
            "đúng việc và đúng phạm vi dữ liệu cần thiết: Quản lý được uỷ các việc không để khách phải chờ, còn Chủ "
            "vựa giữ các quyết định làm tiền rời tài khoản hoặc làm thay đổi con số giá vốn, lãi lỗ."
        ),
        mermaid="""flowchart TD
  A["Chủ vựa cấp tài khoản và gán nhóm vai trò"] --> B["Nhân viên đăng nhập trang quản lý nội bộ"]
  B --> C{"Thuộc nhóm quyền nào?"}
  C -- "Chủ vựa" --> D["Toàn quyền vận hành, xem giá vốn, lãi lỗ và xác nhận hoàn tiền"]
  C -- "Quản lý" --> E["Điều phối đơn, mở bán lô, duyệt kiểm kê, duyệt hàng hoàn, lập phiếu hoàn"]
  C -- "Nhân viên kho" --> F["Nhập lô tại cảng, soạn hàng theo lô hạn sớm, đếm kiểm kê"]
  C -- "Nhân viên gọi xác nhận" --> G["Gọi xác nhận đơn mới thanh toán, ghi chú giao hàng"]
  C -- "Nhân viên giao hàng" --> H["Chỉ thấy phiếu giao của mình trên điện thoại, báo giao xong hoặc thất bại"]
""",
        tables=(
            ReferenceTable(
                title="Hai bề mặt phần mềm của Cá Về",
                note="Shop mở công khai cho khách mua lẻ trên điện thoại và máy tính; trang quản lý ERP dành riêng cho nhân sự nội bộ có tài khoản.",
                headers=("Bề mặt", "Người dùng", "Thiết bị chính", "Nguyên tắc bảo mật cốt lõi"),
                rows=(
                    (
                        "Cửa hàng Cá Về (Shop)",
                        "Khách mua lẻ (không cần tạo tài khoản)",
                        "Điện thoại (390 px) và máy tính",
                        "Chỉ hiện 3 mức tồn (Còn hàng, Sắp hết, Hết hàng); tuyệt đối không có giá vốn, mã lô, số kg tồn; trang đơn công khai ẩn thông tin người nhận.",
                    ),
                    (
                        "Cá Về Quản lý (ERP)",
                        "Chủ, Quản lý, Nhân viên kho, Gọi xác nhận, Giao hàng",
                        "Máy tính (1440 px) và điện thoại ngoài hiện trường",
                        "Đăng nhập bằng tài khoản nội bộ (mỗi lúc giữ 1 phiên); lọc menu, thao tác và phạm vi dòng/cột theo đúng nhóm quyền được gán.",
                    ),
                ),
            ),
            ReferenceTable(
                title="Năm nhóm vai trò nội bộ (cộng dồn quyền)",
                note="Một nhân sự kiêm nhiệm nhiều việc được gán đồng thời nhiều nhóm; quyền thực tế là hợp của các nhóm.",
                headers=("Nhóm vai trò", "Người đảm nhận", "Công việc chính hằng ngày", "Giới hạn bảo mật"),
                rows=(
                    (
                        "Chủ",
                        "Chủ vựa (anh Lộc)",
                        "Toàn quyền danh mục, đặt giá, khuyến mãi, chi phí mua, chốt lô, xác nhận tiền lệch, xác nhận hoàn tiền, xem báo cáo lãi lỗ, quản lý nhân sự.",
                        "Giữ độc quyền xem giá vốn, báo cáo lãi lỗ, xác nhận thanh toán tay và xác nhận tiền hoàn rời tài khoản.",
                    ),
                    (
                        "Quản lý",
                        "Người được Chủ uỷ quyền khi vắng mặt",
                        "Xem Tổng quan, nhập lô, mở bán lô, duyệt kiểm kê, duyệt hàng hoàn, phân người giao, quyết định đơn không nghe máy, huỷ đơn đã trả tiền, lập phiếu hoàn.",
                        "Mặc định không thấy giá mua, giá vốn, báo cáo lãi lỗ; không xác nhận hoàn tiền rời túi.",
                    ),
                    (
                        "Nhân viên kho",
                        "Thủ kho, người cân hàng tại cảng",
                        "Ghi nhận phiếu nhập lô tại cảng, xem tồn theo lô FEFO, soạn hàng theo lô đã chốt trên phiếu, in tem, đếm và gửi phiếu kiểm kê.",
                        "Không tự duyệt phiếu kiểm kê do mình đếm; chỉ sửa phiếu nhập của mình tạo trong ngày; không thấy giá bán/giá vốn của phiếu người khác.",
                    ),
                    (
                        "Nhân viên gọi xác nhận",
                        "Trực tổng đài xác nhận đơn",
                        "Gọi khách theo kịch bản chuẩn ngay khi đơn thanh toán đủ, ghi kết quả xác nhận hoặc hẹn gọi lại, thông báo khi đơn huỷ.",
                        "Không mở được danh bạ khách hàng chung; chỉ thấy thông tin khách của đơn đang trong hàng chờ gọi.",
                    ),
                    (
                        "Nhân viên giao",
                        "Người chạy xe giao hàng tận nhà",
                        "Mở màn Việc giao của tôi trên điện thoại, xác nhận nhận thùng hàng lên xe, gọi khách khi đang giao, bấm Đã giao xong hoặc Báo giao thất bại.",
                        "Chỉ thấy phiếu giao gán cho mình; số điện thoại khách ẩn khi chờ lấy và tự ẩn lại sau khi hoàn tất quá 7 ngày.",
                    ),
                ),
            ),
        ),
        rules=(
            RuleItem("BR-PQ-08", "Mọi quyền được cấp thông qua 5 nhóm vai trò chuẩn, không gán quyền lẻ tẻ trực tiếp lên từng cá nhân trừ trường hợp đặc biệt có ghi chú lý do."),
            RuleItem("BR-PQ-09", "Một nhân viên có thể thuộc nhiều nhóm cùng lúc (ví dụ vừa Nhân viên kho vừa Nhân viên giao); quyền được hưởng là tổng hợp quyền của các nhóm đó."),
            RuleItem("BR-PQ-10", "Chứng từ nghiệp vụ (đơn hàng, hoá đơn, phiếu nhập, phiếu giao, kiểm kê, hoàn tiền, kỳ khuyến mãi, mã giảm giá) không bao giờ xoá — chỉ chuyển sang trạng thái huỷ hoặc tắt để giữ trọn lịch sử sổ sách."),
            RuleItem("BR-PQ-11", "Không nhân viên nào tạo tay được Đơn hàng hay Hoá đơn bán; chúng chỉ do Hệ thống tự sinh khi khách đặt trên Shop và khi xác nhận thanh toán."),
            RuleItem("BR-PQ-04", "Mọi thao tác duyệt, mở bán, chốt lô, huỷ đơn, đổi nhóm hàng, đặt khuyến mãi đều tự động ghi Nhật ký hoạt động (ai làm, lúc nào, giá trị trước và sau)."),
            RuleItem("BR-PQ-06", "Nhật ký hoạt động chỉ được phép ghi nối thêm, không ai sửa hay xoá được kể cả Chủ vựa."),
            RuleItem("BR-PQ-12", "Kiểm soát phạm vi dòng và cột dữ liệu bắt buộc nằm ở tầng truy vấn và bộ tuần tự hoá (queryset và serializer) trên máy chủ; ẩn nút trên giao diện không phải là phân quyền."),
        ),
    ),
    # =========================================================================
    # CHƯƠNG 1 — CÀI ĐẶT BAN ĐẦU
    # =========================================================================
    ChapterSpec(
        index=1,
        code="ch1",
        aliases=("1", "ch1", "setup", "1-setup"),
        title="Cài đặt ban đầu",
        who="Chủ vựa thiết lập toàn bộ nhân sự, nhóm hàng, món bán, giá, mã giảm giá và nội dung; mọi nhân viên tự đăng nhập, đổi mật khẩu và cài ứng dụng ERP",
        when="Làm lần đầu trước khi mở bán chính thức, và cập nhật mỗi khi tuyển/cho nghỉ nhân sự, thêm món mới, đổi giá niêm yết hoặc chạy đợt mã giảm giá",
        overview=(
            "Chương này hướng dẫn trọn bộ bước chuẩn bị hệ thống trước khi nhập hàng và mở bán: đăng nhập trang "
            "quản lý nội bộ, làm quen bảng Tổng quan, tạo tài khoản nhân viên và kiểm soát ma trận phân quyền, "
            "dựng cây nhóm hàng hai cấp hiển thị trên Shop, khai báo mặt hàng kèm ảnh chụp và giá bán niêm yết, "
            "tạo mã giảm giá công khai, biên tập các trang chính sách/banner/Góc bếp trong CMS và cài biểu tượng "
            "ứng dụng Cá Về Quản lý ra màn hình thiết bị."
        ),
        mermaid="""flowchart TD
  A["Đăng nhập ERP và đổi mật khẩu lần đầu"] --> B["Chủ tạo tài khoản nhân viên, gán nhóm quyền"]
  B --> C["Dựng cây nhóm hàng 2 cấp và câu mô tả mục"]
  C --> D["Khai báo mặt hàng, tải ảnh thật và đặt giá niêm yết"]
  D --> E{"Có chạy mã giảm giá?"}
  E -- "Có" --> F["Tạo mã giảm giá công khai, đặt trần giảm và số lượt"]
  E -- "Chưa cần" --> G["Soát trang chính sách bắt buộc, banner và bài Góc bếp"]
  F --> G
  G --> H["Cài ứng dụng Cá Về Quản lý lên máy tính và điện thoại"]
""",
        sections=(
            SectionSpec(
                number="1.1",
                title="Đăng nhập, menu theo vai trò, màn Tổng quan và Tài khoản của tôi",
                who="Mọi nhân viên nội bộ",
                when="Mỗi đầu ca làm việc, khi nhận tài khoản mới cần đổi mật khẩu, hoặc cuối ca đăng xuất khỏi máy dùng chung",
                description="Sau khi đăng nhập, hệ thống mở thẳng trang chính theo vai trò, lọc gọn menu bên trái, cho phép tìm nhanh màn hình và quản lý mật khẩu cá nhân.",
                session_name="e1_login_overview",
            ),
            SectionSpec(
                number="1.2",
                title="Quản lý nhân sự, gán nhiều nhóm quyền, chỉnh phạm vi dữ liệu và cho nghỉ việc",
                who="Chủ vựa",
                when="Khi nhận nhân viên mới, phân công kiêm nhiệm thêm việc, điều chỉnh phạm vi xem dữ liệu của nhóm hoặc khoá tài khoản người nghỉ việc",
                description="Tạo tài khoản kèm mật khẩu tạm bắt đổi lần đầu, gán cộng dồn nhiều nhóm vai trò, kiểm tra các cột quyền khoá riêng cho Chủ và khoá tài khoản người nghỉ mà không mất tên trên chứng từ cũ.",
                session_name="e11_staff_permissions",
            ),
            SectionSpec(
                number="1.3",
                title="Dựng cây nhóm hàng hai cấp, sắp thứ tự hiển thị và viết câu mô tả mục",
                who="Chủ vựa",
                when="Khi tổ chức danh mục cửa hàng (Tươi sống › Combo, Cá, Hải sản; Cấp đông; Ngâm tương) hoặc thêm nhóm món mới",
                description="Tạo nhóm cấp 1 kèm thứ tự và câu mô tả ngắn dưới tiêu đề Shop, thêm nhóm con cấp 2 và xếp lại nhóm cũ vào dưới nhóm cha mà vẫn giữ nguyên đường dẫn cũ.",
                session_name="e4b_category_tree",
            ),
            SectionSpec(
                number="1.4",
                title="Mặt hàng, tải ảnh chụp thực tế, đặt giá niêm yết, ưu đãi tự động và nhập xuất Excel",
                who="Chủ vựa (Quản lý và Nhân viên kho chỉ tra cứu trong phạm vi quyền)",
                when="Khi thêm món mới, chụp ảnh hải sản, điều chỉnh giá bán lẻ theo giá cảng hoặc cập nhật hàng loạt qua file Excel",
                description="Cập nhật mô tả/quy cách/bảo quản trên trang món, tải ảnh (gắn nhãn nếu dùng ảnh minh hoạ), ghi lịch sử giá bán mới theo ngày hiệu lực, tạo ưu đãi một tầng và kiểm tra trước khi nhập từ Excel.",
                session_name="e4_catalog_prices",
            ),
            SectionSpec(
                number="1.5",
                title="Tạo mã giảm giá công khai, đối chiếu lượt dùng và tắt mã trước hạn",
                who="Chủ vựa (hoặc Quản lý khi được Chủ uỷ quyền trên ma trận phân quyền)",
                when="Khi mở đợt khuyến mãi nhập mã tại giỏ hàng hoặc cần khoá mã sớm khi hết ngân sách",
                description="Thiết lập mã giảm theo phần trăm (trần tối đa 50%, bắt buộc có mức giảm tối đa bằng tiền) hoặc giảm số tiền cố định, kiểm tra các đơn đã dùng mã (ẩn thông tin khách) và tắt mã có ghi lý do.",
                session_name="e5_vouchers",
            ),
            SectionSpec(
                number="1.6",
                title="Quản trị câu chữ Shop (CMS): trang chính sách bắt buộc, banner trang chủ và Góc bếp",
                who="Chủ vựa, Quản lý (người có quyền đăng bài nội dung)",
                when="Trước khi mở bán chính thức và mỗi khi cập nhật câu chữ khẩu hiệu trang chủ, điều khoản chính sách hoặc đăng bài hướng dẫn rã đông, nấu ăn",
                description="Quản lý tập trung toàn bộ trang pháp lý bắt buộc ở chân trang, chỉnh sửa banner trang chủ không cần sửa code, phân loại chuyên mục và gắn thẻ mặt hàng lấy giá trực tiếp vào bài Góc bếp.",
                session_name="e13_cms_content",
            ),
            SectionSpec(
                number="1.7",
                title="Cài ứng dụng Cá Về Quản lý (ERP) lên máy tính và điện thoại",
                who="Mọi nhân viên nội bộ",
                when="Ngay lần đầu đăng nhập trên máy tính làm việc hoặc điện thoại cá nhân của nhân viên kho, nhân viên giao hàng",
                description="Dùng thanh gợi ý đầu trang và trang hướng dẫn cài đặt để đưa biểu tượng CV Quản lý ra màn hình chính trên máy tính Chrome/Edge, iPhone Safari và Android Chrome.",
                session_name="e14_install_erp_app",
            ),
        ),
        rules=(
            RuleItem("BR-PQ-01", "Nhân viên nghỉ việc chỉ chuyển trạng thái sang Đã nghỉ và khoá đăng nhập ngay lập tức; tuyệt đối không xoá tài khoản để giữ nguyên tên người thực hiện trên chứng từ cũ (BR-PQ-02, BR-PQ-03)."),
            RuleItem("BR-DM-34", "Danh mục cấp 1 trên Shop hiện theo thứ tự Chủ đặt (mặc định Hot deal đứng đầu khi có món giảm giá, tiếp theo Tươi sống, Cấp đông, Ngâm tương; trong Tươi sống có Combo, Cá, Hải sản). Nhóm rỗng không có món tự ẩn trên Shop (nguồn: hồ sơ doc/features/2026-12-12-shop-category-rename/02-stories.md)."),
            RuleItem("BR-DM-35", "Cây nhóm hàng tối đa 2 cấp; khách bấm nhóm cha trên Shop sẽ thấy toàn bộ món của nhóm cha lẫn các nhóm con; mỗi mặt hàng thuộc đúng một nhóm (nguồn: hồ sơ doc/features/2026-12-12-shop-category-rename/02-stories.md)."),
            RuleItem("BR-DM-36", "Tên nhóm và câu mô tả mục phải đúng sự thật bảo quản hàng hoá: mục Tươi sống chỉ xếp hàng trong ngày giữ lạnh tủ mát, hàng cấp đông xếp vào Cấp đông; không tạo nhóm trùng tên mục ảo Hot deal (nguồn: hồ sơ doc/features/2026-12-12-shop-category-rename/02-stories.md)."),
            RuleItem("BR-DM-01", "Mặt hàng thường (SIMPLE) bán và trừ kho theo kg; combo (BUNDLE) bán theo số nguyên từng combo hoặc đơn vị hiển thị do Chủ đặt như 'hũ' (BR-DM-43, hồ sơ danh mục 12/12), nhưng kho vẫn trừ theo kg từng thành phần (BR-DM-06)."),
            RuleItem("BR-DM-02", "Giá bán luôn lấy từ bảng giá hiệu lực tại thời điểm đặt đơn, không nhập giá tay trên đơn; hai mức giá cùng món không được chồng ngày hiệu lực (BR-DM-03)."),
            RuleItem("BR-DM-04", "Combo có giá bán độc lập, không lồng combo trong combo (BR-DM-05); sửa định mức thành phần combo không làm đổi các đơn khách đã đặt trước đó (BR-DM-07)."),
            RuleItem("BR-DM-25", "Các ô chữ hiển thị công khai trên Shop (tên, mô tả, quy cách, bảo quản, nguồn hàng) cấm ghi số điện thoại, giá tiền, mã lô, ngày nhập lô hoặc tên tàu/nhà cung cấp."),
            RuleItem("BR-DM-31", "Nhập mặt hàng từ file Excel luôn kiểm toàn bộ file và xem trước thay đổi; có một dòng lỗi thì không ghi dòng nào. Nhập Excel chỉ cập nhật danh mục và giá bán, không bao giờ đụng tới tồn kho hay lô hàng (BR-DM-27, BR-DM-29, BR-DM-32)."),
            RuleItem("BR-DM-17", "Mã giảm giá là mã công khai, không xoá chỉ tắt; mỗi đơn áp tối đa 1 mã và không cộng dồn với ưu đãi tự động — hệ thống tự chọn một mức giảm có lợi hơn cho khách (BR-DM-08, BR-DM-18)."),
            RuleItem("BR-DM-21", "Trần giảm của mã không vượt quá 50% tiền hàng và không vượt mức giảm tối đa của mã; mã đang chạy chỉ sửa được theo hướng có lợi hơn cho khách, tắt sớm phải chọn lý do (BR-DM-22, BR-DM-23)."),
            RuleItem("BR-ND-16", "Trang được đánh dấu bắt buộc mở bán không thể gỡ khỏi web khi đang là bản hiệu lực, chỉ sửa và đăng lại; mỗi phiên bản đều lưu ngày hiệu lực để tra cứu lịch sử (nguồn: hồ sơ doc/features/2026-09-28-cms-viet-bai/01-analysis.md)."),
            RuleItem("BR-ND-20", "Bảy trang pháp lý bắt buộc trên Shop gồm Chính sách quyền riêng tư, Điều kiện giao dịch chung, Đổi trả và hoàn tiền, Giao hàng, Thanh toán, Cơ chế giải quyết khiếu nại và Thông tin người bán (nguồn: hồ sơ doc/features/2026-10-06-shop-giao-dien-moi/)."),
            RuleItem("BR-ND-03", "Điều kiện đăng nội dung CMS: bắt buộc đủ tiêu đề, đường dẫn tĩnh (slug), thân bài, mô tả tìm kiếm, và chuyên mục kèm ảnh bìa có mô tả ảnh đối với bài viết Góc bếp (nguồn: hồ sơ doc/features/2026-09-28-cms-viet-bai/01-analysis.md)."),
            RuleItem("BR-ND-13", "Trước khi đăng bài hoặc trang CMS, người đăng phải xác nhận đủ 5 mục tự kiểm; máy quét tự cảnh báo nếu nội dung chứa từ khoá giá vốn, chuỗi giống số điện thoại hoặc cam kết chưa kiểm chứng, và ghi Nhật ký hoạt động không chép thân bài theo BR-ND-15 (nguồn: hồ sơ doc/features/2026-09-28-cms-viet-bai/01-analysis.md)."),
        ),
    ),
    # =========================================================================
    # CHƯƠNG 2 — MUA HÀNG VÀ NHẬP LÔ
    # =========================================================================
    ChapterSpec(
        index=2,
        code="ch2",
        aliases=("2", "ch2", "purchasing", "2-purchasing"),
        title="Mua hàng và nhập lô",
        who="Chủ vựa, Quản lý và Nhân viên kho cân nhận hàng tại cảng; riêng Chủ vựa ghi nhận chi phí phụ và xem giá vốn",
        when="Ngay khi mua hải sản trực tiếp từ tàu cá/vựa mối tại cảng về kho và khi phát sinh tiền đá, vận chuyển, bốc vác",
        overview=(
            "Tại cảng cá, Cá Về mua đứt từng chuyến mà không qua đơn đặt mua trước. Mỗi lần cân nhận một mặt hàng "
            "tạo ra một lô độc lập ở trạng thái Nháp kèm hạn dùng tự tính. Sau đó Chủ vựa ghi nhận hoá đơn mua và "
            "phân bổ các khoản chi phí phụ (đá, xe lạnh, bốc vác) để hệ thống tự tính chính xác giá vốn thực tế "
            "trên từng ký hải sản của lô đó."
        ),
        mermaid="""flowchart TD
  A["Khai báo tàu cá hoặc đầu mối trong Nhà cung cấp"] --> B["Cân hàng tại cảng, mở phiếu Nhập lô tại cảng"]
  B --> C["Chọn nhà cung cấp, mặt hàng, số ký thực nhận và giá mua"]
  C --> D["Ghi nhận phiếu nhập -> sinh lô mới ở trạng thái Nháp"]
  D --> E{"Chủ vựa có chi phí đá, xe, bốc vác?"}
  E -- "Có" --> F["Ghi chi phí mua phân bổ theo số ký hoặc giá trị vào giá vốn lô"]
  E -- "Không" --> G["Ghi nhận hoá đơn mua để đủ điều kiện chốt lô về sau"]
  F --> G
""",
        sections=(
            SectionSpec(
                number="2.1",
                title="Quản lý nhà cung cấp, lập phiếu nhập lô tại cảng và theo dõi chi phí mua",
                who="Chủ vựa, Quản lý, Nhân viên kho (phần chi phí phụ và giá vốn chỉ Chủ vựa)",
                when="Khi giao dịch với tàu cá/đầu mối mới và ngay lúc cân nhận từng đợt hàng tại cảng",
                description="Kiểm tra danh sách đầu mối đang hợp tác, lập phiếu nhập lô (hỗ trợ lưu nháp trên máy không lưu giá mua), sinh mã lô Nháp và gắn tiếp hoá đơn mua, chi phí phụ trên vòng đời phiếu nhập.",
                session_name="e2_receive_batches",
            ),
        ),
        rules=(
            RuleItem("BR-MH-01", "Mỗi dòng nhập của một mặt hàng luôn sinh một mã lô riêng biệt, không gộp chung hai đợt nhập kể cả mua cùng ngày từ cùng một tàu cá vì giá mua và chất lượng mỗi mẻ khác nhau."),
            RuleItem("BR-MH-02", "Hạn dùng của lô tự tính bằng ngày nhập cộng số ngày hạn dùng mặc định của món; chỉ được phép chỉnh ngắn lại khi cần bán gấp, tuyệt đối không chỉnh kéo dài thêm."),
            RuleItem("BR-MH-03", "Mua hàng tại cảng thanh toán dứt điểm, không theo dõi công nợ nhà cung cấp; hoá đơn mua tách riêng khỏi phiếu nhập kho nhưng bắt buộc phải có trước khi chốt lô (BR-MH-04)."),
            RuleItem("BR-MH-05", "Lô vừa nhập luôn ở trạng thái Nháp và chưa xuất hiện trên Shop cho tới khi Chủ hoặc Quản lý kiểm chất lượng rồi bấm Mở bán lô."),
            RuleItem("BR-MH-06", "Đơn giá mua là dữ liệu bí mật ngang giá vốn: Nhân viên kho nhập được lúc cân hàng nhưng không xem lại được giá mua trên phiếu của người khác và chỉ sửa được phiếu do chính mình lập trong ngày."),
            RuleItem("BR-GV-01", "Giá vốn đơn vị của lô bằng (tiền mua lô + chi phí đá/vận chuyển/bốc vác phân bổ vào lô) chia cho tổng số ký nhập ban đầu; mẫu số này không đổi khi có hao hụt."),
            RuleItem("BR-GV-02", "Chỉ Chủ vựa được ghi chi phí mua (mặc định chia theo số ký, BR-GV-04), không thêm được chi phí vào lô đã chốt và mọi lần đổi giá vốn lô đều bắt buộc ghi Nhật ký hoạt động (BR-GV-03, BR-PQ-05)."),
        ),
    ),
    # =========================================================================
    # CHƯƠNG 3 — KHO, LÔ, KIỂM KÊ, HÀNG HOÀN
    # =========================================================================
    ChapterSpec(
        index=3,
        code="ch3",
        aliases=("3", "ch3", "inventory", "3-inventory"),
        title="Kho, lô, kiểm kê, hàng hoàn",
        who="Nhân viên kho đếm kiểm kê và nhận hàng hoàn; Quản lý hoặc Chủ mở bán lô, duyệt kiểm kê và duyệt hàng hoàn; chỉ Chủ huỷ lô quá hạn và chốt lô",
        when="Sau khi lô nhập về kho lạnh đạt chất lượng mở bán, khi kiểm đếm kho hàng tuần, khi có gói hàng giao thất bại quay về kho và khi lô đã bán hết cần chốt sổ",
        overview=(
            "Toàn bộ hải sản trong kho lạnh được quản lý tách bạch theo từng lô có ngày hết hạn. Hệ thống tự động "
            "áp dụng nguyên tắc lô hết hạn sớm xuất trước (FEFO), cảnh báo lô cận hạn, loại ngay lô quá hạn khỏi "
            "tồn bán được, đồng thời kiểm soát chặt hai khâu dễ thất thoát nhất là hao hụt trọng lượng tự nhiên "
            "(qua kiểm kê hai người độc lập) và chất lượng hàng đông lạnh giao thất bại quay về kho."
        ),
        mermaid="""flowchart TD
  A["Lô mới ở trạng thái Nháp"] --> B["Quản lý hoặc Chủ kiểm hàng, bấm Mở bán lô"]
  B --> C["Lô Đang bán: tự xuất theo hạn dùng sớm nhất"]
  C --> D["Nhân viên kho đếm thực tế từng lô, gửi phiếu Kiểm kê"]
  D --> E{"Quản lý hoặc Chủ duyệt kiểm kê?"}
  E -- "Duyệt" --> F["Tự động điều chỉnh tồn và ghi nhận hao hụt vào lô"]
  C --> G["Hàng giao thất bại mang về kho -> lập phiếu Hàng hoàn"]
  G --> H{"Kiểm chuỗi lạnh: còn đạt chất lượng?"}
  H -- "Đạt" --> I["Duyệt Tái nhập về đúng lô gốc"]
  H -- "Hỏng" --> J["Duyệt Huỷ bỏ, ghi lỗ vào lô gốc"]
  F --> K{"Lô đã hết tồn và có hoá đơn mua?"}
  K -- "Đủ điều kiện" --> L["Chủ vựa bấm Chốt lô để đông cứng lãi lỗ"]
""",
        sections=(
            SectionSpec(
                number="3.1",
                title="Tồn kho theo lô FEFO, mở bán lô lên Shop, kiểm kê thực tế và duyệt hàng hoàn",
                who="Chủ vựa, Quản lý, Nhân viên kho",
                when="Hằng ngày khi mở bán lô mới, hàng tuần khi kiểm kê kho lạnh và ngay trong ca khi người giao mang hàng thất bại về kho",
                description="Tra cứu tồn khả dụng và số ký giữ chỗ theo từng lô, mở bán lô Nháp lên Shop, lập và duyệt phiếu kiểm kê theo lô, và quyết định tái nhập hoặc huỷ ghi lỗ đối với hàng giao thất bại quay về kho.",
                session_name="e3_inventory_stocktake_returns",
            ),
        ),
        rules=(
            RuleItem("BR-LO-01", "Khi lô còn từ 14 ngày trở xuống tới hạn dùng (tham số cấu hình BR-LO-06), hệ thống chuyển sang Cận hạn để cảnh báo vận hành chứ không tự động hạ giá bán."),
            RuleItem("BR-LO-02", "Lô vừa qua ngày hạn dùng chuyển ngay sang Quá hạn và bị loại tức thì khỏi tồn khả dụng trên Shop dù trong kho vẫn còn ký; Chủ xác nhận huỷ ghi lỗ hoặc trả nhà cung cấp hết phần tồn (BR-LO-03, BR-LO-07, BR-MH-08)."),
            RuleItem("BR-LO-04", "Chỉ Chủ vựa được Chốt lô khi tồn kho của lô bằng 0, đã có hoá đơn mua và không còn đơn đang mở nào gắn với lô; lô Đã chốt sẽ khoá vĩnh viễn mọi chi phí, kiểm kê, hàng hoàn và đông cứng số lãi lỗ (BR-LO-05)."),
            RuleItem("BR-KK-01", "Kiểm kê bắt buộc đếm riêng theo từng lô (không gộp chung theo mặt hàng), thực hiện định kỳ hàng tuần và trước khi chốt lô (BR-KK-05)."),
            RuleItem("BR-KK-02", "Người nhập số đếm kiểm kê và người bấm Duyệt kiểm kê bắt buộc phải là hai tài khoản khác nhau; chưa duyệt thì sổ tồn chưa đổi."),
            RuleItem("BR-KK-03", "Kiểm kê hụt (âm) tự ghi nhận hao hụt làm giảm lãi của chính lô đó; kiểm kê dư (dương) bắt buộc phải ghi rõ lý do vì hàng không tự sinh thêm (BR-KK-04)."),
            RuleItem("BR-HV-01", "Hàng giao thất bại mang về kho luôn gắn về đúng lô gốc đã xuất, không tạo lô mới và không nhận về lô đã chốt (BR-HV-04)."),
            RuleItem("BR-HV-02", "Nhân viên giao/kho chỉ lập phiếu hàng hoàn; bắt buộc Quản lý hoặc Chủ kiểm tra thời gian hàng rời chuỗi lạnh rồi mới duyệt Tái nhập kho hoặc Huỷ bỏ ghi lỗ (BR-HV-03)."),
        ),
    ),
    # =========================================================================
    # CHƯƠNG 4 — BÁN HÀNG (HOT DEAL & LUỒNG KHÁCH MUA TRÊN SHOP)
    # =========================================================================
    ChapterSpec(
        index=4,
        code="ch4",
        aliases=("4", "ch4", "sales", "4-sales"),
        title="Bán hàng",
        who="Chủ vựa đặt kỳ giá khuyến mãi Hot deal trong ERP; Khách mua lẻ trải nghiệm trên Shop điện thoại; nhân viên nắm rõ luồng Shop để tư vấn khách",
        when="Mỗi ngày khi Chủ ghim món giảm giá Hot deal và xuyên suốt quá trình khách dạo hàng, đặt đơn, chuyển khoản VietQR, tra cứu đơn, cài app Shop và đọc chính sách",
        overview=(
            "Chương này bao quát trọn vẹn đầu ra bán lẻ của Cá Về: cách Chủ vựa đặt kỳ giá khuyến mãi có ngày kết thúc "
            "trong ERP để mục Hot deal tự động gom món lên đầu trang chủ Shop kèm quy tắc giá gạch 7 ngày, và toàn bộ "
            "hành trình của khách mua trên màn hình điện thoại 390 px từ lúc xem danh mục hai cấp, chọn khối lượng theo "
            "bước 0,5 kg, áp mã giảm giá, đồng ý chính sách bảo mật, quét mã QR thanh toán cho tới khi tra cứu đơn."
        ),
        mermaid="""flowchart TD
  A["Chủ đặt kỳ giá khuyến mãi có từ ngày, tới ngày trong ERP"] --> B["Shop tự gom món đang giảm vào mục Hot deal đầu trang"]
  B --> C["Khách xem danh mục 2 cấp, kiểm 3 mức tồn và thêm giỏ từ 0,5 kg"]
  C --> D["Áp mã giảm giá nếu có: tổng giảm toàn đơn tối đa 50% giá niêm yết"]
  D --> E["Điền người nhận, địa chỉ và tick đồng ý Chính sách quyền riêng tư"]
  E --> F{"Giá món còn giữ nguyên như lúc xem giỏ?"}
  F -- "Vừa hết khuyến mãi hoặc đổi giá" --> G["Shop báo giá mới rõ ràng, chờ khách xác nhận đặt tiếp"]
  F -- "Khớp giá" --> H["Hệ thống chốt lô hạn sớm, giữ hàng 30 phút và mở mã VietQR"]
  G --> H
  H --> I["Khách quét QR thanh toán và tra cứu tiến độ đơn ẩn người nhận"]
""",
        sections=(
            SectionSpec(
                number="4.1",
                title="Đặt giá khuyến mãi có hạn, xem trước giá gạch và kết thúc sớm trong ERP",
                who="Chủ vựa (hoặc Quản lý được Chủ uỷ quyền sửa giá bán)",
                when="Khi muốn ghim vài món giảm giá thật theo ngày lên mục Hot deal mà vẫn giữ nguyên giá niêm yết gốc",
                description="Đặt giá khuyến mãi thấp hơn giá niêm yết kèm ngày bắt đầu và ngày kết thúc bắt buộc, kiểm tra cảnh báo dưới giá vốn (chỉ hiện với người có quyền xem giá vốn) và kết thúc sớm có chọn lý do.",
                session_name="e12_hot_deal",
            ),
            SectionSpec(
                number="4.2",
                title="Khách săn món trong mục Hot deal trên Shop: giá gạch, phần trăm giảm và hạn kết thúc",
                who="Khách mua online (nhân viên nắm để giải thích cho khách)",
                when="Khi cửa hàng đang có ít nhất một mặt hàng trong kỳ khuyến mãi hiệu lực hôm nay",
                description="Xem ô Hot deal tự động đứng đầu trang chủ, kiểm tra cách hiển thị giá cũ gạch ngang khi đủ 7 ngày giữ giá trước đợt, cách ẩn giá gạch khi mới đổi giá và sự đồng nhất giá trên trang chi tiết món.",
                session_name="s6_hot_deal",
            ),
            SectionSpec(
                number="4.3",
                title="Khách xem danh mục hai cấp, kiểm tra ba mức tồn kho và tìm món trên Shop",
                who="Khách mua online",
                when="Khi khách vào cửa hàng dạo xem hải sản theo nhóm hoặc gõ tìm nhanh tên món",
                description="Bấm mục cha Tươi sống để xem câu mô tả mục và lọc tiếp chip nhóm con Cá, nhận diện 3 mức tồn (Còn hàng, Sắp hết, Hết hàng), đọc quy cách bảo quản và tìm kiếm không phân biệt có dấu hay không dấu.",
                session_name="s1_browse",
            ),
            SectionSpec(
                number="4.4",
                title="Thêm giỏ theo bước 0,5 kg, áp mã giảm giá, điền địa chỉ và đặt đơn quét mã QR",
                who="Khách mua online",
                when="Khi khách chốt số lượng món trong giỏ và tiến hành thanh toán đơn hàng",
                description="Tăng giảm khối lượng theo bước nửa ký, kiểm tra câu công bố giá đã gồm giao hàng, nhập mã giảm giá công khai, chọn tỉnh/phường hỗ trợ gõ không dấu, đồng ý chính sách dữ liệu cá nhân và mở trang mã VietQR.",
                session_name="s2_checkout",
            ),
            SectionSpec(
                number="4.5",
                title="Tra cứu tiến độ đơn hàng bảo mật và mở lại mã QR cho đơn đang giữ chỗ",
                who="Khách mua online",
                when="Sau khi đặt hàng cần theo dõi 5 bước giao nhận hoặc khi lỡ đóng màn hình mã QR lúc đơn vẫn còn hạn giữ hàng",
                description="Tra cứu bằng mã đơn cộng số điện thoại đầy đủ (gửi ngầm, ẩn hoàn toàn tên/SĐT/địa chỉ trên trang kết quả công khai) và bấm Thanh toán tiếp để mở lại mã QR mà không tạo đơn trùng.",
                session_name="s3_lookup",
            ),
            SectionSpec(
                number="4.6",
                title="Cài ứng dụng mua hàng Cá Về lên màn hình chính điện thoại (iPhone và Android)",
                who="Khách mua online",
                when="Khi khách mở Shop trên trình duyệt điện thoại và muốn thêm biểu tượng Cá Về ra màn hình chính",
                description="Bấm nút Cài đặt trên thanh gợi ý đầu trang Shop để xem 3 bước thêm vào màn hình chính trên Safari của iPhone hoặc Chrome của điện thoại Android.",
                session_name="s4_install_app",
            ),
            SectionSpec(
                number="4.7",
                title="Xem các trang chính sách pháp lý, đọc công thức Góc bếp gắn thẻ món và liên hệ Zalo",
                who="Khách mua online",
                when="Khi khách cần kiểm tra thông tin hộ kinh doanh, quy định đổi trả/giao hàng/quyền riêng tư, xem mẹo chế biến hoặc nhắn Zalo hỗ trợ",
                description="Mở các trang chính sách từ chân trang minh bạch, lọc bài viết Góc bếp theo chuyên mục, bấm thêm món vào giỏ ngay từ thẻ món cuối bài và liên hệ nhanh qua hotline hoặc Zalo.",
                session_name="s5_policies_kitchen",
            ),
        ),
        rules=(
            RuleItem("BR-DM-37", "Giá khuyến mãi có hạn (tính từ 00:00 từ ngày tới 23:59 tới ngày theo giờ Việt Nam) là giá bán duy nhất của món ở mọi nơi trên Shop, giỏ và đơn; hết hạn hoặc kết thúc sớm thì tự về giá niêm yết mà không làm sửa bảng giá niêm yết (nguồn: hồ sơ doc/features/2026-12-12-shop-category-rename/02-stories.md)."),
            RuleItem("BR-DM-38", "Hot deal là mục tự động gom các món đang bán có kỳ khuyến mãi hôm nay (luôn đứng đầu khi có món, tự ẩn khi rỗng). Giá gạch và % giảm (làm tròn xuống) chỉ hiện khi suốt 7 ngày liền trước đợt món giữ đúng một giá niêm yết và không có kỳ giảm nào khác; tuyệt đối không tự suy khuyến mãi từ lô cận hạn (nguồn: hồ sơ doc/features/2026-12-12-shop-category-rename/02-stories.md)."),
            RuleItem("BR-DM-39", "Giá khuyến mãi phải là số nguyên đồng lớn hơn 0, thấp hơn giá niêm yết trong suốt kỳ và không chồng ngày với kỳ khác của cùng món; giảm trên 50% hệ thống hiện câu nhắc kiểm lại; kỳ khuyến mãi không bao giờ xoá (nguồn: hồ sơ doc/features/2026-12-12-shop-category-rename/02-stories.md)."),
            RuleItem("BR-DM-40", "Khách vẫn dùng được mã giảm giá trên món đang Hot deal, nhưng tổng mức giảm của cả đơn (khuyến mãi món cộng mã hoặc ưu đãi) không vượt quá 50% tổng tiền hàng tính theo giá niêm yết — phần vượt sẽ tự cắt vào mã giảm giá (nguồn: hồ sơ doc/features/2026-12-12-shop-category-rename/02-stories.md)."),
            RuleItem("BR-DM-41", "Nếu khuyến mãi vừa hết hạn hoặc giá đổi ngay giữa lúc khách xem giỏ và lúc bấm Đặt hàng, hệ thống không tự tạo đơn theo số tiền khác mà dừng lại báo giá mới để khách xác nhận; đơn đã tạo thành công thì giữ nguyên giá lúc đặt theo BR-BH-08 (nguồn: hồ sơ doc/features/2026-12-12-shop-category-rename/02-stories.md)."),
            RuleItem("BR-DM-42", "Cảnh báo 'Giá khuyến mãi thấp hơn giá vốn bình quân lô đang bán' chỉ trả về và hiển thị cho tài khoản có quyền xem giá vốn; người không có quyền không thấy cờ này dưới bất kỳ hình thức nào (nguồn: hồ sơ doc/features/2026-12-12-shop-category-rename/02-stories.md)."),
            RuleItem("BR-DM-44", "Kỳ khuyến mãi đang chạy chỉ sửa được theo hướng có lợi hơn cho khách (hạ thêm giá hoặc kéo dài ngày kết thúc); kết thúc sớm bắt buộc chọn lý do (Hết hàng hoặc Lý do khác kèm ghi chú) và ghi Nhật ký hoạt động (nguồn: hồ sơ doc/features/2026-12-12-shop-category-rename/02-stories.md)."),
            RuleItem("BR-BH-22", "Mặt hàng thường đặt tối thiểu từ 0,5 kg theo bước 0,5 kg; combo/hũ đặt theo số nguyên từ 1. Trần chống đơn ảo mỗi đơn trực tuyến: tối đa 20 kg/dòng món lẻ, 10 combo/dòng, tổng tạm tính 10.000.000 đ, tối đa 2 đơn giữ chỗ mở trên mỗi số điện thoại (BR-BH-31)."),
            RuleItem("BR-BH-23", "Shop chỉ công bố 3 mức tồn (Còn hàng, Sắp hết, Hết hàng — đuôi lô dưới mức đặt tối thiểu tự báo Hết hàng), không lộ số ký tồn (BR-BH-01); món hết xếp cuối kèm nút Liên hệ chúng tôi; món 'Sắp có' không hiện giá và chặn tạo đơn ở máy chủ."),
            RuleItem("BR-BH-05", "Ngay lúc khách bấm Đặt hàng, hệ thống khoá dòng lô (BR-BH-02), chọn lô bán được có hạn dùng sớm nhất theo FEFO (combo giữ chỗ đồng thời mọi thành phần, BR-BH-07) và chốt cứng phân bổ lô đó — lúc tiền về không chọn lại lô (BR-BH-11)."),
            RuleItem("BR-BH-03", "Hàng trong giỏ chưa được giữ chỗ; chỉ khi tạo đơn hệ thống mới giữ hàng và giữ lượt mã trong 30 phút (tham số cấu hình) kèm mã chống bấm đúp tạo đơn trùng (BR-BH-27). Hết 30 phút chỉ đơn chưa có khoản tiền nào về mới tự huỷ; đơn đã nhận một phần tiền chuyển thiếu vẫn được giữ hàng chờ xử lý. Khách không tự huỷ đơn trên Shop (BR-BH-28)."),
            RuleItem("BR-BH-30", "Dưới dòng Tổng tiền luôn công bố rõ 'Đã gồm giao hàng. Bạn trả một lần, không trả thêm khi nhận hàng' (BR-BH-10); thanh toán bằng mã VietQR động mang mã đơn (BR-TT-01)."),
            RuleItem("BR-BH-25", "Tra cứu đơn công khai dùng mã đơn cộng số điện thoại đầy đủ gửi ngầm (hoặc mã tra đơn tạm thời), không bao giờ đưa số điện thoại lên thanh địa chỉ URL; trang đơn công khai ẩn toàn bộ tên, số điện thoại và địa chỉ người nhận (BR-BH-26)."),
        ),
    ),
    # =========================================================================
    # CHƯƠNG 5 — XỬ LÝ ĐƠN
    # =========================================================================
    ChapterSpec(
        index=5,
        code="ch5",
        aliases=("5", "ch5", "fulfillment", "5-fulfillment"),
        title="Xử lý đơn",
        who="Chủ vựa hoặc Quản lý tạm ngưng/mở lại nhận đơn Shop và huỷ đơn chuyển thiếu không bù; Chủ vựa xử lý khoản tiền lệch; Nhân viên gọi xác nhận gọi khách; Quản lý điều phối phiếu giao; Nhân viên kho soạn đúng lô, in tem và đóng gói; Nhân viên giao đi giao trên điện thoại",
        when="Diễn ra liên tục trong ca bán hàng: khi cần tạm ngưng nhận đơn mới do sự cố, ngay sau khi khách đặt đơn và chuyển khoản VietQR, cho tới khi giao xong",
        overview=(
            "Khi tiền chuyển khoản của khách về khớp mã đơn và đủ số tiền, hệ thống tự động xuất hoá đơn, trừ kho "
            "đúng lô FEFO đã giữ chỗ, chuyển đơn sang Đang xử lý và sinh phiếu giao hàng. Trường hợp cổng thanh toán "
            "hoặc vận hành gặp trục trặc, Chủ vựa hoặc Quản lý có thể bấm Tạm ngưng nhận đơn ngay trên màn Tổng quan để "
            "chặn đơn mới mà không ảnh hưởng đơn cũ. Nếu khách đã chuyển khoản khớp mã đơn nhưng thiếu tiền, đơn không "
            "bị tự huỷ khi hết 30 phút giữ chỗ mà hiện ở khối Cần chú ý (quá 24 giờ báo khẩn) và Hàng chờ thanh toán "
            "chờ xử lý bù hoặc huỷ kèm lập phiếu hoàn. Các đơn đủ tiền đi tiếp qua dây chuyền gọi xác nhận, kho soạn "
            "thùng dán tem che số điện thoại và người giao cập nhật trực tiếp ngoài đường trên điện thoại."
        ),
        mermaid="""flowchart TD
  P0{"Có sự cố cần ngừng đơn mới?"} -- "Chủ hoặc Quản lý bấm tạm ngưng" --> P1["Shop báo tạm ngưng kèm số gọi, đơn cũ vẫn chạy"]
  P1 -- "Hết sự cố, bấm Mở lại" --> A["Đơn đặt trên Shop: giữ hàng 30 phút"]
  P0 -- "Đang nhận đơn" --> A
  A --> B{"Tiền về và thời hạn 30 phút?"}
  B -- "Hết 30 phút, chưa có tiền" --> B0["Tự huỷ đơn, nhả hàng và lượt mã"]
  B -- "Chuyển thiếu khớp mã đơn" --> C1["Giữ đơn và hàng: hiện ở Cần chú ý và Hàng chờ thanh toán"]
  C1 -- "Khách bù đủ, Chủ xác nhận đơn" --> D["Tự xuất hoá đơn, trừ kho lô đã giữ, mở việc Gọi xác nhận"]
  C1 -- "Không bù: bấm Huỷ và hoàn phần đã trả" --> C2["Nhả hàng giữ chỗ, sinh phiếu Chờ hoàn tiền"]
  B -- "Chuyển thừa, sai mã hoặc tiền về sau khi tự huỷ" --> C["Vào Hàng chờ thanh toán: Chủ đối chiếu sao kê xử lý tay"]
  B -- "Khớp đủ" --> D
  D --> E["Nhân viên gọi xác nhận gọi khách theo kịch bản chuẩn"]
  E --> F{"Liên lạc và xác nhận được?"}
  F -- "Quá 3 lần không nghe hoặc muốn đổi/huỷ" --> G["Chuyển Cần quyết định cho Quản lý hoặc Chủ xử lý"]
  F -- "Khách xác nhận" --> H["Kho lấy đúng lô hạn sớm trên phiếu, phân người giao, in tem và đóng gói"]
  H --> I["Người giao bấm Đã lấy hàng trên điện thoại và đi giao"]
  I --> J{"Trao hàng tận tay khách?"}
  J -- "Thành công" --> K["Bấm Đã giao xong -> Đơn tự chuyển sang Hoàn tất"]
  J -- "Vắng nhà hoặc từ chối" --> L["Báo giao thất bại có lý do, mang hàng về kho"]
""",
        sections=(
            SectionSpec(
                number="5.1",
                title="Đơn và tiền: kiểm tra phân bổ lô, xử lý khoản tiền lệch và huỷ đơn có lý do",
                who="Chủ vựa, Quản lý, Nhân viên gọi xác nhận (xử lý tiền lệch chỉ Chủ vựa)",
                when="Khi cần tra dòng thời gian đơn hàng, khi có khoản chuyển khoản lệch nằm ở Hàng chờ thanh toán hoặc khi khách báo huỷ đơn trước lúc giao",
                description="Xem thời hạn giữ chỗ và bảng phân bổ lô FEFO trên đơn, mở Hàng chờ thanh toán để Chủ gắn khoản tiền lệch vào đơn hoặc lập phiếu hoàn, và thực hiện quy trình huỷ đơn hai bước bắt buộc chọn lý do chuẩn.",
                session_name="e6_orders_payments",
            ),
            SectionSpec(
                number="5.2",
                title="Tạm ngưng nhận đơn và mở lại nhận đơn trực tuyến trên Shop",
                who="Chủ vựa, Quản lý (Nhân viên kho, Nhân viên gọi xác nhận và Nhân viên giao không có quyền bật/tắt)",
                when="Khi thanh toán đang trục trặc, hệ thống đang xử lý sự cố, kho đang cập nhật hàng hoặc tạm chưa giao được cần ngừng nhận đơn mới ngay",
                description="Bật tạm ngưng nhận đơn mới ngay từ đầu màn Tổng quan kèm lý do cố định và mở lại có hiệu lực tức thì khi sự cố đã xong, giữ nguyên các đơn đã đặt trước đó chạy bình thường.",
                session_name="e6_orders_payments",
                steps_attr="steps_pause_shop_ordering",
                notes=(
                    "Ai bấm được và vị trí nút: chỉ Chủ và Quản lý thấy dải Shop đang nhận đơn kèm nút Tạm ngưng nhận đơn ở ngay đầu màn Tổng quan (trên dải 5 thẻ số liệu). Nhân viên kho, Nhân viên gọi xác nhận và Nhân viên giao không thấy nút này; gọi thẳng API máy chủ cũng từ chối 403.",
                    "Chọn lý do cố định: bấm Tạm ngưng nhận đơn mở hộp thoại Tạm ngưng nhận đơn Shop? (nhắc rõ Khách vẫn xem được hàng nhưng chưa đặt được đơn mới. Đơn đã đặt vẫn chạy như thường.), bắt buộc chọn 1 trong 5 mục trong khung Lý do tạm ngưng * (Thanh toán đang trục trặc, Hệ thống đang trục trặc, Đang cập nhật hàng, Tạm chưa giao được, Lý do khác — không có ô gõ chữ tự do) rồi bấm nút đỏ Tạm ngưng (hoặc Thôi). Thao tác tự ghi Nhật ký hoạt động.",
                    "Dải báo ở Tổng quan: suốt thời gian tạm ngưng, mọi tài khoản mở màn Tổng quan đều thấy dải cảnh báo vàng Shop đang tạm ngưng nhận đơn từ HH:MM DD/MM, lý do: … theo giờ Việt Nam (Chủ và Quản lý thấy thêm · người bấm: … cùng nút Mở lại nhận đơn; vai trò khác như Nhân viên kho chỉ thấy dải báo, không thấy người bấm và không có nút).",
                    "Shop thấy gì và phân biệt với lỗi hệ thống: khách vẫn xem được mặt hàng và giỏ hàng vẫn giữ nguyên; khi mở trang đặt hàng (/shop/checkout/) hoặc bấm Đặt hàng, Shop hiện màn Cá Về tạm ngưng nhận đơn online với câu Bạn vẫn xem hàng được, giỏ hàng vẫn được giữ. Gọi <số gọi cửa hàng> để đặt hàng, hoặc quay lại sau ít phút. (số gọi lấy từ cấu hình cửa hàng) và ba nút Gọi <số gọi> (hoặc Liên hệ chúng tôi), Thử lại, Xem giỏ. Đơn đã tạo trước đó vẫn thanh toán, gọi xác nhận và giao như thường. Nếu máy chủ gặp lỗi 5xx khác mà không ai bấm tạm ngưng, Shop giữ nguyên biểu mẫu và hiện dải lỗi Hệ thống đang bận nên chưa đặt được hàng. Bạn bấm Đặt hàng lại sau ít phút, hoặc gọi <số gọi> để đặt.",
                    "Mở lại nhận đơn: trên dải cảnh báo ở Tổng quan, Chủ hoặc Quản lý bấm Mở lại nhận đơn → hộp thoại Mở lại nhận đơn? (báo Khách đặt được ngay.) → bấm Mở lại (hoặc Thôi). Shop nhận đơn mới lại ngay lập tức mà không chờ bộ nhớ đệm, đồng thời Nhật ký hoạt động lưu số phút đã tạm ngưng.",
                ),
            ),
            SectionSpec(
                number="5.3",
                title="Đơn chuyển thiếu được giữ chờ xử lý và huỷ kèm lập phiếu hoàn",
                who="Chủ vựa theo dõi khối Cần chú ý, Hàng chờ thanh toán và xác nhận khi khách bù đủ; Chủ vựa hoặc Quản lý bấm Huỷ và hoàn phần đã trả trên Chi tiết đơn (chỉ Chủ vựa xác nhận tiền hoàn rời tài khoản)",
                when="Khi đơn Giữ chỗ đã có ít nhất một khoản tiền về khớp mã đơn nhưng tổng tiền còn thiếu và qua mốc 30 phút giữ chỗ (hoặc khi khách báo không chuyển bù)",
                description="Theo dõi đơn chuyển thiếu không tự huỷ ở khối Cần chú ý (quá 24 giờ báo khẩn) và Hàng chờ thanh toán, xác nhận đơn khi khách bù đủ hoặc bấm Huỷ và hoàn phần đã trả ngay trên trang Chi tiết đơn.",
                session_name="e6_orders_payments",
                steps_attr="steps_underpaid_hold",
                notes=(
                    "Không tự huỷ khi đã có tiền về: đơn mới đặt giữ hàng 30 phút; hết 30 phút tiến trình nền chỉ tự huỷ sang Hết giờ giữ chỗ những đơn chưa có khoản tiền nào về. Đơn Giữ chỗ đã có ít nhất một khoản tiền thật khớp mã đơn nhưng còn thiếu (loại khoản Chuyển thiếu, chưa hoàn và chưa có phiếu hoàn Chờ hoàn tiền / Đã hoàn tiền) sẽ không tự huỷ: trạng thái vẫn là Giữ chỗ, số ký trên lô FEFO và lượt mã vẫn giữ cho đơn.",
                    "Khối Cần chú ý và mốc khẩn 24 giờ: trên màn Tổng quan của Chủ vựa, khối Cần chú ý hiện dòng đỏ <N> đơn chuyển thiếu đang chờ xử lý kèm tối đa 10 đơn cũ nhất bên dưới (<Mã đơn> · thiếu <số tiền> · quá giờ <thời gian>, chỉ hiện mã đơn và số tiền, không lộ tên/SĐT/địa chỉ khách hay giá vốn). Nếu đơn đã quá hạn giữ chỗ từ 24 giờ trở lên, dòng đơn đổi sang chữ đỏ khẩn quá 24 giờ, cần xử lý ngay (chỉ nhắc khẩn trên màn hình, hệ thống không tự huỷ đơn). Tại thẻ Hàng chờ thanh toán, cột Đơn gắn nhãn vàng Đơn quá giờ, đang giữ kèm Thiếu <số tiền>; trên Chi tiết đơn, ô Còn giữ chỗ hiện Quá giờ, đang chờ xử lý tiền thiếu.",
                    "Khi khách chuyển bù đủ tổng đơn: Chủ vựa mở khoản tiền của đơn trong thẻ Hàng chờ thanh toán bấm nút Xác nhận đơn đủ tiền (trong hộp thoại Xác nhận đơn đã đủ tiền bấm Xác nhận đơn đủ <tổng tiền>; hoặc bấm Xác nhận đã nhận tiền trên đơn nếu ghi nhận tay theo sao kê) để xuất hoá đơn và chuyển đơn sang Đang xử lý.",
                    "Huỷ đơn thiếu tiền và lập phiếu hoàn: khi khách không chuyển bù (có thể làm ngay trên đơn Giữ chỗ đã nhận tiền thiếu mà không cần đợi hết 30 phút), Chủ vựa (hoặc Quản lý) mở trang Chi tiết đơn → bấm nút … (Thao tác khác) góc phải trên → chọn mục đỏ Huỷ và hoàn phần đã trả. Trong hộp thoại Huỷ và hoàn phần đã trả (báo Hàng giữ cho đơn sẽ được nhả. Hệ thống lập phiếu hoàn tiền <số đã nhận> chờ anh/chị chuyển trả.), chọn Lý do huỷ * (Khách không chuyển bù, Khách đổi ý, Không liên lạc được khách, Lý do khác), nhập Ghi chú nếu cần (tối đa 200 ký tự, không ghi SĐT/số tài khoản) rồi bấm nút đỏ Huỷ và lập phiếu hoàn tiền (nếu giao dịch gắn nhãn Nghi trùng, hệ thống nhắc đối chiếu sao kê ở Hàng chờ thanh toán trước). Đơn chuyển sang Đã huỷ, nhả hàng giữ chỗ và tự sinh Phiếu hoàn tiền trạng thái Chờ hoàn tiền chờ Chủ vựa chuyển khoản trả khách.",
                    "Khách thấy gì trên trang đơn Shop: khách không có nút tự huỷ đơn hay nút tự báo đã chuyển tiền trên Shop. Khi đơn chuyển thiếu đã qua 30 phút giữ chỗ, trang tra cứu đơn trên Shop ẩn đồng hồ đếm ngược, ẩn mã QR và ẩn thông tin người nhận; hiện nhãn Đã nhận một phần tiền, tiêu đề Cá Về đã nhận một phần tiền, câu Đơn còn thiếu <số tiền thiếu>. Hàng vẫn được giữ cho bạn. Cá Về sẽ gọi để hướng dẫn chuyển bù hoặc hoàn lại phần đã chuyển. Cần gấp, gọi <số gọi>., bảng Tổng tiền đơn / Đã nhận / Còn thiếu và nút Gọi <số gọi> (hoặc Liên hệ chúng tôi) cùng Tiếp tục mua.",
                ),
            ),
            SectionSpec(
                number="5.4",
                title="Gọi xác nhận đơn theo kịch bản chuẩn và đẩy phiếu sang kho soạn hàng",
                who="Nhân viên gọi xác nhận (Quản lý/Chủ xử lý tab Cần quyết định)",
                when="Ngay khi đơn vừa thanh toán xuất hiện trong hàng chờ Chờ gọi hoặc đến giờ Hẹn gọi lại",
                description="Xem mẫu kịch bản gọi đầu ca, mở đơn chờ gọi (hệ thống tự giữ đơn 5 phút chống hai người gọi trùng), ghi kết quả Đã xác nhận kèm dặn dò giao hàng không chứa SĐT để đẩy phiếu sang kho đóng gói.",
                session_name="e7_confirmation",
            ),
            SectionSpec(
                number="5.5",
                title="Điều phối giao hàng: soạn theo lô FEFO, phân người giao, in tem và quét mã tem",
                who="Quản lý, Nhân viên kho",
                when="Khi phiếu giao chuyển sang Đang soạn hàng tại bàn đóng gói của kho lạnh",
                description="Lấy hàng đúng mã lô FEFO hệ thống chỉ định, phân công nhân viên giao theo tải công việc, in tem dán thùng (chỉ hiện 4 số cuối SĐT khách), bấm Đã đóng gói và dùng màn Quét mã tem để mở nhanh phiếu.",
                session_name="e8_deliveries",
            ),
            SectionSpec(
                number="5.6",
                title="Việc giao của tôi trên điện thoại: nhận thùng lên xe, gọi khách và xác nhận hoàn tất",
                who="Nhân viên giao hàng",
                when="Khi nhân viên giao nhận thùng hàng tại cửa kho và di chuyển giao tận nhà cho khách",
                description="Thao tác một chạm ngoài trời trên màn hình điện thoại: nhận hàng từ nhóm Chờ lấy hàng sang Đang giao (lúc này nút Gọi khách mới mở và luôn nhắc không thu thêm tiền), báo thất bại có lý do hoặc xác nhận Đã giao xong.",
                session_name="e8b_my_deliveries",
            ),
        ),
        rules=(
            RuleItem("BR-BH-37", "Tạm ngưng nhận đơn Shop: Chủ và Quản lý bật/tắt ở đầu màn Tổng quan với 5 lý do cố định (không chữ tự do), lưu Nhật ký hoạt động và có hiệu lực ngay không chờ bộ nhớ đệm. Khi tạm ngưng, khách vẫn xem hàng và giữ giỏ nhưng không tạo được đơn mới (Shop hiện thông báo kèm số gọi từ cấu hình cửa hàng và phân biệt rõ với lỗi hệ thống); đơn đã đặt từ trước vẫn thanh toán, gọi xác nhận và giao như thường."),
            RuleItem("BR-BH-03", "Đơn mới đặt giữ hàng 30 phút: hết giờ chỉ tự huỷ đơn chưa có khoản tiền nào về. Đơn đã có ít nhất một khoản tiền khớp đơn nhưng còn thiếu (chuyển thiếu) thì không tự huỷ mà tiếp tục giữ hàng, hiện ở Cần chú ý (quá 24 giờ ghi khẩn) và Hàng chờ thanh toán; khách bù đủ thì Chủ xác nhận đơn đủ tiền, khách không bù thì Chủ/Quản lý bấm Huỷ và hoàn phần đã trả để nhả hàng và lập phiếu hoàn (BR-BH-28). Đơn tự huỷ trước ngày áp luật không khôi phục."),
            RuleItem("BR-BH-06", "Một dòng đơn có thể lấy từ nhiều lô; hệ thống bắt buộc lưu bảng phân bổ từng dòng ↔ mã lô ↔ số ký ↔ giá vốn để tính chuẩn lãi lỗ. Đơn quá hạn giữ chỗ chưa có khoản tiền nào về được tiến trình nền nhả kho và nhả lượt mã an toàn, không lặp (BR-BH-04, BR-DM-20)."),
            RuleItem("BR-TT-02", "Thông báo biến động số dư từ bên thứ ba bắt buộc đi qua cổng tiếp nhận riêng (FastAPI adapter) rồi mới gọi API nội bộ, không nối thẳng vào lõi hệ thống."),
            RuleItem("BR-TT-03", "Xử lý thông báo thanh toán luôn chống trùng lặp (idempotent) theo mã giao dịch ngân hàng để cổng thanh toán gửi lại nhiều lần cũng không cộng tiền hai lần."),
            RuleItem("BR-TT-06", "Doanh thu và giá vốn theo lô phân bổ được ghi nhận ngay tại thời điểm xác nhận thanh toán đủ tiền về tài khoản, không chờ tới lúc giao xong (kèm BR-BH-21)."),
            RuleItem("BR-TT-04", "Khoản chuyển thiếu khớp mã đơn chưa tự xuất hoá đơn mà nằm ở Hàng chờ thanh toán và giữ đơn không tự huỷ khi quá 30 phút (BR-BH-03); các khoản chuyển thừa, sai nội dung hoặc tiền về sau khi đơn không có tiền đã tự huỷ (BR-TT-05) cũng vào Hàng chờ thanh toán và không tự kích hoạt lại đơn. Chỉ Chủ vựa đối chiếu sao kê để gắn đơn, xác nhận đơn đủ tiền, xác nhận tay hoặc ghi tay tiền về muộn (BR-TT-07, BR-TT-18)."),
            RuleItem("BR-GH-01", "Người giao trên mỗi phiếu là nhân viên nội bộ có hồ sơ số điện thoại liên hệ để điều phối trong khu vực giao hàng."),
            RuleItem("BR-GH-03", "Khối lượng xuất kho khi soạn đơn bằng đúng số ký khách đã đặt trên từng dòng phiếu; chênh lệch hao hụt thực tế được theo dõi qua kiểm kê định kỳ (BR-KK-06)."),
            RuleItem("Tem giao hàng", "Tem in dán thùng hàng giao cho khách chỉ hiển thị 4 số cuối số điện thoại người nhận (dạng xxxxxx4567) để bảo vệ thông tin cá nhân trên đường vận chuyển (nguồn: doc/decisions.md 10/10)."),
            RuleItem("BR-GH-06", "Nhân viên giao chỉ nhìn thấy và chỉ cập nhật được trạng thái của các phiếu giao gán cho mình; không sửa được dòng hàng và không xem được giá vốn."),
            RuleItem("SR-PII-02", "Trên màn hình của Nhân viên giao, số điện thoại khách ẩn lúc phiếu đang chờ lấy hàng và dữ liệu khách tự ẩn lại sau 7 ngày kể từ ngày giao xong hoặc huỷ phiếu (nguồn: hồ sơ doc/features/2026-10-01-pham-vi-du-lieu-khach/)."),
            RuleItem("BR-GH-04", "Giao thất bại là trạng thái tạm có đếm số lần thử (sau 2 lần hệ thống nhắc Quản lý/Chủ quyết định giao lại hay huỷ); một phiếu giao chỉ có một kết cục cuối cùng, phiếu của đơn đã huỷ sẽ chặn mọi thao tác giao tiếp (BR-GH-24)."),
            RuleItem("BR-GH-05", "Xác nhận Đã giao xong là điểm không thể quay lui; ngay khi phiếu giao cuối cùng của đơn hoàn tất, Hệ thống tự động chuyển đơn hàng sang Hoàn tất trong cùng giao dịch (BR-BH-18)."),
        ),
    ),
    # =========================================================================
    # CHƯƠNG 6 — SAU BÁN (HUỶ ĐƠN, HOÀN TIỀN, KHÁCH HÀNG & BÁO CÁO LÃI LỖ)
    # =========================================================================
    ChapterSpec(
        index=6,
        code="ch6",
        aliases=("6", "ch6", "after-sales", "6-after-sales"),
        title="Sau bán",
        who="Quản lý hoặc Chủ huỷ đơn và lập phiếu hoàn tiền; chỉ Chủ chuyển khoản hoàn tiền và xem Báo cáo lãi lỗ; Chủ, Quản lý và Gọi xác nhận tra cứu khách theo phạm vi quyền",
        when="Khi phát sinh đơn đã trả tiền cần huỷ/hoàn tiền, khi chăm sóc lịch sử mua của khách quen và cuối ngày/cuối tháng khi Chủ đối chiếu lãi lỗ",
        overview=(
            "Tiền khách quét VietQR đi thẳng vào tài khoản ngân hàng của vựa nên hệ thống không tự động bắn tiền ra: "
            "khi phát sinh huỷ đơn đã thu tiền hoặc thiếu hàng một phần, Quản lý lập phiếu hoàn ngay để ghi nhận khoản "
            "cần trả, còn Chủ vựa trực tiếp chuyển khoản trên ứng dụng ngân hàng rồi nhập mã giao dịch xác nhận. "
            "Chương này cũng hướng dẫn cách tra cứu danh bạ khách hàng tuân thủ bảo vệ dữ liệu cá nhân và cách Chủ "
            "vựa đọc Báo cáo giá vốn & lãi lỗ theo tháng và theo lô."
        ),
        mermaid="""flowchart TD
  A["Đơn đã thu tiền bị huỷ hoặc thiếu món một phần"] --> B["Kho tự hoàn hàng về lô gốc, Hệ thống lập phiếu trừ doanh thu"]
  B --> C["Quản lý hoặc Chủ lập Phiếu hoàn tiền ở trạng thái Chờ hoàn"]
  C --> D["Chủ vựa chuyển khoản trả khách trên ứng dụng ngân hàng"]
  D --> E{"Ngân hàng chuyển thành công?"}
  E -- "Bị trả lại hoặc sai tài khoản" --> F["Báo chuyển thất bại, liên hệ khách kiểm lại rồi thử lại"]
  E -- "Thành công" --> G["Chủ nhập mã giao dịch ngân hàng, bấm Xác nhận đã hoàn tiền"]
  F --> D
  G --> H["Lưu vết Nhật ký hoạt động, trừ vào kỳ phát sinh hoàn"]
  H --> I["Cuối kỳ: Chủ xem Báo cáo lãi lỗ theo tháng và đối chiếu từng lô"]
""",
        sections=(
            SectionSpec(
                number="6.1",
                title="Theo dõi đơn đã huỷ và xác nhận chuyển khoản hoàn tiền trả khách",
                who="Quản lý hoặc Chủ lập phiếu hoàn; chỉ Chủ vựa xác nhận tiền đã hoàn",
                when="Ngay sau khi huỷ đơn đã thanh toán, giao hàng thiếu một phần hoặc có khoản tiền chuyển nhầm/về muộn sau khi đơn tự huỷ",
                description="Kiểm tra lý do huỷ và khối Hoàn tiền trên đơn, mở thẻ Phiếu hoàn tiền tập trung để lọc các khoản Chờ hoàn/Thất bại, và nhập mã giao dịch chuyển khoản ngân hàng để khép phiếu hoàn (không lưu số tài khoản khách).",
                session_name="e9_pending_refunds",
            ),
            SectionSpec(
                number="6.2",
                title="Tra cứu danh bạ khách hàng, ghi chú chăm sóc và quy tắc che dữ liệu cá nhân",
                who="Chủ vựa, Quản lý (Nhân viên gọi xác nhận và Giao hàng bị giới hạn theo phạm vi công việc)",
                when="Khi cần xem lịch sử mua hàng, số đơn huỷ hoặc cập nhật khung giờ/địa chỉ nhận hàng quen thuộc của khách",
                description="Tìm khách chống quét danh bạ (phải gõ từ 4 chữ số trở lên, không lộ SĐT trên URL), cập nhật ghi chú phục vụ giao hàng trên trang không gắn AI, và kiểm tra cơ chế che SĐT ngoài phạm vi từng nhóm vai trò.",
                session_name="e10_customers",
            ),
            SectionSpec(
                number="6.3",
                title="Xem báo cáo giá vốn, cấu thành lãi theo tháng và lãi lỗ thực của từng lô",
                who="Chỉ Chủ vựa",
                when="Cuối mỗi tuần, cuối tháng hoặc sau khi chốt xong các lô hải sản đã bán hết",
                description="Chọn tháng báo cáo để so sánh doanh thu, giá vốn, hoàn tiền với tháng trước và bấm mở chi tiết từng lô để đối chiếu doanh thu thực thu trừ chi phí mua cộng chi phí phụ, tách riêng phần hao hụt/hàng hỏng tham khảo.",
                session_name="e15_profit_report",
            ),
        ),
        rules=(
            RuleItem("BR-HT-01", "Phiếu hoàn tiền là chứng từ độc lập (hỗ trợ hoàn toàn phần hoặc hoàn một phần khi thiếu món trong lúc đơn vẫn giao phần còn lại, BR-HT-02, BR-BH-20); tổng tiền các lần hoàn không bao giờ vượt số tiền đã thực thu của đơn (BR-HT-04)."),
            RuleItem("BR-HT-05", "Kho và tiền là hai sổ tách biệt: hoàn kho về lô gốc diễn ra ngay thời điểm huỷ đơn, không chờ tiền đã chuyển trả xong hay chưa."),
            RuleItem("BR-HT-07", "Tách đôi quyền hoàn tiền: Quản lý được quyền Lập phiếu hoàn để ghi nhận ngay cho khách không phải chờ, nhưng chỉ Chủ vựa có quyền Xác nhận đã hoàn tiền và bắt buộc phải nhập mã giao dịch chuyển khoản ngân hàng (BR-HT-03, BR-HT-08)."),
            RuleItem("BR-HT-06", "Khi huỷ đơn đã thanh toán, Hệ thống tự lập phiếu trừ doanh thu (BR-HT-10) ghi vào đúng kỳ phát sinh huỷ; các khoản hoàn tiền cũng ghi vào kỳ xác nhận hoàn (BR-BC-03) để số liệu báo cáo các tháng đã qua không bao giờ bị sửa lùi."),
            RuleItem("BR-HT-12", "Trên trang đơn công khai của Shop, đơn đã trả tiền bị huỷ chỉ hiện nhãn lý do chuẩn, số tiền phần bị huỷ và thông báo Cá Về sẽ gọi lại xử lý kèm đường dẫn chính sách; tuyệt đối không lộ tiến độ nội bộ của phiếu hoàn."),
            RuleItem("BR-BC-01", "Doanh thu và giá vốn theo phân bổ lô được ghi nhận cùng thời điểm xác nhận thanh toán (BR-BC-02); báo cáo lãi lỗ khoá riêng cho quyền Xem báo cáo lãi lỗ của Chủ vựa."),
            RuleItem("BR-BC-04", "Lãi/lỗ theo lô là nguồn sự thật = doanh thu thực thu từ lô (đã trừ phiếu trừ doanh thu và phân bổ giảm mã nếu có) trừ (giá mua + chi phí phụ − tiền nhà cung cấp hoàn). Hao hụt kiểm kê và hàng hỏng huỷ bỏ được hiện riêng để theo dõi, không cộng thêm vào chi phí vì đã nằm sẵn trong tiền mua lô ban đầu."),
        ),
    ),
    # =========================================================================
    # CHƯƠNG 7 — PHỤ LỤC
    # =========================================================================
    ChapterSpec(
        index=7,
        code="ch7",
        aliases=("7", "ch7", "appendix", "7-appendix"),
        title="Phụ lục",
        who="Toàn bộ nhân sự nội bộ dùng để tra nhanh khi gặp trạng thái lạ hoặc thắc mắc quy trình",
        when="Tra cứu bất cứ lúc nào trong ca trực khi cần đối chiếu ý nghĩa trạng thái đơn, phân công quyền hạn hoặc xử lý tình huống ngoại lệ",
        overview=(
            "Phụ lục tổng hợp bảng tra cứu nhanh trạng thái của các chứng từ quan trọng nhất (Đơn hàng, Phiếu giao, "
            "Khoản tiền, Phiếu hoàn, Lô hàng), ma trận vai trò × việc chính được phép làm và giải đáp các câu hỏi "
            "thường gặp trong vận hành hằng ngày tại vựa Cá Về."
        ),
        mermaid="""flowchart LR
  A["Gặp thắc mắc khi vận hành"] --> B{"Cần tra cứu gì?"}
  B -- "Ý nghĩa nhãn trạng thái" --> C["Xem mục 7.1: Bảng trạng thái chứng từ"]
  B -- "Ai có quyền bấm nút xử lý" --> D["Xem mục 7.2: Bảng vai trò và việc chính"]
  B -- "Tình huống thực tế ngoài luồng" --> E["Xem mục 7.3: Câu hỏi thường gặp"]
""",
        tables=(
            ReferenceTable(
                title="7.1a. Bảng trạng thái Đơn hàng (SalesOrder)",
                note="Nguồn: doc/thuat-ngu-va-trang-thai.md mục 2.1 và doc/business-process-spec.md mục 7.2.",
                headers=("Nhãn trên ERP", "Nhãn khách thấy trên Shop", "Ý nghĩa vận hành", "Bước chuyển tiếp theo"),
                rows=(
                    (
                        "Giữ chỗ",
                        "Chờ thanh toán (hoặc Đã nhận một phần tiền khi chuyển thiếu quá giờ)",
                        "Khách vừa đặt đơn, kho đã khoá số ký trên lô FEFO và giữ lượt mã giảm giá trong 30 phút chờ chuyển khoản.",
                        "Tiền về khớp đủ -> sang Đang xử lý; đã nhận một phần tiền chuyển thiếu -> quá 30 phút vẫn giữ hàng chờ xử lý bù hoặc huỷ hoàn; quá 30 phút chưa có khoản tiền nào -> tự động huỷ và nhả hàng.",
                    ),
                    (
                        "Đang xử lý",
                        "Đang xử lý (kèm bước giao chi tiết)",
                        "Đã nhận đủ tiền, đã xuất hoá đơn bán và trừ tồn kho; đơn đang đi qua các bước gọi xác nhận, soạn hàng, đi giao.",
                        "Phiếu giao cuối cùng hoàn tất -> tự sang Hoàn tất; Chủ/Quản lý huỷ trước khi giao -> sang Đã huỷ.",
                    ),
                    (
                        "Hoàn tất",
                        "Hoàn tất",
                        "Người giao đã trao hàng tận tay khách và xác nhận hoàn tất mọi phiếu giao của đơn.",
                        "Trạng thái kết thúc (không huỷ đơn được nữa; nếu thiếu/hỏng món thì lập Phiếu hoàn tiền).",
                    ),
                    (
                        "Hết giờ giữ chỗ",
                        "Đã huỷ vì quá giờ thanh toán",
                        "Đơn giữ chỗ quá 30 phút thanh toán mà chưa nhận được khoản tiền nào; hệ thống đã tự nhả số ký giữ chỗ và lượt mã.",
                        "Nếu sau đó tiền khách mới chuyển về muộn -> khoản tiền vào Hàng chờ thanh toán để Chủ xử lý hoàn hoặc gắn đơn mới.",
                    ),
                    (
                        "Đã huỷ",
                        "Đã huỷ",
                        "Đơn đã thanh toán được Chủ/Quản lý huỷ có lý do chuẩn (hoặc tự huỷ do không liên lạc được khách), hoặc đơn giữ chỗ đã chuyển thiếu được bấm Huỷ và hoàn phần đã trả.",
                        "Đơn đã thanh toán: hoàn kho về lô gốc, sinh phiếu trừ doanh thu và lập Phiếu hoàn tiền. Đơn giữ chỗ chuyển thiếu: nhả giữ chỗ lô và tự lập Phiếu hoàn tiền phần đã nhận.",
                    ),
                ),
            ),
            ReferenceTable(
                title="7.1b. Bảng trạng thái Phiếu giao hàng, Khoản tiền, Phiếu hoàn và Lô kho",
                note="Nguồn: doc/thuat-ngu-va-trang-thai.md mục 2.1 – 2.3.",
                headers=("Chứng từ", "Các trạng thái theo trình tự", "Ai chuyển trạng thái", "Điểm cần lưu ý"),
                rows=(
                    (
                        "Phiếu giao hàng",
                        "Chờ xác nhận → Soạn hàng → Chờ lấy hàng → Đang giao → Hoàn tất / Giao thất bại / Đã huỷ theo đơn",
                        "Gọi xác nhận → Nhân viên kho đóng gói → Nhân viên giao nhận hàng và giao",
                        "Đơn đang ở chặng Đang giao trên đường thì không bấm huỷ đơn trực tiếp được (phải báo giao thất bại mang hàng về kho trước).",
                    ),
                    (
                        "Khoản tiền về",
                        "Khớp (tự xong) · Thiếu tiền / Chuyển thừa / Về sau khi đơn tự huỷ / Không khớp đơn (Chờ xử lý → Đã xử lý)",
                        "Hệ thống tự khớp qua cổng; các khoản lệch chỉ Chủ vựa xử lý",
                        "Chủ đối chiếu sao kê ngân hàng để chọn Gắn vào đơn, Xác nhận đơn (khách đã bù) hoặc Lập phiếu hoàn.",
                    ),
                    (
                        "Phiếu hoàn tiền",
                        "Chờ hoàn → Đã hoàn (hoặc Thất bại → thử lại về Chờ hoàn)",
                        "Quản lý hoặc Chủ lập phiếu; chỉ Chủ vựa xác nhận Đã hoàn",
                        "Bắt buộc nhập mã giao dịch chuyển khoản ngân hàng khi xác nhận Đã hoàn; không lưu số tài khoản khách.",
                    ),
                    (
                        "Lô hàng (Batch)",
                        "Nháp → Đang bán → Cận hạn (≤ 14 ngày) → Hết hàng / Quá hạn → Đã huỷ → Đã chốt",
                        "Nhập lô sinh Nháp → Quản lý/Chủ Mở bán → Hệ thống quét hạn → Chủ Chốt lô",
                        "Lô Quá hạn tự loại khỏi tồn bán ngay lập tức; lô Đã chốt khoá vĩnh viễn mọi con số.",
                    ),
                ),
            ),
            ReferenceTable(
                title="7.2. Bảng ma trận Vai trò × Việc chính được phép làm",
                note="Nguồn: doc/business-process-spec.md mục 1.4 – 1.6 và doc/thuat-ngu-va-trang-thai.md mục 1.9. Dấu ✓ = có mặc định; (uỷ) = Chủ có thể bật uỷ quyền trên màn Phân quyền; — = không có quyền.",
                headers=("Công việc / Quyền hạn", "Chủ", "Quản lý", "NV kho", "NV gọi xác nhận", "NV giao"),
                rows=(
                    ("Xem màn Tổng quan vận hành", "✓", "✓", "✓ (ẩn cột giá vốn)", "—", "—"),
                    ("Tạm ngưng và mở lại nhận đơn trên Shop", "✓", "✓", "— (chỉ thấy dải báo)", "—", "—"),
                    ("Thêm/sửa nhóm hàng, mặt hàng, đặt giá niêm yết, nhập Excel", "✓", "(uỷ sửa giá)", "Chỉ xem món", "—", "—"),
                    ("Đặt giá khuyến mãi Hot deal & kết thúc sớm", "✓", "(uỷ theo sửa giá)", "—", "—", "—"),
                    ("Tạo, sửa, tắt mã giảm giá công khai", "✓", "(uỷ)", "—", "—", "—"),
                    ("Soạn và đăng trang chính sách, banner, bài Góc bếp (CMS)", "✓", "✓", "—", "—", "—"),
                    ("Ghi nhận phiếu nhập lô tại cảng", "✓", "✓", "✓ (sửa phiếu mình trong ngày)", "—", "—"),
                    ("Ghi nhận chi phí mua (đá, vận chuyển) & xem giá vốn", "✓ (độc quyền)", "—", "—", "—", "—"),
                    ("Mở bán lô Nháp lên Shop", "✓", "✓", "—", "—", "—"),
                    ("Đếm kiểm kê kho / Duyệt phiếu kiểm kê", "✓ / ✓ (khác người đếm)", "✓ / ✓ (khác người đếm)", "✓ / —", "—", "—"),
                    ("Lập phiếu hàng hoàn về kho / Duyệt tái nhập hoặc huỷ", "✓ / ✓", "✓ / ✓", "✓ / —", "—", "✓ / —"),
                    ("Chốt lô đã bán hết & xem Báo cáo lãi lỗ", "✓ (độc quyền)", "—", "—", "—", "—"),
                    ("Gọi xác nhận đơn mới thanh toán", "✓", "✓", "—", "✓", "—"),
                    ("Quyết định đơn không liên lạc được khách", "✓", "✓", "—", "—", "—"),
                    ("Soạn hàng, in tem dán thùng / Phân công người giao", "✓ / ✓", "✓ / ✓", "✓ / —", "In tem / —", "—"),
                    ("Cập nhật giao hàng trên điện thoại (Việc giao của tôi)", "✓", "✓", "—", "—", "✓ (chỉ phiếu mình)"),
                    ("Xác nhận thanh toán thủ công & xử lý Hàng chờ thanh toán", "✓ (độc quyền)", "—", "—", "—", "—"),
                    ("Huỷ đơn đã thanh toán / Huỷ đơn chuyển thiếu & lập Phiếu hoàn tiền", "✓", "✓", "—", "—", "—"),
                    ("Xác nhận đã chuyển khoản hoàn tiền (nhập mã GD)", "✓ (độc quyền)", "—", "—", "—", "—"),
                    ("Xem danh bạ Khách hàng chung", "✓", "✓", "—", "Chỉ đơn đang gọi", "Chỉ phiếu đang giao"),
                    ("Quản lý nhân sự, phân quyền & xem Nhật ký hoạt động", "✓ (độc quyền)", "—", "—", "—", "—"),
                ),
            ),
        ),
        faqs=(
            # -----------------------------------------------------------------
            # Nhóm 1: Mặt hàng và hiện trên web
            # -----------------------------------------------------------------
            FaqItem(
                group="Mặt hàng và hiện trên web",
                question="1. Vì sao món hoặc nhóm hàng không hiện trên web?",
                answer=(
                    "Cửa hàng trực tuyến (Shop) chỉ tải lên những mặt hàng và nhóm hàng thoả đủ điều kiện hiển thị của "
                    "bộ lọc danh mục công khai. Khi vừa thêm nhóm hoặc thêm món mới mà mở web chưa thấy, anh chị rà lần lượt "
                    "4 điều kiện và cách sửa tương ứng dưới đây:"
                ),
                checklist=(
                    "Món phải bật Đang kinh doanh: bộ lọc danh mục Shop chỉ lấy các mặt hàng đang bật kinh doanh. Cách kiểm và sửa trong ERP: mở Danh mục & giá → thẻ Mặt hàng → đổi bộ lọc Trạng thái sang Mọi trạng thái (hoặc Đang ẩn) để tìm món. Nếu đang tạo món mới, bật công tắc Đang kinh doanh trước khi bấm Lưu mặt hàng; nếu món đã có nhưng đang gắn nhãn Đang ẩn, Chủ vựa bấm tên món mở trang chi tiết → bấm nút … ở góc phải trên → chọn Hiện lại trên Shop (dòng Bán trên Shop sẽ chuyển thành Đang hiện).",
                    "Món phải có giá bán đã tới ngày áp dụng hôm nay HOẶC để trạng thái Sắp có: biểu mẫu Thêm mặt hàng chưa có ô nhập giá bán nên món mới ở trạng thái mặc định Đang bán sẽ chưa hiện cho tới khi được đặt giá; đồng thời hộp Đặt giá mới mặc định gán ô Áp dụng từ là ngày mai nên nếu giữ nguyên thì sang ngày mai món mới lên web. Cách sửa trong ERP: mở trang chi tiết món → bấm Đặt giá mới → nhập Giá bán và chỉnh ô Áp dụng từ về ngày hôm nay rồi bấm Lưu giá mới (kiểm tra thêm ô Áp dụng đến của giá cũ chưa bị quá hạn). Trường hợp món chưa chốt giá hoặc chưa mở bán ngay, tại dòng Trạng thái bán bấm Đổi trạng thái bán → chọn Sắp có → bấm Lưu trạng thái bán.",
                    "Nhóm hàng không có món nào hiện thì tự ẩn, nhóm cha hiện khi nhóm con có món: trên ERP không có nút bật/tắt nhóm riêng. Nhóm con cấp 2 (như Cá, Hải sản, Combo) chỉ hiện khi bản thân nhóm đó có ít nhất 1 món thoả hai điều kiện trên; nhóm cha cấp 1 (như Tươi sống) tự động hiện khi chính nhóm cha hoặc bất kỳ nhóm con nào bên dưới có ít nhất 1 món hiện trên web. Cách sửa trong ERP: mở Danh mục & giá → thẻ Nhóm hàng kiểm tra cột Nhóm cha và Thứ tự, sau đó chuyển sang thẻ Mặt hàng lọc theo nhóm đó để thêm món vào nhóm hoặc đặt giá áp dụng từ hôm nay (hoặc chuyển sang Sắp có) cho ít nhất 1 món trong nhóm.",
                    "Tồn kho và ảnh chụp không làm món biến mất khỏi web: dù món chưa nhập lô nào, lô vừa nhập còn ở trạng thái Nháp chưa mở bán, lô đã quá hạn hay tồn khả dụng còn dưới mức tối thiểu, món vẫn hiện trên web — hệ thống chỉ đổi nhãn mức tồn sang Hết hàng (đặt cuối danh sách kèm nút Liên hệ chúng tôi). Chưa tải ảnh cũng không làm ẩn món. Muốn món chuyển từ Hết hàng sang Còn hàng, vào Mua hàng lập phiếu nhập lô rồi sang Kho & lô bấm Mở bán lô.",
                ),
                example=(
                    "Nhóm Ngâm tương mới tạo, các hũ ngâm tương tự làm chưa hoàn tất hồ sơ tự công bố an toàn thực phẩm nên chưa bán ngay được. "
                    "Chủ vựa tạo món hũ trong nhóm Ngâm tương, bật Đang kinh doanh và đặt Trạng thái bán là Sắp có: món sẽ hiện ngay trên web với nhãn Sắp có "
                    "(ẩn giá bán, ẩn nút thêm vào giỏ, chặn đặt đơn) và giữ cho nhóm Ngâm tương luôn hiển thị trên thanh danh mục Shop."
                ),
                figures=(
                    FaqFigure(
                        rel_image="img/ch1/1_4-step-08.png",
                        alt="Màn hình chi tiết mặt hàng trên ERP với nhãn Đang kinh doanh, Bán trên Shop, Trạng thái bán, nút Đặt giá mới và nút thao tác khác",
                        caption="Màn hình Danh mục & giá › Chi tiết mặt hàng trong ERP: kiểm tra chip Đang kinh doanh, dòng Bán trên Shop (Đang hiện), nút Đổi trạng thái bán (Đang bán / Sắp có), nút … góc phải trên (Hiện lại trên Shop) và nút Đặt giá mới.",
                    ),
                    FaqFigure(
                        rel_image="img/ch1/1_4-step-09.png",
                        alt="Hộp thoại Đặt giá mới trong ERP với ô Giá bán và ô Áp dụng từ mặc định ngày mai",
                        caption="Hộp thoại Đặt giá mới trong ERP: ô Áp dụng từ mặc định là ngày mai để giữ ổn định giá trong ngày; muốn món hiện lên web ngay hôm nay thì đổi ô Áp dụng từ về ngày hôm nay rồi bấm Lưu giá mới.",
                    ),
                ),
                source=(
                    "BR-DM-02, BR-BH-23 (doc/business-process-spec.md); "
                    "BR-DM-09 (hồ sơ doc/features/2026-09-26-anh-mat-hang/01-analysis.md:99,128); "
                    "BR-DM-34, BR-DM-35 (hồ sơ doc/features/2026-12-12-shop-category-rename/01-analysis.md:215-216 và 02-stories.md CR-2, CR-11); "
                    "mã nguồn backend/apps/catalog/items/shop_api.py:120-206 (_build_group_tree, ShopCatalogView) và "
                    "backend/apps/catalog/pricing/selling.py:32-37,86-148 (_list_rate_on, selling_prices)."
                ),
            ),
            FaqItem(
                group="Mặt hàng và hiện trên web",
                question="2. Vì sao trong kho vẫn còn 0,4 kg cá thu mà trên Shop khách lại thấy báo Hết hàng?",
                answer=(
                    "Mặt hàng thường bán lẻ theo ký trên Shop có mức đặt tối thiểu 0,5 kg theo bước 0,5 kg (còn combo hoặc hũ đặt theo số nguyên từ 1). "
                    "Khi tổng tồn khả dụng của các lô đang bán nhỏ hơn mức đặt tối thiểu 0,5 kg (hoặc một thành phần của combo không đủ định mức để ghép trọn 1 bộ), "
                    "Shop tự hiển thị Hết hàng để khách không gặp lỗi lúc thanh toán. Phần đuôi lô lẻ dưới 0,5 kg được xử lý bán ngoài cửa hàng trực tuyến hoặc điều chỉnh qua phiếu kiểm kê."
                ),
                source=(
                    "BR-BH-22, BR-BH-23, BR-DM-06 (doc/business-process-spec.md); doc/decisions.md mục 2026-11-14; "
                    "mã nguồn backend/apps/catalog/items/services.py (stock_level, sellable_qty)."
                ),
            ),
            FaqItem(
                group="Mặt hàng và hiện trên web",
                question="3. Vì sao khi lưu tên món, mô tả, quy cách hoặc câu mô tả nhóm hàng hệ thống báo lỗi chặn chữ công khai?",
                answer=(
                    "Mọi ô chữ hiển thị công khai trên Shop (tên mặt hàng, mô tả, ghi chú ngắn, quy cách, bảo quản, nguồn hàng và câu mô tả nhóm hàng) "
                    "đều đi qua bộ lọc an toàn thông tin trước khi lưu. Hệ thống tự từ chối nếu phát hiện chuỗi số dài giống số điện thoại, con số giá tiền "
                    "(giá bán phải đặt ở Bảng giá), mã lô, ngày nhập lô, số hiệu tàu cá hoặc nhà cung cấp, từ khoá giá vốn, hoặc các cụm từ quảng cáo cấm như "
                    "'rẻ nhất', 'giá sốc nhất thị trường', 'giá gốc', 'xả kho', 'cận hạn'. Riêng món ở trạng thái Sắp có còn chặn thêm các từ cam kết công dụng hoặc an toàn "
                    "('an toàn', 'sạch', 'đạt chuẩn', 'đã kiểm nghiệm', 'tốt cho sức khoẻ', 'chữa', 'bổ'). Anh chị xoá phần chữ vi phạm rồi bấm lưu lại."
                ),
                source=(
                    "BR-DM-25 (doc/business-process-spec.md); Bất biến 1 & 9 (AGENTS.md); "
                    "BR-DM-36 (hồ sơ doc/features/2026-12-12-shop-category-rename/01-analysis.md:136,155,217 và 02-stories.md L9, CR-1-AC10, CR-11-AC8); "
                    "mã nguồn backend/apps/catalog/items/public_text.py:28-83."
                ),
            ),
            FaqItem(
                group="Mặt hàng và hiện trên web",
                question="4. Nhập danh sách mặt hàng từ file Excel có làm thay đổi số ký tồn kho không, và nếu file có một dòng lỗi thì sao?",
                answer=(
                    "Tính năng Nhập từ Excel trong màn Danh mục & giá chỉ tạo món mới hoặc cập nhật thông tin mặt hàng và giá bán niêm yết theo cột Mã hàng, "
                    "tuyệt đối không đụng tới số ký tồn kho hay danh sách lô hàng (món không có mặt trong file Excel vẫn được giữ nguyên). "
                    "Hệ thống luôn đọc kiểm tra toàn bộ file và mở màn Xem trước thay đổi (gắn cờ cảnh báo khi giá chênh lệch lớn hoặc nghi gõ thừa số 0); "
                    "nếu trong file có dù chỉ 1 dòng sai quy tắc, hệ thống báo rõ số dòng kèm hướng dẫn sửa và không ghi bất kỳ dòng nào để tránh lệch dữ liệu nửa chừng."
                ),
                source=(
                    "BR-DM-27, BR-DM-29, BR-DM-31, BR-DM-32 (doc/business-process-spec.md); doc/decisions.md mục 2026-11-14; "
                    "hồ sơ doc/features/2026-11-14-hang-ban-excel-dong-lanh/."
                ),
            ),
            # -----------------------------------------------------------------
            # Nhóm 2: Giá, khuyến mãi, Hot deal, mã giảm giá
            # -----------------------------------------------------------------
            FaqItem(
                group="Giá, khuyến mãi, Hot deal, mã giảm giá",
                question="5. Vì sao đặt giá khuyến mãi cho một món mà trên Shop chỉ hiện nhãn Hot deal chứ không gạch ngang giá cũ và không hiện % giảm?",
                answer=(
                    "Theo quy tắc pháp lý về minh bạch giá khuyến mãi, Shop chỉ gạch ngang giá cũ và tính % giảm (làm tròn xuống số nguyên) khi trong suốt 7 ngày liền "
                    "ngay trước ngày bắt đầu kỳ khuyến mãi, mặt hàng đó bán ổn định ở đúng một mức giá niêm yết duy nhất và không có đợt giảm giá nào khác phủ vào khoảng 7 ngày đó. "
                    "Nếu món vừa mới đổi giá niêm yết hoặc vừa chạy một kỳ giảm giá khác trong vòng 7 ngày trước đó, món vẫn vào mục Hot deal với giá giảm mới và hạn kết thúc "
                    "nhưng hệ thống tự ẩn giá gạch và % giảm."
                ),
                source=(
                    "BR-DM-38 (hồ sơ doc/features/2026-12-12-shop-category-rename/01-analysis.md:219 và 02-stories.md L4, L5, CR-7-AC4, CR-7-AC5); "
                    "mã nguồn backend/apps/catalog/pricing/selling.py:48-83 (_compare_at_for, _discount_percent_for) và "
                    "tham số PROMOTION_COMPARE_AT_DAYS trong backend/config/settings.py:431."
                ),
            ),
            FaqItem(
                group="Giá, khuyến mãi, Hot deal, mã giảm giá",
                question="6. Muốn kéo dài thêm vài ngày cho đợt Hot deal đang chạy mà không bị mất giá gạch thì làm cách nào?",
                answer=(
                    "Mở trang chi tiết mặt hàng trong ERP, cuộn tới mục Giá khuyến mãi, tại dòng kỳ khuyến mãi đang ở trạng thái Đang chạy bấm nút Sửa và gia hạn ô Tới ngày "
                    "(hoặc hạ thêm giá bán). Không bấm Kết thúc khuyến mãi rồi tạo kỳ mới liền kề, vì tạo kỳ mới sẽ làm khoảng 7 ngày liền trước có ngày bán theo giá giảm nên kỳ mới "
                    "không đủ điều kiện hiện giá gạch. Lưu ý kỳ đang chạy chỉ sửa được theo hướng có lợi hơn cho khách; muốn nâng giá trở lại thì bấm Kết thúc khuyến mãi và chọn lý do."
                ),
                source=(
                    "BR-DM-44 (hồ sơ doc/features/2026-12-12-shop-category-rename/01-analysis.md:225 và 02-stories.md L7, CR-5-AC11, CR-5-AC12, CR-5-AC14); "
                    "mã nguồn backend/apps/catalog/promotions/services.py:360-379,521-567."
                ),
            ),
            FaqItem(
                group="Giá, khuyến mãi, Hot deal, mã giảm giá",
                question="7. Khách mua món đang giảm giá Hot deal có áp thêm mã giảm giá được không, và vì sao đôi khi mức giảm của mã bị cắt bớt?",
                answer=(
                    "Khách vẫn nhập được 1 mã giảm giá công khai trên đơn có món Hot deal. Tuy nhiên hệ thống áp hai lớp chặn để không bán lỗ ngoài ý muốn: "
                    "(1) Mã giảm giá và chương trình ưu đãi tự động (thẻ Ưu đãi) không cộng dồn với nhau — hệ thống tự chọn một phương án có lợi hơn cho khách; "
                    "(2) Tổng toàn bộ số tiền giảm của cả đơn (gồm phần giảm Hot deal trên món cộng phần giảm từ mã hoặc ưu đãi) không vượt quá 50% tổng tiền hàng tính theo giá niêm yết. "
                    "Nếu vượt trần 50%, hệ thống giữ nguyên giá Hot deal và tự cắt phần vượt trên số tiền giảm của mã, đồng thời hiện câu giải thích rõ tại giỏ hàng."
                ),
                source=(
                    "BR-DM-08, BR-DM-17, BR-DM-18, BR-DM-21 (doc/business-process-spec.md); "
                    "BR-DM-40 (hồ sơ doc/features/2026-12-12-shop-category-rename/01-analysis.md:221 và 02-stories.md L6, CR-9); "
                    "doc/decisions.md mục 2026-10-10 và 2026-12-20; "
                    "mã nguồn backend/apps/sales/orders/discount_cap.py:19-28 và backend/config/settings.py:433."
                ),
            ),
            FaqItem(
                group="Giá, khuyến mãi, Hot deal, mã giảm giá",
                question="8. Mã giảm giá đang chạy có xoá hoặc hạ mức giảm được không, và đơn tự huỷ hết giờ giữ chỗ có làm mất lượt mã không?",
                answer=(
                    "Mã giảm giá không bao giờ xoá được để giữ lịch sử chứng từ. Khi mã đã bắt đầu chạy, Chủ vựa (hoặc Quản lý được uỷ quyền) chỉ sửa được theo hướng có lợi hơn cho khách "
                    "(tăng mức giảm, tăng tổng lượt dùng, kéo dài thời hạn); muốn dừng sớm hoặc đổi sang mức giảm thấp hơn thì vào màn Mã giảm giá bấm Tắt kèm lý do rồi tạo mã mới "
                    "(đơn đang trong hạn giữ chỗ vẫn hưởng mức giảm đã chốt). Mỗi đơn áp mã sẽ tạm giữ 1 lượt lúc tạo đơn; nếu quá 30 phút khách không chuyển khoản khiến đơn tự huỷ hết giờ giữ chỗ, "
                    "hệ thống tự động nhả lại lượt mã đó cho khách khác sử dụng."
                ),
                source=(
                    "BR-PQ-10, BR-DM-17, BR-DM-20, BR-DM-22, BR-DM-23 (doc/business-process-spec.md); doc/decisions.md mục 2026-10-10."
                ),
            ),
            # -----------------------------------------------------------------
            # Nhóm 3: Đơn và thanh toán
            # -----------------------------------------------------------------
            FaqItem(
                group="Đơn và thanh toán",
                question="9. Khách đã chuyển khoản nhưng quên ghi mã đơn hoặc chuyển sau khi hết 30 phút giữ chỗ thì xử lý thế nào?",
                answer=(
                    "Khi tạo đơn, hệ thống khoá số ký trên lô hạn sớm và giữ đơn trong 30 phút chờ thanh toán. Nếu quá 30 phút mà đơn chưa nhận được khoản tiền nào khớp mã đơn "
                    "(bao gồm trường hợp khách chuyển khoản quên/sai mã đơn nên tiền chưa gắn được vào đơn), hệ thống sẽ tự huỷ đơn sang Hết giờ giữ chỗ và nhả hàng về kho "
                    "(riêng đơn đã nhận được ít nhất một khoản tiền khớp mã đơn nhưng còn thiếu thì không tự huỷ — xem Câu 14). "
                    "Các khoản chuyển khoản quên/sai mã đơn, chuyển thừa hoặc tiền về muộn sau khi đơn đã tự huỷ đều nằm ở thẻ Hàng chờ thanh toán (trong mục Đơn & tiền) để chỉ Chủ vựa đối chiếu sao kê xử lý: "
                    "nếu đơn vẫn đang Giữ chỗ thì bấm Gắn vào đơn (đủ tiền đơn sẽ đi tiếp; còn thiếu thì đơn tiếp tục được giữ chờ xử lý); nếu đơn cũ đã tự huỷ hết giờ giữ chỗ thì "
                    "không khôi phục đơn cũ (vì hàng có thể đã bán cho khách khác) mà liên hệ khách đặt đơn mới hoặc bấm Lập phiếu hoàn tiền trả lại khách."
                ),
                source=(
                    "BR-BH-03, BR-BH-04, BR-TT-04, BR-TT-05, BR-TT-07, BR-TT-18 (doc/business-process-spec.md); doc/decisions.md mục 2026-12-27; "
                    "mã nguồn backend/config/settings.py:282 (SALES_ORDER_TTL_MINUTES) và "
                    "backend/apps/sales/orders/services.py:584,696-729 (cancel_unpaid_expired)."
                ),
            ),
            FaqItem(
                group="Đơn và thanh toán",
                question="10. Khách quen gọi điện hoặc nhắn Zalo nhờ đặt giúp, nhân viên có tạo đơn tay trực tiếp trong ERP được không?",
                answer=(
                    "Trong ERP không có chức năng tạo tay Đơn hàng hay Hoá đơn bán cho bất kỳ tài khoản nào (kể cả Chủ vựa) nhằm ngăn ghi doanh thu khống và đảm bảo mọi đơn đều đi qua "
                    "bước khoá lô tự động, ghi nhận đồng ý chính sách bảo mật và sinh mã VietQR chuẩn. Nhân viên hướng dẫn khách đặt nhanh trên Shop (hoặc thao tác trên trang Shop theo đúng thông tin "
                    "khách đọc rồi gửi mã VietQR của đơn cho khách tự quét thanh toán). Lưu ý mỗi đơn trực tuyến có trần chống đơn ảo giữ cạn kho: tối đa 20 kg mỗi dòng món lẻ, 10 bộ mỗi dòng combo, "
                    "tổng tiền tạm tính tối đa 10 triệu đồng và mỗi số điện thoại tối đa 2 đơn giữ chỗ đang mở cùng lúc."
                ),
                source=(
                    "BR-PQ-11, BR-BH-22, BR-BH-31 (doc/business-process-spec.md); "
                    "tham số SHOP_MAX_LINE_KG, SHOP_MAX_LINE_COMBO, SHOP_MAX_ORDER_VND, SHOP_MAX_OPEN_ORDERS_PER_PHONE trong backend/config/settings.py."
                ),
            ),
            FaqItem(
                group="Đơn và thanh toán",
                question="11. Khách lỡ đóng màn hình mã QR khi chưa kịp chuyển khoản, hoặc thắc mắc vì sao trang tra cứu đơn không hiện tên và địa chỉ nhận hàng?",
                answer=(
                    "Theo nguyên tắc bảo vệ dữ liệu cá nhân, trang đơn hàng công khai trên Shop ẩn hoàn toàn họ tên, số điện thoại và địa chỉ người nhận để người lạ có thấy mã đơn cũng không lộ thông tin khách. "
                    "Nếu đơn vẫn còn trong hạn 30 phút giữ chỗ mà khách lỡ tắt màn hình mã QR, khách không nên đặt đơn mới gây trùng giữ chỗ: hướng dẫn khách mở mục Tra cứu đơn trên Shop, "
                    "nhập Mã đơn cùng Số điện thoại đặt hàng đầy đủ để mở lại trang đơn rồi bấm nút Thanh toán (hoặc Thanh toán lại) nhằm mở lại đúng mã VietQR của đơn đó."
                ),
                source=(
                    "Bất biến 9 (AGENTS.md); BR-BH-25, BR-BH-26, BR-BH-27 (doc/business-process-spec.md); doc/decisions.md mục 2026-10-10 và 2026-10-11; "
                    "mã nguồn frontend/features/checkout/components/PaymentView.tsx:132."
                ),
            ),
            FaqItem(
                group="Đơn và thanh toán",
                question="12. Khi huỷ đơn đã thu tiền hoặc giao thiếu món một phần, tiền có tự hoàn về tài khoản khách không và ai là người xác nhận hoàn?",
                answer=(
                    "Tiền khách quét VietQR chuyển thẳng vào tài khoản ngân hàng của vựa (cổng thanh toán chỉ báo biến động số dư, không giữ tiền hộ) nên hệ thống không tự động bắn tiền hoàn ra ngoài. "
                    "Ngay khi huỷ đơn đã thanh toán, hệ thống tự hoàn số ký về đúng lô gốc và lập phiếu trừ doanh thu ngay lập tức. Về phần tiền, Quản lý hoặc Chủ vựa lập Phiếu hoàn tiền (hỗ trợ hoàn toàn phần "
                    "hoặc hoàn một phần khi thiếu món, trạng thái Chờ hoàn tiền); sau đó chỉ Chủ vựa trực tiếp chuyển khoản trả khách trên ứng dụng ngân hàng rồi vào thẻ Phiếu hoàn tiền nhập mã giao dịch ngân hàng "
                    "và bấm Xác nhận đã hoàn tiền."
                ),
                source=(
                    "BR-HT-01, BR-HT-02, BR-HT-03, BR-HT-05, BR-HT-06, BR-HT-07, BR-HT-08, BR-HT-10 (doc/business-process-spec.md); doc/decisions.md mục 2026-09-10."
                ),
            ),
            FaqItem(
                group="Đơn và thanh toán",
                question="13. Muốn ngừng nhận đơn tạm thời thì làm sao?",
                answer=(
                    "Chỉ Chủ vựa và Quản lý mới có quyền bật hoặc tắt tạm ngưng nhận đơn (các vai trò Nhân viên kho, Nhân viên gọi xác nhận, Nhân viên giao không thấy nút này và gọi thẳng API cũng bị chặn 403). "
                    "Anh chị mở màn Tổng quan trong ERP, tại dải Shop đang nhận đơn ngay đầu trang bấm nút Tạm ngưng nhận đơn → trong hộp thoại Tạm ngưng nhận đơn Shop?, chọn 1 trong 5 lý do cố định "
                    "(Thanh toán đang trục trặc, Hệ thống đang trục trặc, Đang cập nhật hàng, Tạm chưa giao được hoặc Lý do khác — không có ô chữ tự do) rồi bấm nút đỏ Tạm ngưng. "
                    "Suốt lúc tạm ngưng, đầu màn Tổng quan hiện dải cảnh báo vàng Shop đang tạm ngưng nhận đơn từ …, lý do: …; trên Shop khách vẫn xem hàng và giữ nguyên giỏ nhưng mở bước đặt hàng sẽ thấy màn "
                    "Cá Về tạm ngưng nhận đơn online kèm số gọi lấy từ cấu hình cửa hàng (các nút Gọi số cửa hàng, Thử lại, Xem giỏ), trong khi các đơn đã đặt trước đó vẫn thanh toán, gọi xác nhận và giao bình thường. "
                    "Khi xử lý xong sự cố, Chủ vựa hoặc Quản lý bấm nút Mở lại nhận đơn trên dải cảnh báo → hộp thoại Mở lại nhận đơn? bấm Mở lại để khách đặt được ngay lập tức mà không chờ bộ nhớ đệm (xem chi tiết tại Mục 5.2)."
                ),
                source=(
                    "BR-BH-37 và §1.5 pause_shop_ordering (doc/business-process-spec.md:133,410); doc/decisions.md mục 2026-12-27; "
                    "hồ sơ doc/features/2026-12-27-shop-pause-underpaid-hold/02-stories.md (OS-1-AC1..AC9); "
                    "mã nguồn backend/apps/sales/shop_ordering/services.py:74-127, erp-console/features/overview/components/ShopOrderingBanner.tsx:59-265, "
                    "erp-console/features/overview/view.ts:12-52 và frontend/features/checkout/components/CheckoutScreen.tsx:847-893,946-962."
                ),
            ),
            FaqItem(
                group="Đơn và thanh toán",
                question="14. Khách chuyển thiếu tiền thì đơn có bị huỷ không?",
                answer=(
                    "Không bị tự huỷ khi đã có tiền thật khớp mã đơn. Nếu đơn Giữ chỗ đã nhận ít nhất một khoản chuyển khoản khớp mã đơn nhưng tổng tiền còn thiếu (loại khoản Chuyển thiếu, chưa hoàn và chưa có phiếu hoàn đang mở), "
                    "thì khi qua mốc 30 phút giữ chỗ đơn vẫn giữ nguyên trạng thái Giữ chỗ, số ký trên lô FEFO và lượt mã giảm giá vẫn giữ cho khách (chỉ đơn hết 30 phút mà chưa có khoản tiền nào về mới tự huỷ sang Hết giờ giữ chỗ). "
                    "Đơn chuyển thiếu quá giờ hiện ở khối Cần chú ý trên màn Tổng quan của Chủ vựa với dòng đơn chuyển thiếu đang chờ xử lý (quá 24 giờ sẽ đổi sang chữ đỏ khẩn quá 24 giờ, cần xử lý ngay chứ không tự huỷ) "
                    "và gắn nhãn Đơn quá giờ, đang giữ tại thẻ Hàng chờ thanh toán; trên trang tra cứu đơn của Shop, khách thấy nhãn Đã nhận một phần tiền, số tiền còn thiếu và thông báo hàng vẫn được giữ, Cá Về sẽ gọi hướng dẫn chuyển bù hoặc hoàn lại. "
                    "Có hai cách khép đơn trên ERP: (1) Khách chuyển bù đủ tổng đơn → Chủ vựa mở khoản tiền ở Hàng chờ thanh toán bấm Xác nhận đơn đủ tiền để đơn sang Đang xử lý; "
                    "(2) Khách không chuyển bù → Chủ vựa (hoặc Quản lý) mở trang Chi tiết đơn bấm nút … (Thao tác khác) → chọn Huỷ và hoàn phần đã trả → chọn Lý do huỷ rồi bấm Huỷ và lập phiếu hoàn tiền "
                    "để nhả hàng giữ chỗ và sinh Phiếu hoàn tiền trạng thái Chờ hoàn tiền chờ Chủ vựa chuyển khoản trả khách (xem chi tiết tại Mục 5.3)."
                ),
                source=(
                    "BR-BH-03, BR-BH-28, BR-TT-04, BR-HT-01, BR-HT-05, BR-HT-07 (doc/business-process-spec.md:391,406,418,491-498); doc/decisions.md mục 2026-12-27; "
                    "hồ sơ doc/features/2026-12-27-shop-pause-underpaid-hold/02-stories.md (OS-2-AC1..AC7); "
                    "mã nguồn backend/apps/sales/orders/services.py:696-729,779-874, backend/apps/delivery/attention_api.py:106-133, backend/config/settings.py:325, "
                    "erp-console/features/overview/components/AttentionBlock.tsx:76-102, erp-console/features/orders/components/PaymentQueueScreen.tsx:83-90, "
                    "erp-console/features/orders/components/CancelUnderpaidModal.tsx:73-126 và frontend/features/checkout/components/PaymentShortView.tsx:50-123."
                ),
            ),
            # -----------------------------------------------------------------
            # Nhóm 4: Gọi xác nhận và giao hàng
            # -----------------------------------------------------------------
            FaqItem(
                group="Gọi xác nhận và giao hàng",
                question="15. Khách gọi báo huỷ đơn khi nhân viên giao đang chở hàng trên đường (trạng thái Đang giao) thì thao tác theo thứ tự nào?",
                answer=(
                    "Hệ thống chặn huỷ trực tiếp đơn có phiếu đang trên xe để tránh thất lạc thùng hàng. Nhân viên giao bấm Báo giao thất bại (chọn lý do Khách từ chối nhận) "
                    "trên màn Việc giao của tôi và mang thùng hàng về kho lạnh. Khi phiếu đã dừng giao, Quản lý hoặc Chủ thực hiện Huỷ đơn có lý do chuẩn, lập Phiếu hoàn tiền "
                    "và duyệt phiếu Hàng hoàn về kho (chọn Tái nhập vào lô nếu còn đảm bảo chuỗi lạnh hoặc Huỷ hàng, ghi lỗ)."
                ),
                source=(
                    "BR-GH-24, BR-HT-05, BR-HV-01, BR-HV-02 (doc/business-process-spec.md); "
                    "quy tắc chặn huỷ khi phiếu Đang giao (mã lỗi BR-GH-07) trong mã nguồn backend/apps/sales/orders/services.py:795-799."
                ),
            ),
            FaqItem(
                group="Gọi xác nhận và giao hàng",
                question="16. Nhân viên gọi xác nhận mở đơn thấy báo đang có người khác xử lý, hoặc gọi 3 lần khách không nghe máy / khách xin đổi món thì làm sao?",
                answer=(
                    "Mỗi khi một nhân viên mở đơn từ hàng chờ Gọi xác nhận, hệ thống tự giữ tạm đơn đó trong 5 phút để hai người không bấm gọi trùng cùng một khách. "
                    "Nếu gọi chưa bắt máy, nhân viên chọn Không nghe máy để hẹn gọi lại (cách nhau ít nhất 10 phút). Khi đã gọi đủ 3 lần không liên lạc được, hoặc khách báo sai số, "
                    "muốn huỷ đơn hay muốn đổi món/đổi số lượng (đơn đã chốt lô và thu tiền không sửa dòng hàng trực tiếp mà xử lý theo hướng huỷ đơn cũ + hoàn tiền + đặt đơn mới), "
                    "việc gọi tự chuyển sang thẻ Cần quyết định để Quản lý hoặc Chủ vựa chọn Giao không xác nhận, Gia hạn thêm hoặc Huỷ đơn."
                ),
                source=(
                    "BR-GH (doc/business-process-spec.md); doc/thuat-ngu-va-trang-thai.md mục 2.2 & 2.11; hồ sơ doc/features/2026-09-28-cskh-xac-nhan-in-tem/; "
                    "mã nguồn backend/apps/delivery/confirmation/services.py (claim_task, record_call) và tham số CONFIRMATION_CLAIM_MINUTES, CONFIRMATION_MAX_UNREACHABLE_ATTEMPTS trong backend/config/settings.py."
                ),
            ),
            FaqItem(
                group="Gọi xác nhận và giao hàng",
                question="17. Vì sao tem in dán thùng chỉ hiện 4 số cuối số điện thoại, và trên điện thoại nhân viên giao có lúc không thấy số điện thoại khách?",
                answer=(
                    "Đây là quy định bảo vệ thông tin cá nhân khách hàng trên đường giao nhận: (1) Tem giấy in dán ngoài thùng hàng chỉ hiện 4 số cuối số điện thoại người nhận (dạng xxxxxx4567) "
                    "để người ngoài nhìn vào thùng không lấy được số điện thoại khách; (2) Nhân viên giao hàng chỉ nhìn thấy các phiếu giao gán cho chính mình: trên thẻ danh sách ở màn Việc giao của tôi, "
                    "số điện thoại và nút Gọi khách ẩn khi phiếu còn ở Chờ lấy hàng (chỉ hiện ngay trên thẻ khi phiếu chuyển sang Đang giao hoặc Giao thất bại), còn khi mở màn chi tiết phiếu giao "
                    "thì người có quyền trong phạm vi vẫn thấy số điện thoại trong suốt thời gian phiếu chưa kết thúc và trong vòng 7 ngày kể từ ngày phiếu giao hoàn tất hoặc huỷ — quá 7 ngày hệ thống tự động ẩn lại thông tin cá nhân khách."
                ),
                source=(
                    "Bất biến 9 (AGENTS.md); BR-GH-06 (doc/business-process-spec.md); doc/decisions.md mục 2026-10-10 (chiều); "
                    "SR-PII-02 trong hồ sơ doc/features/2026-10-01-pham-vi-du-lieu-khach/02-stories.md:29; "
                    "mã nguồn backend/apps/delivery/labels/services.py:5, backend/apps/delivery/serializers.py:223-241, backend/apps/delivery/pii_scope.py:5-10, "
                    "erp-console/features/deliveries/components/MyDeliveriesScreen.tsx:52, erp-console/features/deliveries/components/DeliveryDetailScreen.tsx:388-400 và "
                    "tham số DELIVERY_PII_RECENT_DAYS trong backend/config/settings.py:354."
                ),
            ),
            # -----------------------------------------------------------------
            # Nhóm 5: Kho, lô, kiểm kê, hàng hoàn
            # -----------------------------------------------------------------
            FaqItem(
                group="Kho, lô, kiểm kê, hàng hoàn",
                question="18. Vừa lập phiếu nhập lô tại cảng xong mà trên Shop món vẫn báo Hết hàng, và lúc soạn đơn nhân viên kho có được lấy thùng của lô mới nhập thay cho lô trên phiếu không?",
                answer=(
                    "Lô hải sản vừa ghi nhận từ phiếu nhập tại cảng luôn khởi tạo ở trạng thái Nháp nên chưa cộng vào tồn bán trên Shop; sau khi kiểm tra chất lượng hàng đưa vào kho lạnh, "
                    "Quản lý hoặc Chủ vựa vào màn Kho & lô bấm Mở bán lô chuyển sang Đang bán thì tồn mới lên Shop. Khi khách đặt đơn, hệ thống tự động chọn và khoá cứng mã lô có hạn dùng sớm nhất "
                    "(nguyên tắc FEFO) ngay từ lúc tạo đơn: nhân viên kho bắt buộc lấy đúng mã lô in trên phiếu soạn hàng, không tự ý bốc thùng của lô nhập sau để tránh lệch hạn dùng và sai giá vốn lô."
                ),
                source=(
                    "BR-MH-05, BR-BH-05, BR-BH-11 (doc/business-process-spec.md); doc/decisions.md mục 2026-09-26 (FEFO)."
                ),
            ),
            FaqItem(
                group="Kho, lô, kiểm kê, hàng hoàn",
                question="19. Nhân viên kho vừa đếm xong phiếu kiểm kê, vì sao bấm Duyệt kiểm kê lại bị hệ thống từ chối?",
                answer=(
                    "Theo quy tắc kiểm soát chéo chống tự ý sửa sổ tồn, tài khoản nhập số đếm kiểm kê và tài khoản bấm Duyệt kiểm kê bắt buộc phải là hai người khác nhau "
                    "(kiểm kê phải đếm riêng theo từng mã lô, và nếu số đếm thực tế dư hơn sổ sách thì bắt buộc ghi rõ lý do). Nhân viên kho bấm Gửi duyệt rồi báo Quản lý hoặc Chủ vựa "
                    "dùng tài khoản của mình mở phiếu kiểm tra chênh lệch và bấm Duyệt phiếu."
                ),
                source="BR-KK-01, BR-KK-02, BR-KK-04 (doc/business-process-spec.md).",
            ),
            FaqItem(
                group="Kho, lô, kiểm kê, hàng hoàn",
                question="20. Lô chuyển sang Cận hạn hoặc Quá hạn thì Shop xử lý thế nào, và thùng hàng giao thất bại mang về kho có được cất thẳng lên kệ bán lại không?",
                answer=(
                    "Khi lô còn từ 14 ngày trở xuống tới ngày hết hạn, hệ thống đổi trạng thái sang Cận hạn để cảnh báo trong ERP chứ không tự động hạ giá bán trên Shop. "
                    "Vừa bước qua ngày hạn dùng, lô chuyển ngay sang Quá hạn và bị loại tức thì khỏi tồn khả dụng trên Shop dù trong kho vẫn còn ký (Chủ vựa xác nhận huỷ ghi lỗ hoặc trả nhà cung cấp). "
                    "Với thùng hàng giao thất bại mang về kho, nhân viên tuyệt đối không tự cất lại lên kệ bán tiếp mà phải lập phiếu Hàng hoàn về kho gắn về đúng lô gốc; Quản lý hoặc Chủ vựa kiểm tra "
                    "thời gian hàng rời chuỗi lạnh (ngưỡng cảnh báo tham chiếu 6 giờ) rồi mới duyệt chọn Tái nhập vào lô hoặc Huỷ hàng, ghi lỗ."
                ),
                source=(
                    "BR-LO-01, BR-LO-02, BR-LO-03, BR-LO-06, BR-HV-01, BR-HV-02, BR-HV-03 (doc/business-process-spec.md); "
                    "tham số BATCH_NEAR_EXPIRY_DAYS, COLD_CHAIN_MAX_HOURS trong backend/config/settings.py:276,281; "
                    "mã nguồn erp-console/features/returns/messages.ts:53-54, erp-console/shared/lib/enums.ts:173-174 và erp-console/features/returns/mock.ts:302."
                ),
            ),
            FaqItem(
                group="Kho, lô, kiểm kê, hàng hoàn",
                question="21. Vì sao bấm Chốt lô lại báo chưa đủ điều kiện chốt?",
                answer=(
                    "Chốt lô sẽ khoá vĩnh viễn mọi chi phí, kiểm kê, hàng hoàn và đông cứng lãi lỗ của lô nên chỉ Chủ vựa mới bấm được khi thoả đồng thời 3 điều kiện: "
                    "(1) tồn kho của lô đã bằng 0 (nếu lô quá hạn còn tồn phải xác nhận huỷ ghi lỗ hoặc trả nhà cung cấp hết số ký còn lại), "
                    "(2) phiếu nhập của lô đã gắn Hoá đơn mua, và (3) không còn đơn hàng hay phiếu hàng hoàn nào đang mở tham chiếu tới lô đó."
                ),
                source="BR-LO-04, BR-LO-05, BR-MH-04 (doc/business-process-spec.md).",
            ),
            # -----------------------------------------------------------------
            # Nhóm 6: Nhân sự, đăng nhập, phân quyền
            # -----------------------------------------------------------------
            FaqItem(
                group="Nhân sự, đăng nhập, phân quyền",
                question="22. Nhân viên quên mật khẩu đăng nhập ERP hoặc nhân viên nghỉ việc thì xử lý ở đâu?",
                answer=(
                    "Trang đăng nhập không có tính năng tự lấy lại mật khẩu công khai để đảm bảo an toàn nội bộ. Khi quên mật khẩu, nhân viên báo Chủ vựa mở mục Nhân sự → chọn hồ sơ → "
                    "bấm nút … (Thao tác khác) → Đặt lại mật khẩu để cấp mật khẩu tạm (lần đăng nhập kế tiếp hệ thống chặn các màn nghiệp vụ và bắt buộc nhân viên tự đổi sang mật khẩu mới trước). "
                    "Khi nhân viên nghỉ việc, tuyệt đối không xoá tài khoản mà Chủ bấm nút … (Thao tác khác) → Cho nghỉ để khoá đăng nhập và thu hồi phiên trên mọi thiết bị ngay lập tức, "
                    "đồng thời vẫn giữ nguyên tên người thực hiện trên các chứng từ cũ (nếu nhân viên còn giữ phiếu đang giao thì phải bàn giao xong trước khi cho nghỉ)."
                ),
                source=(
                    "BR-PQ-01, BR-PQ-02 (doc/business-process-spec.md); "
                    "quy tắc bắt đổi mật khẩu tạm lần đầu BR-PQ-19 trong mã nguồn backend/apps/accounts/auth/authentication.py:1-36, backend/config/settings.py:81, "
                    "backend/apps/accounts/staff/services.py:174,272,306-318 và erp-console/features/staff/messages.ts:59-60."
                ),
            ),
            FaqItem(
                group="Nhân sự, đăng nhập, phân quyền",
                question="23. Vì sao đang làm việc trên ERP lại bị đẩy ra màn hình đăng nhập, hoặc tài khoản mới tạo đăng nhập vào báo chưa có quyền vào hệ thống?",
                answer=(
                    "Có 3 quy tắc bảo mật phiên làm việc cần lưu ý: (1) Mỗi tài khoản nội bộ tại một thời điểm chỉ giữ đúng 1 phiên đăng nhập — nếu đăng nhập cùng tài khoản đó trên một máy khác "
                    "hoặc bấm Đổi mật khẩu / Đăng xuất, thiết bị cũ sẽ tự động đăng xuất ngay; (2) Mỗi phiên đăng nhập có hiệu lực tối đa 12 giờ kể từ lúc cấp, hết hạn hệ thống yêu cầu đăng nhập lại; "
                    "(3) Mọi nhân viên bắt buộc phải được Chủ vựa xếp vào ít nhất một trong 5 nhóm vai trò (Chủ, Quản lý, Nhân viên kho, Nhân viên gọi xác nhận, Nhân viên giao) — tài khoản bị bỏ trống nhóm "
                    "sẽ bị chặn truy cập và nhắc nhờ Chủ vựa xếp nhóm."
                ),
                source=(
                    "BR-PQ-08, BR-PQ-09 (doc/business-process-spec.md); doc/decisions.md mục 2026-10-08 (D-3); "
                    "mã nguồn backend/apps/accounts/auth/api.py, backend/apps/accounts/auth/authentication.py và tham số AUTH_TOKEN_TTL_HOURS trong backend/config/settings.py."
                ),
            ),
            FaqItem(
                group="Nhân sự, đăng nhập, phân quyền",
                question="24. Quản lý có xem được giá vốn hay báo cáo lãi lỗ không, và vì sao menu trái ERP đang ẩn bớt một số mục như Kiểm kê, Nội dung hay Báo cáo lãi lỗ?",
                answer=(
                    "Theo phân quyền 3 tầng kiểm soát từ máy chủ, Quản lý được giao các việc điều phối không để khách phải chờ (mở bán lô, duyệt kiểm kê, duyệt hàng hoàn, huỷ đơn, lập phiếu hoàn), "
                    "nhưng mặc định không thấy giá mua, giá vốn, Báo cáo lãi lỗ và không bấm xác nhận hoàn tiền rời tài khoản — các quyền này khoá riêng cho Chủ vựa. "
                    "Đồng thời, để giao diện gọn nhẹ trong giai đoạn mới mở bán, menu trái ERP chỉ ghim sẵn các mục bán hàng, nhập lô/kho, danh mục, mã giảm giá và nhân sự dùng hằng ngày; "
                    "các trang khác (như Kiểm kê /stocktake/, Hàng hoàn /returns/, Nội dung CMS /content/, Báo cáo lãi lỗ /reports/, Nhật ký hoạt động /audit-logs/) không bị xoá — người có đúng quyền "
                    "vẫn mở trực tiếp bằng đường dẫn của trang bất cứ lúc nào."
                ),
                source=(
                    "Bất biến 1 & 2 (AGENTS.md); BR-PQ-12 (doc/business-process-spec.md); doc/decisions.md mục 2026-09-10; "
                    "hồ sơ doc/features/2026-12-20-erp-simple-menu/02-stories.md (EM-1-AC1, EM-1-AC4) và mã nguồn erp-console/shared/lib/nav.ts (ACTIVE_NAV_KEYS)."
                ),
            ),
            # -----------------------------------------------------------------
            # Nhóm 7: Cài app và tài liệu
            # -----------------------------------------------------------------
            FaqItem(
                group="Cài app và tài liệu",
                question="25. Lỡ bấm nút X đóng mất thanh gợi ý cài ứng dụng ở đầu trang thì cài lại ở đâu, và cài app ERP trên điện thoại có sợ lưu lại giá vốn hay dữ liệu khách trong máy không?",
                answer=(
                    "Khi đã bấm nút X ẩn thanh Cài đặt đầu trang, nhân viên mở thẳng đường dẫn /install-app/ ngay trên trình duyệt của trang quản lý ERP (khách mua trên Shop cũng mở /install-app/ trên Shop, "
                    "hoặc sau 7 ngày thanh gợi ý trên Shop sẽ hiện lại): trên Chrome hoặc Edge bấm Cài đặt / Thêm vào màn hình chính; trên Safari của iPhone bấm nút Chia sẻ rồi chọn Thêm vào màn hình chính và bấm Thêm. "
                    "Về bảo mật, lớp chạy nền của ứng dụng Cá Về Quản lý chỉ lưu biểu tượng và trang thông báo mất kết nối mạng, tuyệt đối không lưu bộ nhớ đệm cho HTML, mã nguồn hay phản hồi dữ liệu "
                    "có giá vốn và thông tin khách hàng; khi đăng xuất không để lại dữ liệu nghiệp vụ trên thiết bị."
                ),
                source=(
                    "Bất biến 1 & 9 (AGENTS.md); doc/decisions.md mục 2026-12-20; "
                    "hồ sơ doc/features/2026-12-24-erp-install-app/02-stories.md (EI-1-AC3..AC6), doc/features/2026-12-20-shop-install-topbar/ và "
                    "mã nguồn erp-console/features/install-prompt/InstallAppScreen.tsx:274, erp-console/features/install-prompt/IosInstallGuide.tsx:99."
                ),
            ),
            FaqItem(
                group="Cài app và tài liệu",
                question="26. Mở lại tài liệu Hướng dẫn sử dụng này từ đâu trong ERP để không bị mất dở màn hình đang làm, và có tải về đọc khi mất mạng được không?",
                answer=(
                    "Mọi tài khoản đăng nhập được vào ERP đều có mục Hướng dẫn sử dụng (biểu tượng dấu hỏi) đặt cố định ở khu chân menu bên trái (dưới nhóm Quản trị) và trong menu tài khoản góc phải trên. "
                    "Khi bấm vào, tài liệu luôn mở sang một thẻ trình duyệt mới tại đường dẫn /guide/ nên phiếu nhập hay đơn hàng đang làm dở ở thẻ ERP cũ vẫn giữ nguyên; "
                    "cần nhảy thẳng tới mục giải đáp này thì mở đường dẫn /guide/#faq. Nếu muốn in giấy khổ A4 để tại kho hoặc lưu đọc ngoại tuyến khi không có mạng, anh chị tải bản PDF tại /guide/HDSD-Ca-Ve.pdf "
                    "(lưu ý đây là tài liệu lưu hành nội bộ có màn hình quản trị dành cho Chủ vựa, không gửi ra ngoài cho khách mua lẻ)."
                ),
                source=(
                    "Hồ sơ doc/features/2026-12-25-erp-guide-menu/02-stories.md (HD-2-AC1..AC4), "
                    "doc/features/2026-12-24-hdsd-full/02-stories.md (HD-1-AC6) và doc/features/2026-12-26-hdsd-faq/02-stories.md (HD-3-AC4)."
                ),
            ),
        ),
        rules=(
            RuleItem("BR-PQ-10", "Không xoá bất kỳ chứng từ, mặt hàng, mã giảm giá hay tài khoản nhân sự nào đã phát sinh dữ liệu — mọi điều chỉnh đều đi qua chuyển trạng thái và lưu vết Nhật ký hoạt động."),
            RuleItem("BR-PQ-12", "Mọi giới hạn phạm vi dữ liệu theo vai trò đều do máy chủ kiểm ở queryset và serializer; giao diện chỉ ẩn nút cho gọn, không thay thế kiểm tra quyền ở máy chủ."),
            RuleItem("Bất biến 1 & 9", "Giá vốn chỉ dành riêng cho Chủ vựa; dữ liệu cá nhân khách hàng (họ tên, số điện thoại, địa chỉ) tuyệt đối không xuất hiện trên trang công khai, thanh địa chỉ URL, nhật ký hệ thống hay công cụ AI bên ngoài (kèm BR-BH-26, BR-DM-25; nguồn: AGENTS.md)."),
            RuleItem("BR-BH-05", "Luôn lấy đúng mã lô hệ thống đã chốt theo nguyên tắc hạn dùng sớm ra trước (FEFO) trên phiếu soạn hàng, không tự ý lấy thùng của lô nhập sau."),
            RuleItem("BR-BC-03", "Số liệu báo cáo của tháng đã qua và lô đã chốt là bất biến; mọi khoản huỷ đơn, hoàn tiền phát sinh lúc nào sẽ được hạch toán vào đúng kỳ phát sinh lúc đó."),
        ),
    ),
)


def resolve_chapters(selector: str | None) -> list[ChapterSpec]:
    """Trả danh sách chương cần dựng theo tham số ``--chapter`` (hoặc toàn bộ 8 chương khi ``None``)."""
    if not selector or not selector.strip():
        return list(CHAPTERS)
    key = selector.strip().lower()
    matched = [ch for ch in CHAPTERS if key == ch.code or key in ch.aliases]
    if not matched:
        valid = ", ".join(f"{ch.index} ({ch.code})" for ch in CHAPTERS)
        raise ValueError(f"Không tìm thấy chương {selector!r}. Các mã hợp lệ: {valid}")
    return matched
