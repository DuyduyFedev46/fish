# QA — Cài Shop Cá Về lên màn hình điện thoại (S1–S8) · lần 1 · 2026-12-13

```mermaid
flowchart TD
  A["Bản build staging, off, production và gỡ khẩn"] --> B["Kiểm cài được, mất mạng, bản mới, gỡ khẩn"]
  A --> C["Kiểm gợi ý cài trên Android, iPhone, Zalo, Facebook"]
  A --> D["Kiểm trả tiền không bị trả hai lần, 8 tình huống ngoài đường thuận"]
  B --> E["Hồi quy 4 bộ e2e và 3 bộ kiểm hàm thuần"]
  C --> E
  D --> E
  E --> F{"Có lỗi chặn?"}
  F -- "không" --> G["APPROVED, chờ Duy thử trên iPhone và Android thật"]
  F -- "có" --> H["REJECTED, giao dev sửa"]
  G --> I{"Duy thử máy thật đạt?"}
  I -- "đạt" --> J["Gộp main, lên staging cho UAT"]
  I -- "không" --> K["Dừng S7 hoặc gỡ khẩn, báo Duy"]
```

> QA (worker Sonnet `qa-tester`) · nhánh `claude/gallant-ptolemy-rm8p7i` @ `e1a0327` · trình duyệt Playwright Chromium (giả lập
> iPhone 13, Pixel 7, 360 px + 1280 px) · BE Django 5.2.18 thật + SQLite tạm · dữ liệu cá nhân 100% giả.
> Ảnh bằng chứng: `frontend/e2e/shots/install-app-qa/` (35 ảnh, đã gitignore, không commit).

## Kết luận: **APPROVED** — không có lỗi chặn; phần máy thật (iPhone, Android) còn ⏸ chờ Duy thử trên staging

Lớp chạy nền, màn mất mạng, bản mới, bản gỡ khẩn, gợi ý cài và chống trả hai lần đều chạy đúng trong trình duyệt thật. Cố tình
làm khó S7 bằng 8 tình huống ngoài đường thuận, mỗi tình huống chạy ở 360 và 1280 (bấm đúp, API tra đơn lỗi 500, đổi đơn trong cùng phiên, iPhone không có mã phiên, tiền về
lúc khách đang đứng ở cảnh báo, bfcache, hết giờ giữ chỗ): **không lần nào mở cổng lần hai khi chưa hỏi chắc, `checkout_attempts`
trong DB khớp từng ca, số đơn không tăng ngoài đơn do kịch bản tạo, không lộ dữ liệu cá nhân**. Hai lỗi của Tech Lead soát
(R1 High, R2 Medium) đã đóng và được QA chạy lại. Điều kiện còn lại để lên production: Spike 2 trên máy thật (mục 5), tên miền
thật và logo Lộc duyệt (ngoài phạm vi QA).

## Tổng: 839 ca · ✅ 837 · ❌ 0 · ⏸ 2 (bỏ qua có lý do) · cộng các AC chỉ kiểm được trên máy thật (mục 5)

| Nhóm | Số ca | Kết quả | Nguồn |
|---|---:|---|---|
| Hàm thuần `test-gateway-return` / `test-order-state` / `test-install-prompt` | 56 + 101 + 73 = 230 | ✅ 230 | `frontend/scripts/*.mjs` |
| QA tĩnh: cài được, mất mạng thật, bản mới, gỡ khẩn, bản `off`, header Firebase | 51 | ✅ 51 | `frontend/e2e/install_app_qa_static.py` (QA viết) |
| QA động: S4–S6 trên thiết bị giả lập, S7 ngoài đường thuận, quét dữ liệu cá nhân | 63 | ✅ 63 | `frontend/e2e/shop_install_app_qa.py` + `run_install_app_qa.py` (QA viết) |
| Hồi quy e2e `general_rules` | 205 (+1 ⏸) | ✅ 205 | `run_shop_e2e.py` |
| Hồi quy e2e `full_flow` | 137 | ✅ 137 | như trên |
| Hồi quy e2e `install_app` (bài của dev) | 72 (+1 ⏸) | ✅ 72 | như trên |
| Hồi quy e2e `payment_choice` | 79 | ✅ 79 | như trên |

2 ca ⏸ (không phải lỗi): `axe-core ở 360` (máy không có axe-core, không cài thêm) và `S2 cắt mạng bằng set_offline` (Playwright
không áp `set_offline` cho lớp chạy nền; QA **đã thay bằng cắt mạng thật**, dừng hẳn máy chủ tĩnh, xem mục 2).

## 1. Theo AC

Ký hiệu: ✅ đạt có bằng chứng chạy thật · ⏸ chưa kiểm được ở môi trường này (kiểm tay trên máy thật/staging, mục 5).
Cột "Bằng chứng": **T** = bài QA tĩnh, **Đ** = bài QA động, **Dev** = bộ `install_app` của dev (QA đã chạy lại, xanh), **U** = hàm thuần.

### S1 — Cài được

| AC | KQ | Bằng chứng |
|---|---|---|
| S1-AC1 | ✅ (⏸ Lighthouse trên máy thật) | T: CDP `Page.getInstallabilityErrors` = `[]`; `getAppManifest` không lỗi, `start_url` `/`, `scope` `/`, `display` `standalone`; SW đăng ký scope `/`, kiểm soát trang sau lần tải lại |
| S1-AC2 | ✅ | T: 3 biểu tượng 192/512/maskable tải 200, **đọc đúng kích thước PNG**; manifest không có `cangca`/`Lộc`/`LOGO`; `apple-touch-icon` 180×180 RGB nền trắng. QA xem ảnh `icon-512.png`: logo "CÁ VỀ SEAFOOD" thật của Lộc. **Lệch story**: story ghi chữ trắng nền `#0E3A73`, thực tế là logo thật, xem mục "Lệch story" |
| S1-AC3 | ✅ | T: `<head>` có `theme-color` `#00709E`, `apple-touch-icon`, `apple-mobile-web-app-title` "Cá Về", favicon. Dev: có thẻ cho iPhone toàn màn hình. **Lệch story** về mã màu (`#1F66D1` → `#00709E`) |
| S1-AC4 | ✅ phần giả lập · ⏸ máy thật | Đ: giả lập standalone (vá `matchMedia`, Chromium không cho CDP đặt display-mode): trang chủ có giá, không màn đăng nhập, không dải cài. Ảnh `s1-standalone-home-360.png`. Mở từ biểu tượng thật: mục 5 |
| S1-AC5 | ✅ | T: `short_name` staging "Cá Về (thử)" (11 ký tự ≤ 12); `check-pwa-build --mode production` xanh (tên "Cá Về"); `--mode staging` xanh |
| S1-AC6 | ✅ | T (build `off`): không `<link rel=manifest>`, 0 SW đăng ký, CDP `getAppManifest` rỗng, không `apple-mobile-web-app-capable`, 0 lỗi console. `check-pwa-build --mode off` xanh. Bật cờ rồi build lại: `--mode staging`/`production` xanh |
| S1-AC7 | ✅ | Đ: `erp-console` build (đã build cùng cờ staging): không link manifest, 0 SW, `/sw.js` 404, hai tệp manifest 404. Dev: kiểm tương tự |
| S1-AC8 | ✅ | T: `service_workers="block"` và xoá hẳn `navigator.serviceWorker`: 0 lỗi console, 0 pageerror, trang vẫn hiển thị |
| S1-AC9 | ✅ | T: header `X-Robots-Tag: noindex` + CSP vẫn có trên `/` và cả `/sw.js` khi thêm quy tắc mới (khối `**` còn nguyên, dùng header thật của `firebase.staging.json`). So chữ trong `<body>` của `/`, `/blog/`, `/shop/` giữa bản `off` và `staging`: **giống hệt** |

### S2 — Mất mạng, không giữ gì của đơn

| AC | KQ | Bằng chứng |
|---|---|---|
| S2-AC1 | ✅ | T (cắt mạng THẬT, 360 + 1280): điều hướng `/shop/`, trang đơn, `/shop/checkout/`, `/blog/` đều ra màn "Bạn đang không có mạng" + nút "Thử lại"; không có giá, mã đơn, tên, SĐT; không cuộn ngang. Ảnh `s2-offline-360.png`, `s2-offline-1280.png` |
| S2-AC2 | ✅ | T: bật mạng, bấm "Thử lại" → về đúng `/shop/`, hết màn offline |
| S2-AC3 | ✅ | T + Đ: Cache Storage luôn **đúng 1 kho `shop-offline-v1` với đúng 2 mục** (`/offline/`, `/brand/icon-192.png`) sau khi duyệt giỏ, checkout, trang đơn kèm mã, tra đơn, blog; và sau **đặt đơn thật qua giao diện** với SW chạy |
| S2-AC4 | ✅ | T: mất mạng ở `/shop/orders/?code=…&result=success` và `/shop/checkout/` chỉ thấy màn mất mạng, không mã đơn/giá/PII |
| S2-AC5 | ✅ | Dev (`payment_choice` C4 "mất mạng khi tạo đơn": popup, không đơn, ở lại form; thử lại đúng 1 đơn cùng `client_request_id`) |
| S2-AC6 | ✅ | Đ: sau đặt đơn thật, `localStorage`/`sessionStorage`/cookie không có tên, SĐT, địa chỉ; khoá mới chỉ `shop_install_prompt_v1`, `shop_install_visit_v1`, `shop_app_launched_v1` |
| S2-AC7 | ✅ | T: mọi yêu cầu mạng của trang chủ chỉ tới Shop và API (không bên thứ ba) |

### S3 — Bản mới và gỡ khẩn

| AC | KQ | Bằng chứng |
|---|---|---|
| S3-AC1 | ✅ (⏸ glob thật trên Firebase) | T: header theo `firebase.staging.json`: `/sw.js`, `/manifest.staging.webmanifest`, `/offline/`, `/offline/index.html` đều `no-cache`; `/brand/**` 1 ngày. `firebase.json` và `firebase.staging.json` **khớp từng quy tắc**. Sau deploy staging cần `curl -sI …/offline/` (mục 5) |
| S3-AC2 | ✅ | T: deploy bản B (`SW_VERSION=2` + chữ mới): sau ≤ 2 lần mở chỉ còn kho `shop-offline-v2`, v1 bị xoá; mất mạng thấy màn offline bản B; không xoá dữ liệu trình duyệt |
| S3-AC3 | ✅ | T: bản mới kích hoạt khi khách đứng yên ở trang: **trang không tự tải lại** (biến trong bộ nhớ trang còn nguyên), kho đã sang v3 |
| S3-AC4 | ✅ | T: (a) bản gỡ `sw-kill` thay `sw.js`: ngay **lần mở 1** SW bị huỷ, Cache Storage rỗng; sau gỡ mất mạng là lỗi trình duyệt thường, không còn màn offline của app. (b) deploy build `off` lên máy còn SW cũ: `PwaRegister` dọn SW + kho `shop-*` trong lần mở 1 |
| S3-AC5 | ✅ | T + Dev: trang vẫn tải qua lần chuyển bản; API không qua SW (khác nguồn, SW bỏ qua) |
| S3-AC6 | ✅ | Runbook `doc/ops/shop-app-go-khan.md` **chạy thật xanh** (mục 4) |

### S4 — Gợi ý cài Android

| AC | KQ | Bằng chứng |
|---|---|---|
| S4-AC1 | ✅ | Đ (Pixel 7 UA, 360): lần 1 ẩn, lần 2 hiện "Thêm Cá Về vào màn hình chính" + "Cài" + "Để sau", không cuộn ngang; ở `/shop/` dải **không đè** nút mua/thêm giỏ (đo hộp bao). Ảnh `s4-android-prompt-360.png`, `s4-android-shop-360.png` |
| S4-AC2 | ✅ | Đ + Dev: lần mở đầu không hiện |
| S4-AC3 | ✅ | Dev: trang đơn đã trả hiện ngay lần đầu |
| S4-AC4 | ✅ phần giả lập · ⏸ hộp hệ điều hành thật | Dev: bấm "Cài" + đồng ý → ẩn hẳn, kể cả sau 90 ngày (sự kiện `beforeinstallprompt` giả) |
| S4-AC5 | ✅ phần giả lập | Dev: đồng hồ giả, ngày 29 không hiện, ngày 31 hiện lại; máy chỉ lưu cờ + ngày |
| S4-AC6 | ✅ | Dev: giỏ, checkout, trang đơn chờ thanh toán không hiện |
| S4-AC7 | ✅ | Đ: standalone (giả lập) với `visits=5` + có sự kiện cài → **không hiện**; máy tính 1280 có sự kiện cài → không hiện; UA lạ → không hiện. Ảnh `s4-desktop-home-1280.png` |
| S4-AC8 | ✅ | U (`shouldShow` với `pwaEnabled=false` luôn `null`) + T (build `off` không manifest nên Chrome không bắn sự kiện cài) |
| S4-AC9 | ✅ | Đ: sau "Để sau", `localStorage` chỉ có `visits`, `dismissed_at`, `installed`; không có yêu cầu mạng phát sinh từ dải |

### S5 — iPhone hướng dẫn 3 bước

| AC | KQ | Bằng chứng |
|---|---|---|
| S5-AC1 | ✅ | Đ (iPhone 13 UA, 360): lần mở thứ 2 hiện dải + "Xem cách" + "Để sau". Ảnh `s5-ios-bar-360.png`, `s5-ios-bar-1280.png` |
| S5-AC2 | ✅ | Đ: bấm "Xem cách" → hộp 3 bước (Chia sẻ → "Thêm vào MH chính" → "Thêm"), có nhãn trợ năng, vừa 360 px, Escape đóng. Ảnh `s5-ios-guide-360.png` |
| S5-AC3 | ✅ | Đ: "Đã thêm" ghi cờ ẩn 30 ngày |
| S5-AC4 | ✅ | Đ: iPhone Chrome (`CriOS`) hiện "Mở bằng Safari để thêm Cá Về vào màn hình chính", không nút "Cài". Ảnh `s6-ios_chrome-360.png` |
| S5-AC5 | ✅ | Dev + Đ: standalone/đã mở từ biểu tượng không hiện |
| S5-AC6 | ⏸ máy thật | Mục 5, Spike 1 bước 0 |
| S5-AC7 | ✅ | Đ: iPhone ở giỏ và checkout không hiện dù `visits=5` |

### S6 — Zalo, Facebook

| AC | KQ | Bằng chứng |
|---|---|---|
| S6-AC1 | ✅ | Đ: Zalo (Android), Facebook (iOS `FBAN`), Messenger (`FB_IAB`) hiện "Mở bằng trình duyệt để thêm Cá Về vào màn hình chính" + hướng dẫn ngắn, **không nút "Cài"**. Ảnh `s6-zalo-360.png`, `s6-facebook-360.png`, `s6-messenger-360.png` |
| S6-AC2 | ✅ | Đ: UA lạ → không dòng nhắc nào |
| S6-AC3 | ✅ | Dev: "Để sau" ẩn 30 ngày |
| S6-AC4 | ✅ | Đ: trong Zalo thêm giỏ được; giỏ/checkout không hiện dòng nhắc. ⏸ mở thật trong Zalo: mục 5 |

### S7 — Trả tiền trong app, không trả hai lần

| AC | KQ | Bằng chứng |
|---|---|---|
| S7-AC1 | ✅ phần giả lập · ⏸ máy thật | Đ B6: IPN báo đã nhận tiền khi khách đang đứng ở cảnh báo → trang **tự đổi** sau 9 giây (nhịp 10 giây), hết nút thanh toán, không bấm gì |
| S7-AC2 | ⏸ máy thật | Mục 5, Spike 2 (khung Safari nhúng chỉ có trên iPhone thật) |
| S7-AC3 | ✅ | Đ B4 (iPhone 13 UA, không `sessionStorage`, 360 + 1280, cả `result=success` lẫn `cancel`): hiện ô tra mã + SĐT và câu nhắc quay lại app; **không gọi tra đơn theo token, không lộ tên/SĐT/địa chỉ/đơn**; SĐT sai → vẫn ở ô tra, không lộ gì; SĐT đúng → thấy đơn. Ảnh `s7-b4-*.png` |
| S7-AC4 | ✅ | Đ B2: chọn "Tôi đã chuyển, chờ kiểm tra" → vào màn chờ tiền `result=success`, không mở cổng, không đơn mới. Dev: tải lại trang giữ trạng thái nhờ mã trong phiên |
| S7-AC5 | ✅ | Đ B1, B2, B3, B6, B7 (mục 3) + Dev (16 ca) + U (`requiresRepayConfirm`) |
| S7-AC6 | ✅ | Đ B8: đơn quá hạn giữ chỗ → "Hết thời gian giữ hàng… chưa bị trừ tiền", trạng thái DB `AUTO_CANCELLED`, không nút mở cổng, không cảnh báo mở cổng |
| S7-AC7 | ✅ | Đ: Cache Storage chỉ 2 mục sau luồng thật; URL, storage, console không PII |

### S8 — Ảnh sản phẩm (Could)

| AC | KQ | Bằng chứng |
|---|---|---|
| S8-AC1…AC4 | ⏸ không làm | Theo 02b §7 và 03-dev-notes-fe-a: S8 **không làm đợt này**. Mặt trái đã kiểm: Cache Storage không có ảnh nào (chỉ 2 mục), nên S8-AC3/AC4 (không lưu giá, tồn, ảnh API/ERP) đang đúng |

## 2. Dịch vụ nền, ngoại lệ và biên (phần kỹ thuật)

- **Cắt mạng thật.** `set_offline` của Playwright **không áp cho `fetch` của lớp chạy nền**: lần đầu QA thấy ba trang vẫn "tải
  được" khi tắt mạng (`from_service_worker=True`), suýt kết luận sai. QA đổi sang dừng hẳn máy chủ tĩnh; kết quả đúng: mọi điều
  hướng ra màn offline. Đây là hạn chế của công cụ test, **không phải lỗi sản phẩm**; bài của dev đã ghi ⏸ đúng chỗ này.
- **CSP thật.** Bài QA tĩnh phục vụ kèm header của `firebase.staging.json` (đổi host API sang localhost). Lớp chạy nền
  (`worker-src 'self' blob:`), manifest và inline script của Next chạy dưới CSP mà không lỗi console.
- **Cache Storage không phình.** Duyệt 6 loại trang (giỏ, checkout, tra đơn, trang đơn có mã, blog, shop) rồi liệt kê lại: vẫn đúng
  2 mục. Lớp chạy nền không `cache.put` ở `fetch` nên không có đường nào lưu HTML.
- **Bản mới khi khách đang ở checkout**: không tải lại giữa chừng (S3-AC3).
- **Máy từng cài staging, production deploy build `off`**: lớp (a) dọn sạch trong lần mở 1 (mục S3-AC4).
- Phân quyền theo Group, giá vốn: **không áp dụng** (đợt này không đổi BE/API/DB). Đã kiểm gián tiếp: manifest, `sw.js`, màn offline, Cache
  Storage không chứa giá, mức tồn hay giá vốn.

## 3. S7 chống trả hai lần: các ca QA tự nghĩ (ngoài đường thuận), chạy ở 360 và 1280

Mỗi ca đo thêm **DB thật**: `SalesOrder.checkout_attempts` của đơn và tổng số đơn.

| Ca | Tình huống | Mong đợi | KQ |
|---|---|---|---|
| B1 | Đơn đã mở cổng lần 1 (cổng ở khung nhúng). Khách **bấm ĐÚP** "Thanh toán lại", rồi **bấm ĐÚP** "Tôi chưa chuyển, thanh toán" | Bấm đúp lần 1 chỉ ra **1** hộp hỏi chắc, chưa gọi API/cổng. Bấm đúp xác nhận chỉ **1** lần checkout + **1** lần mở cổng; `checkout_attempts` 1 → 2 | ✅ |
| B2 | Mở cổng lần 1, quay về app: API tra đơn trả **500**, bắn `visibilitychange` dồn 3 lần, bấm nhanh "Thanh toán" | Hộp hỏi chắc hiện ngay; cổng vẫn 1 lần; DB `checkout_attempts` = 1; Escape đóng hộp không mở cổng; "Tôi đã chuyển" → màn chờ tiền, không đơn mới | ✅ |
| B3 | **Đổi đơn** trong cùng phiên: mở cổng cho đơn A, đổi URL sang đơn B (không tải lại), rồi quay lại A | B **không** thừa hưởng cảnh báo của A; B lần đầu bấm "Thanh toán" mở cổng thẳng, không hộp hỏi thừa; A không bị đếm thêm; quay lại A có cảnh báo + "Thanh toán lại" | ✅ |
| B4 | **iPhone ngoài app, thiếu mã phiên** (cổng đưa về Safari khác bộ nhớ app), `result=success` và `cancel` | Ô tra mã + SĐT, nhắc quay lại app; không lộ gì; SĐT sai không lộ; SĐT đúng thấy đơn; `checkout_attempts` = 0 | ✅ |
| B5 | Android Chrome thường, chưa từng mở bằng biểu tượng, vào `result=success` | Không hiện câu "quay lại app" thừa | ✅ |
| B6 | Tiền **về trong lúc** khách đứng ở cảnh báo (IPN nội bộ) | Trang tự đổi sang đã nhận trong ≤ 24 giây (thực tế 9 giây), không cần bấm, 0 lần mở cổng, `checkout_attempts` vẫn 1 | ✅ |
| B7 | Trang kẹt "Đang chuyển…" rồi `pageshow` `persisted` (bfcache) | Nút mở khoá, bấm lại vẫn qua hộp hỏi chắc, cổng vẫn 1 lần, `checkout_attempts` = 1 | ✅ |
| B8 | Hết giờ giữ chỗ khi khách rời app | Đơn huỷ như web, không nút mở cổng, không cảnh báo mở cổng, 0 lần mở cổng | ✅ |

Tổng kết DB: sau toàn bộ nhóm B, **số đơn tăng đúng bằng số đơn kịch bản tự dựng bằng API (16)**, không có đơn nào phát sinh từ
thao tác của khách trong các ca. Ảnh: `s7-b1-dialog`, `s7-b2-dialog-after-500`, `s7-b2-wait-money`, `s7-b3-back-to-A`, `s7-b4-*`,
`s7-b6-paid`, `s7-b8-expired` (đủ 360 + 1280).

Hai ca của Tech Lead soát (**R1**: quay về app bấm nhanh trước khi biết mốc mở cổng; **R2**: runbook gỡ khẩn dừng giữa chừng) đã
**đóng**: R1 được B2 và bài Dev (`S7-AC5 quay về app + bấm nhanh…`, `refresh() lỗi mạng…`) phủ, xanh; R2 xanh ở mục 4.

## 4. Runbook gỡ khẩn chạy thật

Chạy đúng lệnh của `doc/ops/shop-app-go-khan.md` bước 1–2 trong worktree (build trỏ staging cloud, không deploy):

```
$ cp frontend/scripts/sw-kill.js frontend/public/sw.js && node --check frontend/public/sw.js
CHECK_OK
$ cd frontend && NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=https://cangca-api-staging-675411800433.asia-southeast1.run.app npm run build
○  (Static)  prerendered as static content
$ node scripts/check-pwa-build.mjs --mode off --kill-switch
check-pwa-build (--mode off --kill-switch): XANH — bản build gỡ khẩn (sw-kill) đạt hợp đồng.
$ node scripts/check-no-mock.mjs
check-no-mock: XANH — không thấy seed mock nào trong bản build.
$ grep -c unregister out/sw.js → 1 ; grep -c 'addEventListener("fetch"' out/sw.js → 0 ; rel="manifest" trong index.html → 0
```

Rồi **chạy trong trình duyệt** (mục S3-AC4): máy có SW staging + kho `shop-offline-v1`, deploy bản gỡ → lần mở 1: 0 SW, 0 kho; mất
mạng là lỗi trình duyệt thường. Sau đó `git checkout public/sw.js` và build lại các bản khác, working tree sạch. Kiểm tệp trên
máy chủ thật (`curl …/sw.js | grep -c unregister`) chỉ làm được sau deploy.

## 5. Cần kiểm trên máy thật (Spike 2, 02b §6.4) — Duy thử trên staging

**Chưa làm được trong môi trường QA, không ghi ✅.** Cần 1 iPhone (ghi model, iOS) + 1 Android (ghi model, Android, Chrome), SePay
sandbox, dữ liệu giả (tên "Khách Thử", SĐT `0900000001`), quay màn hình mọi bước. **Làm sau khi staging đã có bản này.**

Trước khi thử, QA đề nghị điều phối chạy 2 lệnh trên staging:
`curl -sI https://cangca-loc-staging.web.app/offline/ | grep -i cache-control` (xem glob `/offline/**` có khớp `/offline/`, S3-AC1) và
`curl -sI https://cangca-loc-staging.web.app/sw.js | grep -i cache-control` (phải `no-cache, max-age=0`).

| # | Máy | Bước | Ghi lại | AC |
|---|---|---|---|---|
| 0 | Android | Chrome → ⋮ → "Cài đặt ứng dụng". Mở bằng biểu tượng "Cá Về (thử)" | Tên, biểu tượng đúng logo, **không thanh địa chỉ**; danh mục/giá giống bản web | S1-AC4 |
| 0 | iPhone | Safari → Chia sẻ → "Thêm vào MH chính". Mở bằng biểu tượng | Như trên; giỏ trong Safari **không** tự sang app (đúng, BR-BH-32) | S1-AC4, S5-AC6 |
| 1 | Android | Mở Shop 2 lần bằng Chrome (chưa cài) | Thấy dải "Thêm Cá Về vào màn hình chính"; bấm "Cài" → hộp hệ điều hành → biểu tượng lên màn hình, dải biến mất; thử bấm "Huỷ" ở hộp hệ điều hành (ẩn 30 ngày) | S4-AC1, AC4, AC5 |
| 2 | iPhone | Mở Shop 2 lần bằng Safari | Dải + hướng dẫn 3 bước khớp thật với giao diện iOS (vị trí nút Chia sẻ, dòng "Thêm vào MH chính") | S5-AC1, AC2 |
| 3 | cả hai | Mở link Shop **bên trong Zalo** rồi Facebook/Messenger | Dòng nhắc "Mở bằng trình duyệt…"; làm theo ••• → "Mở bằng trình duyệt" có tới được; vẫn đặt hàng được trong Zalo | S6-AC1, AC4 |
| 4 | cả hai | Trong app: thêm món, đặt đơn, bấm "Thanh toán". **Ghi cổng mở ở đâu** (cùng cửa sổ / khung Safari nhúng / trình duyệt ngoài) | Nơi mở cổng | S7-AC1, AC2 |
| 5 | cả hai | Trả thành công ở sandbox | Sau trả khách đứng ở đâu (app hay trình duyệt), thấy màn nào; có tự về trạng thái "đã nhận tiền" không | S7-AC1, AC2 |
| 6 | iPhone | Nếu bị đưa về Safari: đóng khung nhúng, quay lại app. **Ghi lại: đóng khung nhúng có bắn được sự kiện hiển thị lại không** (QA đã giả lập `visibilitychange` và `pageshow`, máy thật có thể khác; nếu nút kẹt "Đang chuyển…", ghi lại, TL đã đề nghị thêm `focus` ở R1) | Có cảnh báo "Bạn đã mở trang thanh toán lúc…", nút "Thanh toán lại", hộp hỏi chắc | S7-AC2, AC5 |
| 7 | cả hai | **Ngay sau khi trả**, trước khi tiền về, quay lại app, thử bấm "Thanh toán lại" → "Tôi chưa chuyển, thanh toán" | Có mở được hoá đơn thứ hai không. **Tiêu chí dừng (02b §6.4):** nếu nút mở cổng xuất hiện mà không có cảnh báo, hoặc cảnh báo có nhưng vẫn dễ trả hai lần khi tiền lần 1 đã trừ → **dừng S7, báo Duy** | S7-AC5 |
| 8 | cả hai | Đơn mới, ở cổng bấm **Huỷ** | Về đâu; D2 "Thanh toán chưa thành công". (R3: D2 hiện không qua hộp hỏi chắc, TL đã chấp nhận) | S7 |
| 9 | cả hai | Chuyển sang app ngân hàng 2 phút rồi quay lại; vuốt tắt hẳn app rồi mở lại | App có tải lại không; còn đúng trang đơn không; mất mã phiên thì tra bằng mã đơn + SĐT được không | S7-AC4 |
| 10 | Android + USB | `chrome://inspect` → Application → Cache Storage, Service Workers | Chỉ `shop-offline-v1` với 2 mục; URL không SĐT/tên/địa chỉ | S2-AC3, S7-AC7 |
| 11 | Android | Chế độ máy bay, mở app từ biểu tượng | Màn "Bạn đang không có mạng", không giá cũ | S2-AC1 |
| 12 | cả hai | Sau khi staging có bản B, mở app hai lần | Thấy bản mới, không gỡ cài | S3-AC2 |
| 13 | Android | Lighthouse (Chrome DevTools) mục Installability trên staging | Không còn lỗi | S1-AC1 |

## 6. Rò dữ liệu cá nhân (bất biến 9) và giá vốn

| Nơi | Kết quả |
|---|---|
| Cache Storage (sau đặt đơn thật, tra đơn, trang đơn kèm mã) | ✅ đúng `shop-offline-v1` 2 mục, không tên/SĐT/địa chỉ/mã đơn |
| `localStorage`, `sessionStorage`, cookie | ✅ không PII; khoá mới chỉ cờ kỹ thuật tiếng Anh. `sessionStorage` giữ mã tra đơn như thiết kế cũ |
| URL trước cổng, URL về từ cổng | ✅ không PII |
| Console, `pageerror` | ✅ không PII, 0 lỗi (đã bỏ lỗi do chính kịch bản chặn API/cắt mạng) |
| Trang đơn thiếu mã phiên (iPhone) | ✅ chỉ ô tra mã + SĐT; không đơn, không PII trước khi tra đúng |
| Bên thứ ba | ✅ chỉ Shop và API (S2-AC7) |
| Giá vốn | ✅ không thể lộ: đợt này không đổi API; manifest, `sw.js`, màn offline, cache không có số tiền |
| Ảnh QA | ✅ dữ liệu giả (SĐT `0900000xxx`, tên "Lê Thị Mẫu") |

## 7. Hồi quy

`general_rules` 205 ✅, `full_flow` 137 ✅, `install_app` 72 ✅, `payment_choice` 79 ✅. Logo fallback nằm trong `general_rules`
và `full_flow`; `check_naming` OK (6437 vi phạm cũ, không phát sinh mới); `sync_ai_workspace --check` OK. Không đổi `package.json`.

## Lỗi

**Không có lỗi chặn (không B1…).** Ghi nhận, không chặn:

| Mã | Mức | Điểm | Đề xuất |
|---|---|---|---|
| N1 | Low (lệch story, đã được điều phối chốt 12/12) | Story S1-AC2/AC3/Q9 ghi nền `#0E3A73`, thanh trạng thái `#1F66D1`, biểu tượng chữ "Cá Về"; thực tế dùng logo thật của Lộc và `#00709E` theo token `DESIGN.md` (TL soát đã ghi). Nội dung đúng tinh thần AC (không `cangca`/"Lộc"/ô "LOGO"), nhưng chữ AC không còn đúng | PO sửa chữ AC S1-AC2, S1-AC3, S1-AC5 cho khớp trước khi nghiệm thu |
| N2 | Low (thông tin) | Dải gợi ý chỉ hiện ở `/`, `/shop/`, `/blog/`, `/about/` (`ALLOWED_PATHS`, đúng 02b §5.3); khách vào thẳng trang chi tiết món sẽ không thấy dải. S4-AC1 chỉ nói "vào `/`" nên không trái | Chỉ ghi nhận |
| N3 | Low (thông tin) | Trang "Hết thời gian giữ hàng" còn nút "Đặt lại đơn này" (hành vi web cũ, S7-AC6 yêu cầu không có hành vi mới) | Không đổi |
| N4 | Low (thông tin) | `set_offline` của Playwright không áp cho SW nên bài `install_app` của dev ⏸ ca mất mạng; bài QA tĩnh (`install_app_qa_static.py`) đã phủ bằng cắt mạng thật | Có thể dev chuyển sang cách cắt mạng thật để bộ e2e chính tự phủ |

## Lệnh đã chạy (kèm output tóm tắt)

```
cd frontend && npm ci && npx tsc --noEmit           → 0 lỗi (TSC_OK)
node scripts/test-gateway-return.mjs                → 56/56 đạt
node scripts/test-order-state.mjs                   → 101/101 đạt
node scripts/test-install-prompt.mjs                → 73/73 đạt
NEXT_PUBLIC_USE_MOCK=0 NEXT_PUBLIC_API_BASE=http://localhost:8000 NEXT_PUBLIC_PWA_MODE=staging npm run build   → xong
node scripts/check-pwa-build.mjs --mode staging     → XANH
(--mode off, --mode production, --mode off --kill-switch)  → XANH cả ba
cd erp-console && npm ci                            → 0 vulnerabilities
python3 frontend/e2e/run_shop_e2e.py --suite general_rules --suite full_flow --suite install_app --suite payment_choice
  PASS general_rules: 205 đạt, 0 lỗi, 1 bỏ qua | PASS full_flow: 137 đạt, 0 lỗi, 0 bỏ qua
  PASS install_app: 72 đạt, 0 lỗi, 1 bỏ qua     | PASS payment_choice: 79 đạt, 0 lỗi, 0 bỏ qua
python3 frontend/e2e/install_app_qa_static.py --staging … --off … --kill …   → 51 PASS, 0 FAIL
python3 frontend/e2e/run_install_app_qa.py --skip-build                      → 63 PASS, 0 FAIL
python3 scripts/check_naming.py → OK, không phát sinh mới · python3 scripts/sync_ai_workspace.py --check → OK
```

Lượt chạy đầu của bài QA động có 8 ❌ **do lỗi kịch bản của QA** (đợi hoạt hình đóng hộp quá ngắn 200 ms, sai khoá số tiền khi gọi IPN,
sai chuỗi trạng thái huỷ `AUTO_CANCELLED`, nút tra cứu trùng tên với liên kết đầu trang ở 1280, quên chặn cổng ở nhóm quét PII, CDP
không đặt được `display-mode`); QA đã sửa kịch bản rồi chạy lại toàn bộ: 63/63 xanh. Lượt đầu của bài tĩnh có 13 ❌ do `set_offline` và
lỗi CORS khi API :8000 là máy chủ của người khác; đã đổi sang cắt mạng thật và chặn :8000, chạy lại 51/51 xanh. Không có ❌ nào là lỗi sản phẩm.

## Tệp QA thêm (không sửa code sản phẩm)

`frontend/e2e/install_app_qa_static.py`, `frontend/e2e/shop_install_app_qa.py`, `frontend/e2e/run_install_app_qa.py`
(chạy lại: `python3 frontend/e2e/run_install_app_qa.py`; bài tĩnh cần 3 thư mục build chép sẵn, xem docstring).
