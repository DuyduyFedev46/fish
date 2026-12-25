# Bảng việc chung Claude và Gemini

```mermaid
flowchart TD
  D["Duy giao việc cho Claude hoặc Gemini"] --> N["AI ghi việc vào bảng: ai làm, nhánh, file"]
  N --> P["Commit bảng lên main trước khi code"]
  P --> K{"Trùng file với việc người khác đang giữ?"}
  K -- "trùng" --> H["Dừng, hỏi Duy chia lại"]
  K -- "không" --> W["Làm trong worktree riêng"]
  W --> Q{"QA đạt?"}
  Q -- "chưa" --> W
  Q -- "đạt" --> M["Gộp main, đổi dòng thành Xong"]
```

Luật (chi tiết ở `AGENTS.md` mục "Làm chung Claude và Gemini"):
- Mỗi việc một dòng. **Nhận việc trước khi code**: ghi cột Ai, Nhánh, Phạm vi file, đổi Trạng thái thành "Đang làm",
  commit riêng file này lên `main` và push.
- Hai việc "Đang làm" **không được trùng phạm vi file**. Cần đụng file của việc người khác thì dừng và hỏi Duy.
- Ai: `claude` hoặc `gemini`. Nhánh: `<ai>/<slug>`. Worktree đặt ngoài checkout chính.
- Trạng thái: Chờ làm → Đang làm → Chờ QA → Xong (kèm hash commit gộp main) · Tạm dừng (ghi lý do).
- Xong thì giữ dòng thêm một tuần rồi chuyển xuống mục "Đã xong".

## Đang làm và chờ làm

| Việc | Hồ sơ | Ai | Nhánh | Phạm vi file | Trạng thái | Ghi chú |
|---|---|---|---|---|---|---|
| Rà soát bảo mật toàn diện, chống tấn công | `doc/features/2026-11-15-ra-soat-bao-mat/` | claude | `sec/tong` | backend, adapter, firebase*.json, e2e | Xong `93b24ad` (staging api:v30) | Production chờ Duy duyệt; checklist ở nhật ký `moi-truong.md` 15/11 |
| An toàn khi AI làm nhầm (sao lưu DB, chặn lệnh nguy hiểm, bảo vệ nhánh) | — | claude | `sec/ai-guard` | hạ tầng GCP, `.claude/settings.json`, `.agents/hooks.json` | Xong `93b24ad` | Sao lưu đêm 02:00 (giữ 30 ngày, đã khoá), `main` cấm force-push, hook `scripts/ai_guard.py` cho Claude + Antigravity |
| Ô địa chỉ giao chọn theo danh mục (kiểu mới/cũ, cả nước) — lát 1 STA-01, STA-02 | `doc/features/2026-11-16-structured-address/` | claude-cloud | `claude/sheet-structured-address` | `frontend/` trang đặt hàng, `backend/apps/sales/`, `backend/apps/common/administrative_units/` | Ready UAT `8aff58f` (chờ Duy test rồi cho lên thật) | sheet FIX WEB dòng 9; còn lại STA-03 vùng giao, STA-04 ERP sửa theo danh mục, STA-06 (chờ Duy chốt vùng giao) |
| Liên kết hãng giao Ahamove / Giao Hàng Tiết Kiệm (in tem → giao xong) | `doc/features/2026-11-16-shipping-partner/` | claude-cloud | `claude/sheet-shipping-partner` | `backend/apps/delivery/`, `adapter/` (webhook hãng giao), `erp-console/` màn phiếu giao | Tạm dừng | Duy 16/11: chưa có đối tác giao hàng, làm sau. Hồ sơ BA + story nháp đã có. sheet FIX WEB dòng 10; phụ thuộc dòng 9 (địa chỉ có cấu trúc) |
| Điều phối Opus 5.5 trong Orca, worker Gemini 4 Carbon (`agy`) | — | claude | `claude/orca-gemini-worker` | `CLAUDE.md`, `AGENTS.md`, `.claude/skills/feature/`, `doc/ops/orca-worker.md`, bản sinh `.agents/` | Xong (gộp main) | Duy 24/11: làm giống LiveTranscribe; Gemini chỉ làm worker; đã chạy thử worker thật đạt |
| Thay logo thật Cá Về (Lộc gửi 12/12) trên Shop + ERP | `doc/features/2026-12-12-logo-that/` | claude (Orca: worker Gemini) | `claude/logo-that` | `frontend/components/LogoSlot*`, `ShopHeader`, `ShopFooter`, `frontend/app/layout.tsx`, `app/page.tsx`, `app/about/page.tsx`, `frontend/public/brand/`; `erp-console/shared/ui/shell/Sidebar*`, `LoginScreen`, `erp-console/app/layout.tsx`, `erp-console/public/brand/`; `.gitignore` | ☑ Xong 13/12: main `8edc771` lên staging (kèm màu web xanh logo); production chỉ logo (`claude/logo-prod`) |  Duy: lên staging và production. Production chỉ ghép commit logo lên `bbb26f0` (bản đang chạy), không kéo main |
| Shop cài được từ link (app trên màn hình chính, PWA) — S1–S8 | `doc/features/2026-12-12-shop-install-app/` | claude (Orca: worker Gemini + Opus) | `claude/gallant-ptolemy-rm8p7i` | `frontend/` (tệp mô tả app, biểu tượng, lớp chạy nền, gợi ý cài, trang đơn sau thanh toán), `frontend/firebase*.json` (header cache tệp app) | ☑ Production 13/12 (main `dcad767`, Duy duyệt; bật trên cangca-loc.web.app); còn Duy thử máy thật | sheet FIX WEB dòng 12; Duy 12/12 duyệt 01 + 02; chỉ Shop, production chỉ bật khi có tên miền thật + logo Lộc. Trùng `frontend/firebase*.json` với lô 2 `toi-uu-chi-phi` (chưa bắt đầu): lô 2 làm sau, gộp lên bản này |
| Tối ưu chi phí hạ tầng ≤ 300k/tháng (giữ API ấm, chống pause DB, dọn GCP, cache CDN) | `doc/features/2026-12-12-toi-uu-chi-phi/` | claude | `claude/toi-uu-chi-phi` | `backend/apps/sales/orders/`, `backend/config/api_urls.py`, `doc/ops/moi-truong.md`, hạ tầng GCP (Scheduler, Secret Manager, Artifact Registry); lô 2: `frontend/firebase*.json` | Lô 1 ☑ production 13/12 (`api:v33`, periodic-tick 10 phút giữ ấm, khoá `/admin/`) | Duy 12/12 duyệt F1; lô 2 (cache CDN) cần techlead; KHÔNG xoá secret/image (của app Keolai) |
| Bản đồ VietMap ở trang đặt hàng (thay Google Maps) | `doc/features/2026-10-06-shop-giao-dien-moi/` (SHOP-3-04) | claude | `claude/shop-vietmap` | `frontend/features/checkout/` (bản đồ, form địa chỉ), `frontend/firebase*.json`, `frontend/e2e/`, `backend/apps/content/management/shop_content/pages.json`, 02b §1.9, 02-stories SHOP-3-04, 05-phap-ly, `doc/decisions.md` | Ready UAT `4222c5b` (staging api:v31; chờ key VietMap + gate Q-VM-1) | Duy 24/11 chọn VietMap, giao tự làm tới sáng; key chờ Duy đăng ký. Nhánh cũ `claude/shop-maps` (Google) bỏ |
| Đổi tên và chia lại danh mục Shop (Hot deal, Tươi sống, ngâm tương) | `doc/features/2026-12-12-shop-category-rename/` | claude (Orca: BA + legal-vn Opus) | `claude/gallant-ptolemy-rm8p7i` (đã gộp), tiếp ở worktree worker | `backend/apps/catalog/`, `erp-console/features/catalog/`, `frontend/features/`, `frontend/components/`, `frontend/lib/`, `frontend/scripts/`, `frontend/e2e/` (không đụng `frontend/app/`) | Đang làm (Lộc trả lời Q1–Q6 ngày 20/12; BA cập nhật phân tích, legal-vn soát giảm giá + ngâm tương) | sheet FIX WEB dòng 11 |
| Thanh cài app trên cùng + màn hướng dẫn `/install-app/` (IT-1, IT-2) | `doc/features/2026-12-20-shop-install-topbar/` | claude (Orca: worker Gemini) | `claude/shop-install-topbar` | `frontend/features/install-prompt/`, `frontend/components/ShopFrame*`, `frontend/app/install-app/`, `frontend/scripts/test-install-prompt.mjs`, `frontend/e2e/shop_install_app*.py` | ☑ Production 20/12 (Shop build từ `ccaa424`, `PWA_MODE=production`, QA tổng APPROVED) | Duy 20/12 chọn phương án trong chat. Nợ Low: L1 thanh hiện sau JS đẩy đầu trang 53px, L3 nút quay lại ở `/install-app/` về `/` |
| Nhớ người nhận trên máy khách, lần sau điền sẵn (RC-1) | `doc/features/2026-12-20-checkout-remember-customer/` | claude (Orca: worker Gemini + legal-vn) | `claude/checkout-remember-customer` | `frontend/features/checkout/` (form đặt hàng, tệp nhớ người nhận mới), `frontend/scripts/test-saved-recipients.mjs`, e2e checkout mới | ☑ Production 20/12 (Shop từ `b71f0da`; AC11 Duy duyệt, trang Quyền riêng tư bản mới trên staging + production) | Duy 20/12. QA vòng 1 REJECTED (B1), vòng 2 APPROVED. Nợ Low: điền sẵn A rồi gõ SĐT lạ vẫn giữ tên/địa chỉ A |
| Trả nợ Low đợt 20/12 (LD-1…LD-5) | `doc/features/2026-12-20-low-debt-cleanup/` | claude (Orca: 3 worker Gemini) | `DuyduyFedev46/claude-ld-*` | `frontend/features/install-prompt/`, `frontend/app/layout.tsx`, `frontend/components/ShopHeader.tsx`, `frontend/components/ShopFrame.tsx`, `frontend/features/checkout/`, `frontend/components/ui/Checkbox*`, `erp-console/shared/ui/shell/Shell.tsx`, `erp-console/features/auth/components/AccountScreen.tsx` | ☑ Production 20/12 (main `11dda40`) | Duy 20/12 "nợ gì làm hết". QA lô vòng 1 REJECTED (bấm X cuộn trang), vòng 2 APPROVED; QA tổng Opus APPROVED 12/12. Còn ghi nhận: `/shop/` trắng tới khi JS chạy (có từ trước) |
| Video hướng dẫn sử dụng Shop + ERP (V0–V4) | `doc/features/2026-12-20-user-guide-videos/` | claude (Orca: worker Gemini) | `DuyduyFedev46/claude-video-*` | `scripts/guide_video/**` (mới), `doc/features/2026-12-20-user-guide-videos/**` | V0–V3 xong (gộp main); V4 chuyển sang việc HDSD 24/12 | Duy 20/12 tối "làm hàng loạt, sáng coi" |
| Tài liệu hướng dẫn sử dụng đầy đủ có ảnh từng bước và rule (HD-1) | `doc/features/2026-12-24-hdsd-full/` | claude (Orca: worker Gemini, QA Sonnet) | `DuyduyFedev46/claude-hdsd-*` | `scripts/guide_doc/**` (mới), `scripts/guide_video/sessions/**` (thêm kịch bản mới, sửa nhẹ kịch bản cũ), `scripts/guide_video/recorder.py`, `scripts/guide_video/README.md`, `doc/features/2026-12-24-hdsd-full/**` | ☑ Xong 25/12 (main `c207a75`, QA lần 2 APPROVED) | Đầu ra `~/Documents/CaVe-HDSD/` (không commit). Nợ: bảng Giá khuyến mãi ERP tràn ngang ở 1440 px (`PromotionSection.tsx`, xem 03-dev-notes); 3 ghi nhận Low ở 04-qa-report |
| Mục menu "Hướng dẫn sử dụng" trong ERP mở `/guide/` (HD-2) | `doc/features/2026-12-25-erp-guide-menu/` | claude (Orca: worker Gemini, QA Sonnet) | `DuyduyFedev46/claude-guide-menu-*` | `erp-console/shared/ui/shell/Sidebar.tsx`, `erp-console/shared/ui/shell/AvatarMenu.tsx`, `erp-console/shared/ui/shell/*.test.ts`, `erp-console/shared/lib/nav.ts` (chỉ thêm hằng số), `erp-console/shared/ui/globals.css` (chỉ khối chân menu), `scripts/guide_doc/publish_guide.py` (mới), `doc/features/2026-12-25-erp-guide-menu/**` | ☑ Xong 25/12 (main, QA APPROVED 88/88); staging chờ deploy, production chờ Duy | Duy 25/12 "làm 1 menu HDSD ngay trong erp" |
| Cài trang quản lý (ERP) thành app (EI-1) | `doc/features/2026-12-24-erp-install-app/` | claude (Orca: techlead Opus, worker Gemini) | `DuyduyFedev46/claude-erp-install-*` | `erp-console/public/**` (manifest, sw, icon, offline), `erp-console/features/install-prompt/**` (mới), `erp-console/app/layout.tsx`, `erp-console/app/install-app/**` (mới), `erp-console/firebase*.json` (CSP), script kiểm build PWA ERP | Đang làm | Duy 24/12: mục tiêu chỉ còn danh mục đồng nhất + app ERP |
| Menu ERP gọn, chỉ để mục bán hàng (EM-1) | `doc/features/2026-12-20-erp-simple-menu/` | claude (Orca: worker Gemini) | `claude/erp-simple-menu` | `erp-console/shared/lib/nav.ts`, `nav.test.ts`, test dùng `visibleNav`, `erp-console/shared/ui/shell/CommandSearch.tsx` | ☑ Production 20/12 (ERP build từ main `8da9edb`, QA tổng APPROVED) | Duy 20/12; staging nhóm hàng đã đồng bộ theo production cùng ngày. Nợ B1 (Low): bật AI thì menu avatar và trang Tài khoản còn "AI của tôi", sửa trước khi bật AI |


## Đã xong

| Việc | Ai | Commit gộp main | Ngày |
|---|---|---|---|
| Shop UI GUI-01..15 | gemini + claude | xem `doc/features/2026-11-11-shop-ui-gemini/02c-giao-viec.md` | 11–15/11 |
| FISH-66 bán 0,5 kg, nhập/xuất Excel · FISH-67 nhãn giao · FB-01 · NX-01 Next 15 | claude | `4ec6b2f` | 15/11 |
| Trả nợ kỹ thuật TD-01..10 (staging api:v29) | claude | `e27788a` | 15/11 |
| Dùng chung workspace Claude và Gemini | claude | `a46c1b2` | 15/11 |
