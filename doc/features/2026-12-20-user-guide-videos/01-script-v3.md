# Kịch bản và lời thoại video hướng dẫn lô V3 (E7–E11)

```mermaid
flowchart TD
  A["Đọc màn thật trên vận hành và dữ liệu giả"] --> B["Soạn kịch bản và lời thoại năm phần nội bộ"]
  B --> C["Gọi xác nhận đơn, điều phối giao hàng, hoàn tiền"]
  C --> D["Danh bạ khách hàng, nhân sự và phân quyền"]
  D --> E["Quay video thử trên máy chủ riêng và khớp tiếng với hình"]
  E --> F{"Duy xem và duyệt bộ video?"}
  F -- "cần chỉnh" --> B
  F -- "đạt" --> G["Đưa vào thư mục hướng dẫn sử dụng nội bộ"]
```

> Lô **V3** (`E7` → `E11`) · Bề mặt: **ERP vận hành** (`1440×900`, xuất `1920×1080`, thẻ mở đầu gắn nhãn **Nội bộ**, xưng **"anh chị"**) · Toàn bộ dữ liệu trên màn là dữ liệu giả của `seed_qa`, lời thoại không đọc giá vốn và không đọc số điện thoại khách.

## 1. Tổng quan 5 phần trong lô V3

| Mã | Tên phần | Tệp kịch bản | Người xem | Tài khoản giả | Số bước (có thoại / tổng lệnh) | Luật nghiệp vụ nhắc trong thoại |
|---|---|---|---|---|---|---|
| E7 | Gọi xác nhận đơn | `scripts/guide_video/sessions/e7_confirmation.py` | Nhân viên gọi xác nhận | `qa_cs1` | 17 / 24 | Kịch bản gọi theo tình huống; giữ đơn mềm 5 phút tránh gọi trùng; cấm gõ số điện thoại/tài khoản vào ghi chú; quá 3 lần không nghe máy chuyển Quản lý quyết định; xác nhận xong tự sang Đang soạn hàng |
| E8 | Giao hàng | `scripts/guide_video/sessions/e8_deliveries.py` | Quản lý, Nhân viên giao | `qa_manager` | 21 / 25 | Tự chọn lô theo hạn dùng sớm nhất (FEFO); hiện tải công việc từng người giao; tem che số điện thoại chỉ giữ 4 số cuối và ghi rõ đã trả tiền; quét mã tem chặn số điện thoại và cảnh báo tem cũ; lên xe không đổi người giao; Đã giao xong không quay lui |
| E9 | Hoàn tiền chờ chuyển | `scripts/guide_video/sessions/e9_pending_refunds.py` | Chủ, Quản lý | `qa_owner` | 18 / 24 | Không xoá chứng từ (chỉ huỷ kèm lý do); lập phiếu hoàn tiền chưa làm tiền rời tài khoản; Quản lý theo dõi nhưng chỉ Chủ xác nhận tiền rời túi; lưu mã giao dịch ngân hàng đối chiếu sao kê, không lưu số tài khoản khách |
| E10 | Khách hàng | `scripts/guide_video/sessions/e10_customers.py` | Chủ, Nhân viên gọi xác nhận | `qa_owner` | 15 / 20 | Dưới 4 chữ số không dò số điện thoại; truy vấn gửi ngầm không lộ số trên URL; trang khách không gắn AI; thống kê mua hàng tự tính từ đơn; che dữ liệu khách theo phạm vi vai trò và cửa sổ 7 ngày sau giao |
| E11 | Nhân sự và phân quyền | `scripts/guide_video/sessions/e11_staff_permissions.py` | Chủ | `qa_owner` | 25 / 25 | Tên đăng nhập cố định giữ vết nhật ký; mật khẩu tạm bắt buộc đổi lần đầu; quyền nhiều nhóm tự cộng dồn; giá vốn/lãi lỗ/tiền khoá Chỉ Chủ; mở rộng dữ liệu khách phải xác nhận lần hai; khoá tài khoản bằng Cho nghỉ (không xoá) và chặn khi còn phiếu Đang giao |

---

## 2. Bảng chi tiết phần × bước × lời thoại

### E7 — Gọi xác nhận đơn (`e7_confirmation.py`)

| Bước | Hành động trên màn | Zoom | Lời thoại (`≤ 20 từ/câu`) |
|---|---|---|---|
| 1 | Giữ khung mở đầu | — | Chào anh chị, phần này hướng dẫn quy trình gọi xác nhận đơn trên hệ thống Cá Về. |
| 2 | Mở `/confirmation/` | — | Sau khi đăng nhập, nhân viên gọi xác nhận vào thẳng hàng chờ Gọi xác nhận. |
| 3 | Chờ hiện thẻ `Đến giờ gọi` | — | *(chờ tải bảng)* |
| 4 | Bấm thẻ `Tất cả` | Có | Bấm thẻ Tất cả để nhìn toàn bộ đơn chờ gọi, hẹn gọi lại và cần quyết định. |
| 5 | Chờ hiện dòng `QA-SO-04` | — | *(chờ tải dòng)* |
| 6 | Bấm liên kết `Kịch bản gọi` | Có | Đầu ca trực, anh chị mở Kịch bản gọi để xem mẫu câu tư vấn thống nhất. |
| 7 | Chờ hiện `Khách mua lần đầu` | — | *(chờ tải kịch bản)* |
| 8 | Khoanh vùng `#call-scripts` | — | Chủ vựa soạn sẵn lời chào theo từng tình huống để nhân viên đọc đúng chuẩn. |
| 9 | Bấm `← Gọi xác nhận` ở đầu trang | Có | Quay lại danh sách Gọi xác nhận để bắt đầu nhận đơn gọi cho khách. |
| 10 | Bấm thẻ `Chờ gọi` | Có | Chọn thẻ Chờ gọi để ưu tiên các đơn khách vừa thanh toán xong. |
| 11 | Chờ hiện dòng `QA-SO-04` | — | *(chờ tải dòng)* |
| 12 | Gõ `QA-SO-04` vào ô `Tìm trong hàng chờ gọi` | Có | Ô tìm kiếm lọc ngay trên bảng đã tải, không gửi từ khoá đi đâu để bảo mật. |
| 13 | Bấm mã đơn `QA-SO-04` | Có | Bấm vào mã đơn để mở chi tiết việc gọi xác nhận. |
| 14 | Chờ hiện `Đơn & người nhận` | — | *(chờ tải chi tiết)* |
| 15 | Khoanh vùng khối `Kịch bản gọi` | Có | Hệ thống tự hiện đúng kịch bản hợp với đơn này ngay đầu trang. |
| 16 | Khoanh vùng nút `Ghi kết quả gọi` | Có | Khi bấm gọi hoặc ghi kết quả, hệ thống giữ đơn năm phút tránh hai người gọi trùng. |
| 17 | Bấm nút `Ghi kết quả gọi` | Có | Trao đổi xong với khách, anh chị bấm Ghi kết quả gọi. |
| 18 | Chờ mở hộp `Kết quả cuộc gọi` | — | *(chờ mở hộp thoại)* |
| 19 | Chọn `Đã xác nhận` | Có | Chọn Đã xác nhận khi khách đồng ý món hàng, số ký và địa chỉ nhận. |
| 20 | Gõ ghi chú giao hàng giờ hành chính | Có | Chỉ ghi dặn dò giao hàng, hệ thống chặn gõ số điện thoại hay số tài khoản. |
| 21 | Bấm nút `Lưu kết quả` | Có | Bấm Lưu kết quả để lưu vào lịch sử cuộc gọi. |
| 22 | Chờ chuyển bước `Kho soạn hàng` | — | *(chờ lưu và làm mới)* |
| 23 | Khoanh vùng `#confirmation-detail` | — | Phiếu giao tự chuyển sang Đang soạn hàng để kho đóng gói ngay cho khách. |
| 24 | Giữ khung kết | — | Nếu gọi ba lần không nghe máy, đơn tự chuyển sang Cần quyết định cho Quản lý xử lý. |

---

### E8 — Giao hàng (`e8_deliveries.py`)

| Bước | Hành động trên màn | Zoom | Lời thoại (`≤ 20 từ/câu`) |
|---|---|---|---|
| 1 | Giữ khung mở đầu | — | Chào anh chị, phần này hướng dẫn điều phối giao hàng từ lúc soạn tới khi giao xong. |
| 2 | Mở `/deliveries/` | — | Quản lý mở mục Giao hàng để xem các phiếu đang chờ kho đóng gói. |
| 3 | Bấm mã phiếu `QA-GH-05` | Có | Bấm vào mã phiếu đang soạn hàng để kiểm tra lô xuất và phân người giao. |
| 4 | Khoanh vùng khối `Hàng soạn theo lô` | Có | Hệ thống tự chọn lô hạn dùng sớm nhất theo quy tắc FEFO để kho lấy đúng hàng. |
| 5 | Bấm nút `Thao tác khác` (`…`) | Có | Mở Thao tác khác để phân công người giao ngay khi kho đang đóng thùng. |
| 6 | Chọn `Giao cho người giao` | Có | Chọn Giao cho người giao để mở danh sách nhân viên giao đang trực. |
| 7 | Chọn `QA Giao 1 (giả)` | Có | Mỗi người hiện rõ số phiếu đang giao và chờ lấy để Quản lý chia đều việc. |
| 8 | Bấm nút `Giao phiếu` | Có | Bấm Giao phiếu để đẩy đơn về màn Việc giao của tôi trên điện thoại người giao. |
| 9 | Chờ cập nhật người giao `QA Giao 1 (giả)` | — | *(chờ lưu phân công)* |
| 10 | Bấm nút `In tem` | Có | Bấm In tem để xuất nhãn dán thùng, che số điện thoại chỉ giữ bốn số cuối. |
| 11 | Chờ nhãn `Đã in (lần 1)` | — | *(chờ ghi nhận lượt in)* |
| 12 | Bấm nút `Đã đóng gói` | Có | Dán tem xong, bấm Đã đóng gói để chuyển phiếu sang trạng thái Chờ lấy hàng. |
| 13 | Chờ bước `Người giao nhận hàng đi giao` | — | *(chờ chuyển trạng thái)* |
| 14 | Bấm `← Giao hàng` ở đầu trang | Có | Quay lại danh sách Giao hàng để xem công cụ quét mã tem tại bàn đóng gói. |
| 15 | Bấm liên kết `Quét mã tem` | Có | Mở Quét mã tem để dùng súng mã vạch hoặc camera mở đúng phiếu trên thùng. |
| 16 | Khoanh vùng ô `Mã tem` | Có | Ô mã tem chặn gõ nhầm số điện thoại khách và cảnh báo ngay nếu quét tem cũ. |
| 17 | Bấm `← Giao hàng` ở đầu trang | Có | Quay lại Giao hàng để theo dõi bước nhận hàng lên xe và giao cho khách. |
| 18 | Bấm thẻ `Chờ lấy hàng` | Có | Trên điện thoại, nhân viên giao mở Việc giao của tôi để thấy ngay thẻ Chờ lấy hàng. |
| 19 | Bấm mã phiếu `QA-GH-05` | Có | Mở phiếu vừa đóng gói khi nhân viên nhận thùng hàng lên xe. |
| 20 | Bấm nút `Thao tác khác` (`…`) | Có | Khi hàng đã lên xe thì không đổi người giao nữa để tránh thất lạc thùng hàng. |
| 21 | Chọn `Đã lấy hàng, bắt đầu giao` | Có | Chọn Đã lấy hàng, bắt đầu giao; thẻ giao luôn nhắc đơn đã trả tiền, không thu thêm. |
| 22 | Bấm nút `Đã giao xong` | Có | Giao tận tay khách xong, bấm Đã giao xong để mở hộp xác nhận lần cuối. |
| 23 | Bấm nút xác nhận trong hộp thoại | Có | Xác nhận Đã giao xong; đây là bước cuối không sửa lại được và đơn tự hoàn tất. |
| 24 | Chờ mốc `Giao xong` | — | *(chờ hoàn tất đơn)* |
| 25 | Khoanh vùng `#delivery-detail` | — | Phiếu đã khép vòng đời giao hàng và lưu đầy đủ mốc giờ vào dòng thời gian. |

---

### E9 — Hoàn tiền chờ chuyển (`e9_pending_refunds.py`)

| Bước | Hành động trên màn | Zoom | Lời thoại (`≤ 20 từ/câu`) |
|---|---|---|---|
| 1 | Giữ khung mở đầu | — | Chào anh chị, phần này hướng dẫn theo dõi và xác nhận hoàn tiền cho đơn đã trả tiền. |
| 2 | Mở `/orders/` | — | Từ menu Bán hàng bên trái, anh chị mở mục Đơn & tiền. |
| 3 | Chờ hiện `QA-SO-10` | — | *(chờ tải danh sách đơn)* |
| 4 | Gõ `QA-SO-10` vào ô `Tìm đơn hàng` | Có | Tìm đơn đã thanh toán nhưng khách đổi ý báo huỷ trước khi giao. |
| 5 | Bấm mã đơn `QA-SO-10` | Có | Bấm mở trang chi tiết đơn đã huỷ. |
| 6 | Chờ hiện `Thông tin đơn` | — | *(chờ tải chi tiết đơn)* |
| 7 | Khoanh vùng trường `Ghi chú huỷ` | Có | Hệ thống không bao giờ xoá chứng từ mà giữ nguyên đơn ở trạng thái Đã huỷ kèm lý do. |
| 8 | Cuộn tới khối `Hoàn tiền` | — | Khi lập phiếu hoàn tiền từ đơn huỷ, tiền chưa tự rời tài khoản mà chờ Chủ chuyển khoản. |
| 9 | Khoanh vùng khối `Hoàn tiền` | Có | Khối Hoàn tiền dưới cuối đơn cho biết phiếu đang ở trạng thái Chờ hoàn tiền. |
| 10 | Bấm `← Đơn hàng` ở đầu trang | Có | Quay về Đơn & tiền để mở hàng đợi hoàn tiền tập trung. |
| 11 | Bấm thẻ `Phiếu hoàn tiền` | Có | Chuyển sang thẻ Phiếu hoàn tiền để gom mọi khoản đang chờ Chủ chuyển trả khách. |
| 12 | Chờ hiện `Chờ hoàn tiền` | — | *(chờ tải danh sách phiếu hoàn)* |
| 13 | Khoanh vùng thanh lọc `.fb` | Có | Mặc định danh sách lọc sẵn cả phiếu Chờ hoàn tiền và Hoàn thất bại để không bỏ sót. |
| 14 | Gõ `QA-SO-10` vào ô `Tìm phiếu hoàn tiền` | Có | Lọc theo mã đơn để tìm đúng phiếu hoàn tiền vừa đối chiếu. |
| 15 | Bấm dòng phiếu của đơn `QA-SO-10` | Có | Bấm vào dòng phiếu để mở trang chi tiết hoàn tiền. |
| 16 | Chờ hiện nút `Xác nhận đã hoàn tiền` | — | *(chờ tải chi tiết phiếu hoàn)* |
| 17 | Khoanh vùng nút `Xác nhận đã hoàn tiền` | Có | Quản lý xem được danh sách để theo dõi, nhưng chỉ Chủ mới có quyền xác nhận tiền rời túi. |
| 18 | Bấm nút `Thao tác khác` (`…`) | Có | Nếu chuyển khoản bị trả lại, Chủ mở Thao tác khác để Báo chuyển thất bại rồi chuyển lại sau. |
| 19 | Bấm nút `Xác nhận đã hoàn tiền` | Có | Sau khi chuyển khoản thành công trên ngân hàng, Chủ bấm Xác nhận đã hoàn tiền. |
| 20 | Chờ mở hộp `Mã giao dịch chuyển khoản hoàn` | — | *(chờ mở hộp thoại)* |
| 21 | Gõ `HT-261220-01` vào ô mã giao dịch | Có | Nhập mã giao dịch ngân hàng để đối chiếu sao kê; hệ thống không lưu số tài khoản của khách. |
| 22 | Bấm `Xác nhận đã hoàn 200.000 đ` | Có | Bấm xác nhận hoàn tất khoản tiền đã chuyển trả cho khách. |
| 23 | Chờ hiện mã `HT-261220-01` trên phiếu | — | *(chờ cập nhật phiếu hoàn)* |
| 24 | Khoanh vùng `#refund-detail` | — | Phiếu chuyển sang Đã hoàn tiền, lưu vết vào nhật ký hoạt động và không thể đảo ngược. |

---

### E10 — Khách hàng (`e10_customers.py`)

| Bước | Hành động trên màn | Zoom | Lời thoại (`≤ 20 từ/câu`) |
|---|---|---|---|
| 1 | Giữ khung mở đầu | — | Chào anh chị, phần này hướng dẫn tra cứu khách hàng, lịch sử đơn và quy tắc che dữ liệu. |
| 2 | Mở `/customers/` | — | Từ menu Bán hàng, Chủ hoặc Quản lý mở danh bạ Khách hàng. |
| 3 | Chờ hiện cột `Tổng đã mua` | — | *(chờ tải danh bạ)* |
| 4 | Khoanh vùng bảng `.lt-card` | — | Danh sách xếp khách mới đặt gần nhất lên đầu kèm tổng số đơn và số đơn huỷ. |
| 5 | Gõ `090` vào ô `Tìm khách hàng` | Có | Nếu gõ dưới bốn chữ số, hệ thống không dò số điện thoại để chống quét danh bạ. |
| 6 | Chờ hiện trạng thái `Xoá tìm kiếm` | — | *(chờ kết quả lọc)* |
| 7 | Gõ số điện thoại giả đầy đủ (`0900000010`) | Có | Khi gõ đủ mười số, truy vấn gửi ngầm nên không lộ số khách trên thanh địa chỉ. |
| 8 | Chờ hiện `Khách QA Giả 10` | — | *(chờ kết quả tìm)* |
| 9 | Bấm liên kết `Khách QA Giả 10` | Có | Bấm vào tên khách để mở hồ sơ chi tiết và lịch sử mua hàng. |
| 10 | Chờ hiện `Địa chỉ giao mặc định` | — | *(chờ tải hồ sơ khách)* |
| 11 | Khoanh vùng `#customer-detail` | — | Trang khách hàng không gắn trợ lý AI để dữ liệu cá nhân không bao giờ gửi ra ngoài. |
| 12 | Bấm nút `Sửa thông tin` | Có | Bấm Sửa thông tin khi cần cập nhật địa chỉ mặc định hoặc ghi chú chăm sóc khách. |
| 13 | Gõ ghi chú khung giờ nhận sáng | Có | Lưu thói quen nhận hàng ngắn gọn để các đơn sau phục vụ khách chu đáo hơn. |
| 14 | Bấm nút `Lưu thay đổi` | Có | Bấm Lưu thay đổi để cập nhật hồ sơ khách. |
| 15 | Chờ hiện ghi chú vừa lưu | — | *(chờ lưu hồ sơ)* |
| 16 | Cuộn tới khối `Đơn hàng` | — | Kéo xuống để xem thống kê mua hàng tự tính cùng lịch sử đơn và phiếu hoàn tiền. |
| 17 | Khoanh vùng khối `Đơn hàng` | Có | Từ bảng Đơn hàng của khách, người có quyền bấm thẳng sang từng đơn để đối chiếu. |
| 18 | Mở `/permissions/detail/?group=customer_service` | — | Với từng vai trò, hệ thống tự giới hạn dữ liệu khách theo đúng phạm vi công việc. |
| 19 | Cuộn tới `[data-testid='scope-list']` | — | Nhân viên gọi xác nhận không mở được danh bạ chung và chỉ thấy đơn đang cần gọi. |
| 20 | Khoanh vùng `[data-testid='scope-list']` | Có | Đơn ngoài phạm vi sẽ tự che số điện thoại, còn phiếu giao quá bảy ngày tự ẩn khách. |

---

### E11 — Nhân sự và phân quyền (`e11_staff_permissions.py`)

| Bước | Hành động trên màn | Zoom | Lời thoại (`≤ 20 từ/câu`) |
|---|---|---|---|
| 1 | Giữ khung mở đầu | — | Chào anh chị, phần này hướng dẫn Chủ thêm nhân viên, gán vai, chỉnh phạm vi và khoá tài khoản. |
| 2 | Mở `/staff/` | — | Từ khu Quản trị ở menu trái, Chủ mở màn Nhân sự để quản lý tài khoản và nhóm quyền. |
| 3 | Bấm nút `Thêm nhân viên` | Có | Bấm Thêm nhân viên để cấp tài khoản mới cho người vừa nhận việc. |
| 4 | Gõ `staff_demo_01` vào `Tên đăng nhập` | Có | Tên đăng nhập viết liền không dấu và cố định vĩnh viễn để giữ dấu vết nhật ký. |
| 5 | Gõ `Nhân viên Kho Mới (giả)` vào `Tên hiển thị` | Có | Điền tên hiển thị dễ nhận biết trên các phiếu vận hành hằng ngày. |
| 6 | Gõ `0900000955` vào `Số điện thoại` | Có | Nhập số điện thoại nội bộ để liên hệ khi bàn giao ca. |
| 7 | Chọn nhóm `Nhân viên kho` | Có | Chọn nhóm Nhân viên kho để cấp bộ quyền nhập lô, soạn hàng và kiểm kê. |
| 8 | Bấm nút `Tạo ngẫu nhiên` mật khẩu tạm | Có | Bấm Tạo ngẫu nhiên để sinh mật khẩu tạm; lần đầu đăng nhập nhân viên phải tự đổi mới. |
| 9 | Bấm nút `Tạo tài khoản` | Có | Bấm Tạo tài khoản để hoàn tất cấp tài khoản mới. |
| 10 | Bấm nút `Xong` trên hộp thông tin đăng nhập | Có | Chép mật khẩu tạm gửi riêng cho nhân viên rồi bấm Xong. |
| 11 | Bấm mở hồ sơ `Nhân viên Kho Mới (giả)` | Có | Mở hồ sơ nhân viên vừa tạo để gán thêm vai hoặc quản lý trạng thái làm việc. |
| 12 | Bấm nút `Đổi nhóm` | Có | Khi nhân viên kiêm thêm việc giao hàng, Chủ bấm Đổi nhóm. |
| 13 | Đánh dấu thêm nhóm `Nhân viên giao` | Có | Đánh dấu thêm nhóm Nhân viên giao; hệ thống tự động cộng dồn quyền của hai nhóm. |
| 14 | Bấm nút `Lưu nhóm` | Có | Bấm Lưu nhóm, quyền mới áp dụng ngay mà không làm đổi chứng từ cũ. |
| 15 | Mở `/permissions/` | — | Mở mục Phân quyền để xem ma trận việc được làm giữa năm nhóm nhân sự. |
| 16 | Khoanh vùng cột `Chỉ Chủ` | Có | Các quyền xem giá vốn, báo cáo lãi lỗ và xác nhận hoàn tiền luôn khoá riêng cho Chủ. |
| 17 | Bấm mở nhóm `Nhân viên kho` | Có | Bấm vào nhóm Nhân viên kho để kiểm soát phạm vi dữ liệu nhìn thấy của cả nhóm. |
| 18 | Cuộn tới `[data-testid='scope-list']` | — | Khối Phạm vi dữ liệu quy định nhóm được thấy mọi phiếu hay chỉ phiếu tạo trong ngày. |
| 19 | Khoanh vùng `[data-testid='scope-list']` | Có | Khi mở rộng mục Có dữ liệu khách, hệ thống luôn hỏi xác nhận lần hai để bảo mật. |
| 20 | Mở lại `/staff/` | — | Quay lại Nhân sự để khoá tài khoản khi nhân viên nghỉ việc. |
| 21 | Bấm mở hồ sơ `Nhân viên Kho Mới (giả)` | Có | Mở hồ sơ nhân viên cần ngừng quyền truy cập. |
| 22 | Bấm nút `Thao tác khác` (`…`) | Có | Hệ thống không xoá tài khoản để bảo toàn lịch sử chứng từ, chỉ dùng thao tác Cho nghỉ. |
| 23 | Chọn mục `Cho nghỉ` | Có | Chọn Cho nghỉ; nếu người này còn giữ phiếu đang giao thì hệ thống sẽ chặn lại. |
| 24 | Bấm nút xác nhận `Cho nghỉ` trong hộp thoại | Có | Xác nhận Cho nghỉ để khoá đăng nhập và đăng xuất khỏi mọi thiết bị ngay lập tức. |
| 25 | Khoanh vùng `#staff-detail` | — | Tài khoản chuyển sang Đã nghỉ, còn chứng từ cũ vẫn giữ nguyên tên người thực hiện. |
