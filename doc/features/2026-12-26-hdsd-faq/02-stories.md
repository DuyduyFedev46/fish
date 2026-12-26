# Mục Câu hỏi thường gặp trong tài liệu hướng dẫn (HD-3) — luồng NHANH

```mermaid
flowchart TD
  A["Người mới gặp chuyện lạ, vd món không lên web"] --> B["Mở Hướng dẫn sử dụng trong ERP"]
  B --> C["Vào mục Câu hỏi thường gặp"]
  C --> D["Tìm đúng nhóm câu hỏi"]
  D --> E["Làm theo danh sách kiểm và cách sửa"]
```

Duy 26/12: hỏi vì sao nhóm Ngâm tương không lên web, "người chưa sử dụng lần nào làm sao để biết?", chốt "làm cái 2
thôi, làm 1 cái mục FAQ". Tài liệu gốc: HD-1 (`doc/features/2026-12-24-hdsd-full/`), đăng ở `/guide/` của ERP (HD-2).
Trạng thái: ĐÃ DUYỆT (Duy nhờ trực tiếp, luồng nhanh). Chatbot AI là việc riêng: `doc/features/2026-12-26-erp-ops-assistant/`.

## HD-3 · Câu hỏi thường gặp đầy đủ · Must · tài liệu

- **AC1** Mục 7.3 thành **"Câu hỏi thường gặp"** đầy đủ, **ít nhất 20 câu**, chia nhóm: Mặt hàng và hiện trên web · Giá,
  khuyến mãi, Hot deal, mã giảm giá · Đơn và thanh toán · Gọi xác nhận và giao hàng · Kho, lô, kiểm kê, hàng hoàn ·
  Nhân sự, đăng nhập, phân quyền · Cài app và tài liệu. Giữ 8 câu cũ (sửa câu chữ nếu cần), đánh số lại theo nhóm.
- **AC2** Câu đầu tiên: **"Vì sao món hoặc nhóm hàng không hiện trên web?"**, trả lời bằng danh sách kiểm đúng theo code
  (`backend/apps/catalog/items/shop_api.py` `ShopCatalogView`, `backend/apps/catalog/pricing/selling.py` `selling_prices`):
  món phải bật Đang kinh doanh; có giá bán đã tới ngày áp dụng **hoặc** trạng thái Sắp có; nhóm không có món nào hiện thì
  tự ẩn, nhóm cha hiện khi nhóm con có món; tồn kho không làm món biến mất (chỉ đổi mức tồn). Mỗi điều kiện kèm cách sửa
  từng bước trong ERP. Có ví dụ: món chưa bán được ngay (như Ngâm tương) thì để **Sắp có** để nhóm vẫn hiện.
- **AC3** Mỗi câu trả lời ghi nguồn: mã BR/SR trong `doc/business-process-spec.md`, quyết định, hoặc hồ sơ tính năng đã
  duyệt, hoặc file code khi là hành vi hệ thống. Không bịa quy tắc; câu nào không có nguồn thì bỏ. Chỉ dữ liệu giả.
- **AC4** Mục có neo `id="faq"` (mở thẳng `/guide/#faq`), có trong mục lục; câu AC2 có ít nhất một ảnh màn ERP (ảnh
  đang có hoặc chụp mới trên stack dữ liệu giả).
- **AC5** `python3 scripts/guide_doc/render_doc.py --ports 84` exit 0, không có chuỗi cấm; điều phối viên đăng lại
  `/guide/` (staging rồi production) bằng `scripts/guide_doc/publish_guide.py`.
