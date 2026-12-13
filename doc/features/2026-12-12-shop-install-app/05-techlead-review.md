# Cài Shop Cá Về lên màn hình điện thoại — Tech Lead soát code trước QA

```mermaid
flowchart TD
  A["Diff lô S1 đến S8 trên nhánh lô"] --> B["Đối chiếu thiết kế 02b, luồng 02a, story 02"]
  B --> C["Lớp chạy nền và cờ bật tắt"]
  B --> D["Chống trả tiền hai lần ở trang đơn"]
  B --> E["Gợi ý cài, màu, thư viện, tài nguyên ngoài"]
  C --> F{"Có lỗi chặn QA?"}
  D --> F
  E --> F
  F -- "có: R1 và R2" --> G["CẦN SỬA, giao dev sửa rồi soát lại"]
  F -- "không" --> H["Chuyển QA"]
  G --> I{"Soát lại 13/12: R1, R2 đóng?"}
  I -- "đóng" --> H
```

> Tech Lead (worker Opus) · 2026-12-13 · Nhánh `claude/gallant-ptolemy-rm8p7i` @ `48c40fb` · Soát `git diff origin/main...HEAD`,
> chỉ phần của lô (bỏ hồ sơ `shop-category-rename` và phần main đã gộp).

## Kết luận: **APPROVED** sau soát lại 13/12 (lượt đầu CẦN SỬA: 1 High, 1 Medium, 3 Low)

Lớp chạy nền, cờ `NEXT_PUBLIC_PWA_MODE`, header Firebase, gỡ khẩn và gợi ý cài **đúng 02b**, không lộ dữ liệu khách, không thêm
package. Chặn QA ở **R1**: lớp 1 của S7 mở khoá nút trước khi biết máy chủ đã ghi mốc mở cổng, nên khách quay về app bấm nhanh
"Thanh toán" vẫn mở hoá đơn thứ hai **không qua hộp hỏi chắc**: đúng ca S7 phải chặn (BR-TT-13, BR-TT-19). **R2** làm runbook gỡ
khẩn dừng giữa chừng. Sửa R1, R2 rồi gửi lại soát nhanh; R3–R5 không chặn.

## Lỗi phải sửa

### R1 · High · Quay về app, nút "Thanh toán" bấm được trước khi trang biết đã mở cổng → bỏ qua cảnh báo và hộp hỏi chắc

- **Ở đâu:** `frontend/features/checkout/components/OrderScreen.tsx:270-287` (`onVisibilityChange`, `onPageShow`),
  `OrderScreen.tsx:229-233` (`warning` chỉ dựa `order.payment_pending_since`), `OrderScreen.tsx:343-352` (`pay()`).
- **Diễn biến:** lần đầu ở D1, `order.payment_pending_since = null`. Khách bấm "Thanh toán" → máy chủ ghi mốc → cổng mở. Khách
  trả xong, quay lại app (đóng khung Safari nhúng hoặc từ app ngân hàng). `onVisibilityChange` gọi `setPaying(false)` **ngay**,
  còn `refresh()` mới chạy. Trong khoảng chờ (API khởi động lạnh, mạng 4G chập chờn sau khi chuyển app, hay `refresh()` lỗi và bị
  nuốt ở `OrderScreen.tsx:253-255`), `order` vẫn là bản cũ → `repayWarning` ra `null` → nút ghi "Thanh toán", không có cảnh báo,
  `onPay` gọi thẳng `pay()` → hoá đơn `-2`. Nếu `refresh()` lỗi thì D1 không có nhịp hỏi lại (nhịp 10 giây chỉ bật khi đã có
  cảnh báo, `OrderScreen.tsx:297-303`) nên cửa sổ này **mở mãi** tới khi khách tự tải lại.
- **Vì sao High:** đây chính là ca "điểm nguy hiểm" 02b §6.1 và tiêu chí dừng ở 02b §6.4 bước 8. Không lộ dữ liệu, không mất
  tiền chắc chắn (máy chủ ghi tiền thừa để hoàn tay theo BR-TT-10), nhưng S7 không đạt.
- **Sửa (FE, không đổi API):**
  1. Trong `pay()`, khi đã mở cổng, nhớ mốc **trong bộ nhớ trang** (ví dụ `gatewayOpenedAt.current = new Date().toISOString()`,
     `useRef`, không lưu máy, không lên URL). Tính cảnh báo bằng
     `repayWarning({ state, payment_pending_since: order.payment_pending_since ?? gatewayOpenedAt.current }, screen)`.
     Như vậy ngay khi quay về, nút đã là "Thanh toán lại" và đi qua hộp hỏi chắc, bất kể `refresh()` nhanh hay lỗi. Xoá mốc khi
     đổi `code` (effect ở `OrderScreen.tsx:158-206`).
  2. Giữ `setPaying(false)` như hiện tại (để không kẹt "Đang chuyển…"), nhưng nhờ (1) nút đã an toàn.
  3. Thêm ca vào `scripts/test-gateway-return.mjs` nếu tách hàm chọn mốc ra `gatewayReturn.ts`, và một ca e2e: mở cổng (mock),
     chặn API tra đơn trả lỗi, giả `visibilitychange` → bấm nút chính phải mở hộp hỏi chắc, không gọi `checkout-session`.
- **Ghi thêm cho spike:** trên iPhone app đã cài, nếu đóng khung Safari nhúng **không** bắn `visibilitychange`/`pageshow`, nút sẽ
  kẹt "Đang chuyển…" (an toàn về tiền nhưng khách bí). QA ghi lại ở spike 2 bước 4; nếu kẹt, cân nhắc thêm
  `window.addEventListener("focus", …)` cùng xử lý với `onVisibilityChange` (vẫn an toàn nhờ sửa (1)).

### R2 · Medium · Runbook gỡ khẩn dừng ở bước kiểm bản build

- **Ở đâu:** `doc/ops/shop-app-go-khan.md:35-43` chép `sw-kill.js` đè `public/sw.js` rồi chạy
  `node scripts/check-pwa-build.mjs --mode off`; nhưng `frontend/scripts/check-pwa-build.mjs:89-90` bắt **mọi chế độ**
  `out/sw.js` phải chứa `"/offline/"` và `"/brand/icon-192.png"`, còn `frontend/scripts/sw-kill.js` không chứa hai chuỗi đó
  (`grep -c "offline\|brand" scripts/sw-kill.js` = `0`).
- **Hậu quả:** lúc gỡ khẩn (Shop trắng trang trên máy đã cài), người trực thấy kiểm build đỏ, dừng hoặc phải tự đoán có bỏ qua
  được không. Đúng lúc cần nhanh nhất.
- **Sửa:** `check-pwa-build.mjs` nhận biết bản tự huỷ: nếu `out/sw.js` chứa `registration.unregister()` và **không** có
  `addEventListener("fetch"` thì coi là bản gỡ khẩn hợp lệ (chỉ cho phép ở `--mode off`), bỏ hai kiểm trên; hoặc thêm cờ
  `--kill-switch` và ghi vào runbook. Chạy thử đúng 3 lệnh của bước 1–2 runbook trong worktree, dán output vào 03-dev-notes.

## Ghi chú không chặn

| Mã | Mức | Điểm | Đề xuất |
|---|---|---|---|
| R3 | Low | D2 "Thanh toán chưa thành công" (`result=cancel|error`) không qua hộp hỏi chắc dù máy chủ đã có mốc mở cổng: `gatewayReturn.ts:17` chỉ xét `screen === "payment"`. Đúng 02b §6.2 (chỉ D1). Ca hiếm: trả hoá đơn 1 ở ngân hàng, mở cổng lần 2 rồi bấm Huỷ → D2 → "Thanh toán lại" mở hoá đơn 3 | PO cân nhắc mở rộng Lớp 2 sang D2 ở đợt sau; không sửa trong lô này |
| R4 | Low | Bản build `off` (production) vẫn có `out/sw.js`, `out/manifest*.webmanifest`, `out/offline/` vì `public/` luôn được chép; trang **không** khai `<link rel="manifest">` và không đăng ký lớp chạy nền (`layout.tsx` khối `PWA_ENABLED`, `PwaRegister.tsx:14-18`), `check-pwa-build --mode off` kiểm điều này. Đúng 02b §3.6 | Chấp nhận. Lợi ích: `/sw.js` luôn tồn tại để lớp (b) gỡ khẩn chạy được |
| R5 | Low | `public/offline/index.html` có 11 mã hex trong CSS nội tuyến. Tất cả là token có trong `DESIGN.md`/`app/globals.css` (đã đối chiếu từng mã). Trang tĩnh tự đủ không nạp được `globals.css` (02b T5), và `public/` nằm ngoài phạm vi grep G7 | Chấp nhận; khi đổi token màu nhớ sửa tay tệp này và tăng `SW_VERSION` |

## Đã soát và đạt

**1. Lớp chạy nền (`frontend/public/sw.js`)**: khớp từng dòng khung 02b §3.3, chỉ đổi icon sang `/brand/icon-192.png` theo điều
phối chốt 12/12.
- Chỉ xử lý `GET` + `mode === "navigate"` cùng nguồn (`sw.js:31-33`); bỏ qua `/api/` cùng nguồn (`sw.js:34`); API thật khác
  nguồn nên không bao giờ qua lớp chạy nền. Không `cache.put` ở fetch: HTML trang đơn, checkout, tra đơn **không** được lưu.
- Precache đúng 2 mục `/offline/` + `/brand/icon-192.png` (`sw.js:7`); `activate` xoá mọi kho `shop-*` cũ (`sw.js:23`).
- Không `postMessage`, không `clients.navigate`, không tự tải lại giữa checkout.
- Đăng ký `updateViaCache: "none"` (`registerServiceWorker.ts:8`) + header `no-cache` cho `/sw.js`, `/*.webmanifest`,
  `/offline/**`; `/brand/**` 1 ngày, ở **cả hai** `firebase.json` và `firebase.staging.json`, không đụng khối `**` (CSP,
  `X-Robots-Tag`). Còn việc điều phối: sau deploy staging `curl -sI …/offline/` xem glob `/offline/**` có khớp `/offline/` không
  (02b §4).
- Gỡ khẩn: lớp (a) `removeServiceWorkers()` khi cờ `off` (`PwaRegister.tsx:14-18`), lớp (b) `scripts/sw-kill.js` đúng khung
  02b §3.7; runbook `doc/ops/shop-app-go-khan.md` có Mermaid, staging trước, production cần Duy duyệt (lỗi kiểm build: R2).
- `node --check public/sw.js` và `node --check scripts/sw-kill.js`: đạt.

**2. S7 chống trả hai lần**: ngoài R1, đạt.
- Không tạo đơn mới khi thanh toán lại: "Tôi chưa chuyển, thanh toán" gọi `pay()` cũ → `startCheckoutSession(order.order_code)`
  cùng đơn (`OrderScreen.tsx:343-352`); "Tôi đã chuyển" chỉ `router.replace` sang `?code=…&result=success` (màn D3 có sẵn).
- Không đổi API, không đổi `orderState.ts`, mã tra đơn vẫn ở `sessionStorage` (không lật quyết định 02b cũ §1.7).
- Không bypass xác minh SĐT: thiếu mã tra đơn thì `phase = "form"`, `LookupForm` giữ nguyên; `refresh()` thoát khi không có token
  (`OrderScreen.tsx:248-249`).
- Không lộ dữ liệu cá nhân khi thiếu mã phiên: `AppReturnHint` ở phase `form` chỉ hiện câu chữ cố định (`gatewayReturn.ts:40-57`),
  không đọc đơn; `GatewayReturnNotice` chỉ hiện giờ mở cổng; hộp hỏi chắc chỉ hiện mã đơn và chỉ khi đơn đã tra được.
- Khoá lưu máy mới chỉ là cờ kỹ thuật tiếng Anh (`shop_app_launched_v1`, `shop_install_prompt_v1`, `shop_install_visit_v1`).
- Gợi ý cài trên trang đơn chỉ ở `order`, `order_partial_cancel`, `delivered` (`gatewayReturn.ts:61-74`), `OrderFallback` là `off`.

**3. Cờ `NEXT_PUBLIC_PWA_MODE`**: `features/pwa/config.ts` đúng 02b §2.1, vắng cờ hoặc giá trị lạ là `off`. `layout.tsx` chỉ thêm
`manifest` + `appleWebApp` khi bật; `viewport.themeColor` luôn bật. `doc/ops/moi-truong.md`: staging truyền `staging`, production
không truyền cờ. `check-pwa-build.mjs --mode off` cấm `rel="manifest"` và thẻ `appleWebApp`. Hai tệp mô tả đúng 02b §2.2 (icon
`/brand/…`, `short_name` staging "Cá Về (thử)" 11 ký tự, không `cangca`/"Lộc").

**4. Thư viện, tài nguyên ngoài, màu**: `package.json`/`package-lock.json` không đổi. Không có URL `http(s)://` nào trong
`public/sw.js`, `public/offline/index.html`, `features/pwa/`, `features/install-prompt/`, hai component S7. Hex trong
`frontend/{app,components,features,lib}` chỉ ở `features/pwa/config.ts:15` (`THEME_COLOR`, miễn trừ G7 có lý do ở
`e2e/shop_general_rules.py:1174-1177`). Offline: R5.

**5. Lệch thiết kế so với 02b**: không có lệch chưa ghi. Những chỗ khác 02b đều theo "Điều phối chốt 12/12" (bộ icon `/brand/`,
không khối `icons` trong layout) hoặc đổi màu chủ đề `#1F66D1` → `#00709E` theo việc logo thật (token `--accent` hiện hành của
`DESIGN.md`). Gợi ý cài thêm điều kiện nhường chỗ thanh dính đáy (`promptRules.ts:64`, S4-AC1) là chặt hơn 02b, không trái.

## Cổng kiểm chứng (worktree, 2026-12-13)

```
$ cd frontend && npm ci
added 92 packages, and audited 93 packages in 4s
found 0 vulnerabilities            (exit 0, không --legacy-peer-deps)
$ npx tsc --noEmit
(exit 0, không lỗi)
$ node scripts/test-gateway-return.mjs
test-gateway-return: 41/41 đạt     (exit 0)
$ node --check public/sw.js && node --check scripts/sw-kill.js
(đạt)
```

Không chạy build/e2e trong lượt soát này (không bắt buộc ở spec; QA chạy `install_app` + `general_rules` + `full_flow`).

## Giao lại

- **FE-C** (hoặc một worker FE): sửa R1 ở `OrderScreen.tsx` (+ `gatewayReturn.ts`, test, e2e `shop_install_app.py`).
- **FE-A**: sửa R2 ở `scripts/check-pwa-build.mjs` (+ một dòng runbook nếu thêm cờ).
- Sau khi sửa: Tech Lead soát lại riêng R1, R2 rồi chuyển QA.

## Soát lại 13/12 (R1, R2) — **APPROVED**

> Soát `git diff 9b7b6ea..529fb6c` (commit `529fb6c`, nhánh `DuyduyFedev46/claude-install-app-r1r2`, đã fast-forward vào
> `claude/gallant-ptolemy-rm8p7i`): `OrderScreen.tsx`, `gatewayReturn.ts`, `check-pwa-build.mjs`, `shop-app-go-khan.md`,
> `test-gateway-return.mjs`, `e2e/shop_install_app.py`.

### R1 — đóng

| Khe | Cơ chế đóng | Chỗ |
|---|---|---|
| Bấm nhanh trước khi `refresh()` xong | Mốc cục bộ ghi **ngay sau** `startCheckoutSession` thành công, trước khi chuyển sang cổng; `onPay` đọc thẳng `gatewayOpenedAt.current` (không chờ render) nên dù state chưa cập nhật vẫn vào hộp hỏi chắc | `OrderScreen.tsx:418-419`, `:531-543` |
| `refresh()` lỗi mạng hoặc đang chạy | `requiresRepayConfirm` trả `true` khi `refreshInFlight` hoặc `refreshFailed` (cờ chỉ hạ khi có lượt tra thành công) | `gatewayReturn.ts:52-56`, `OrderScreen.tsx:287-318` |
| Mất mốc khi khách tải lại trang | Trang mới tra đơn từ máy chủ, `payment_pending_since` đã có → cảnh báo như cũ | `gatewayReturn.ts:16-25` (ưu tiên mốc máy chủ) |
| Đổi đơn | `resetGatewayTracking()` khi đổi `code` hoặc tra đơn khác bằng form; `codeEpoch` bỏ kết quả `refresh()` của đơn cũ về muộn | `OrderScreen.tsx:145-155`, `:186-194`, `:394-397`, `:300` |
| Mốc cục bộ lưu ở đâu | Chỉ `useRef` + `useState` trong bộ nhớ trang; không `localStorage`, không URL. Ghi chú: nút "Tôi đã chuyển" truyền mốc này vào `pendingStart()` làm giá trị đầu cho khoá **có sẵn** `shop_pending_since_v1` (sessionStorage, chỉ `{code, at}`, trước đây ghi `Date.now()`); không thêm khoá mới, không dữ liệu khách | `OrderScreen.tsx:57-72` |
| Dialog mở được khi chưa có cảnh báo | Điều kiện mở đổi sang `canShowRepayDialog` (D1 + `awaiting_payment` + có đơn) để ca "chưa kiểm xong" cũng hỏi chắc | `OrderScreen.tsx:262`, `:625` |

Test: `test-gateway-return.mjs` 56/56 (thêm ca mốc cục bộ, mốc máy chủ thắng, refresh đang chạy/lỗi); e2e thêm ca chặn API tra
đơn `internetdisconnected` khi quay về → phải ra hộp hỏi chắc, không gọi `checkout-session` (QA chạy).

Ghi chú Low mới (không chặn) **R6**: `refreshFailed` cũng bật khi khách chưa từng mở cổng mà chỉ chuyển tab rồi quay lại lúc mất
mạng → lần bấm "Thanh toán" đầu tiên cũng qua hộp hỏi chắc. Thận trọng, chấp nhận; QA không tính là lỗi.

### R2 — đóng, chạy thật xanh

`check-pwa-build.mjs` thêm `--kill-switch` và **tự nhận** bản tự huỷ (`registration.unregister()`); chỉ hợp lệ với `--mode off`;
bản gỡ khẩn bị kiểm có `skipWaiting`, xoá kho `shop-*`, **không** có trình xử lý `fetch`. Runbook dùng `--mode off --kill-switch`.

Chạy đúng runbook bước 1–2 trong worktree (staging API, không cờ PWA), sau đó `git checkout -- public/sw.js`:

```
$ cp frontend/scripts/sw-kill.js frontend/public/sw.js && node --check frontend/public/sw.js   -> CHECK_OK
$ npm run build                                                                                 -> exit 0
$ node scripts/check-pwa-build.mjs --mode off --kill-switch
check-pwa-build (--mode off --kill-switch): XANH — bản build gỡ khẩn (sw-kill) đạt hợp đồng.     (exit 0)
$ node scripts/check-no-mock.mjs
check-no-mock: XANH — không thấy seed mock nào trong bản build.                                (exit 0)
$ grep -c unregister out/sw.js   -> 1
```

Ca ngược (đều đỏ đúng): `--mode staging --kill-switch` (exit 1, "cờ --kill-switch chỉ được phép dùng cùng --mode off");
`out/sw.js` bản thường + `--mode off --kill-switch` (exit 1, thiếu `unregister`, có `fetch`); `out/sw.js` bản gỡ khẩn +
`--mode staging` (exit 1, "out/sw.js đang là bản gỡ khẩn"). `out/sw.js` bản thường + `--mode off`: XANH.

### Cổng kiểm chứng lượt soát lại

```
$ cd frontend && npx tsc --noEmit                 -> exit 0
$ node scripts/test-gateway-return.mjs            -> test-gateway-return: 56/56 đạt
$ node --check scripts/check-pwa-build.mjs        -> đạt
```

**Kết luận: APPROVED** — chuyển QA (`install_app`, `general_rules`, `full_flow`, `payment_choice`), rồi spike máy thật 02b §6.4.
