# Module Danh mục Shop (`features/catalog`)

```mermaid
flowchart TD
  A["Tải danh mục công khai từ máy chủ"] --> B["Tách mục cấp 1 và mục con theo thứ tự đã đặt"]
  B --> C{"Đường dẫn có tham số combo cũ?"}
  C -- "Có mục combo" --> D["Đổi sang lọc theo mục combo"]
  C -- "Không có mục combo" --> E["Hiện trang trống kèm gợi ý mục cấp 1"]
  C -- "Lọc bình thường" --> F["Lọc món theo mục cha hoặc mục con và từ khoá"]
  D --> F
  F --> G["Xếp món hết hàng xuống cuối danh sách"]
```

Hiển thị danh mục `/shop/` (`CatalogScreen`), chi tiết món `/shop/item/?code=` (`ItemDetailScreen`), gợi ý tìm kiếm (`useSearchSuggest`) và logic lọc cây danh mục 2 cấp:

- `catalogView.ts`: tách mục cấp 1 (`topLevelGroups`), mục con (`childGroupsOf`), lọc mục cha gồm cả mục con (`matchesGroup`, `filterAndSort`), chuẩn hoá link cũ `?type=combo` về `?group=combo` mà không lọc theo loại `BUNDLE` (CR-2, CR-4), xếp món hết cuối danh sách (`rankItems`).
- `groupIcon.ts`: suy biểu tượng dự phòng theo slug mục hàng, rơi về biểu tượng mặc định khi gặp slug lạ (CR-2-AC11).
- `cardItem.ts`, `recentSearches.ts`, `useSearchSuggest.ts`: chuyển dữ liệu sang thẻ trình bày và gợi ý tìm kiếm tại chỗ (không lưu chuỗi giống số điện thoại, bất biến 9).
