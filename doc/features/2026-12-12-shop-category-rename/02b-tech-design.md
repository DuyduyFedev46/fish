# Đổi tên và chia lại danh mục Shop (Hot deal, Tươi sống, Ngâm tương) — Thiết kế kỹ thuật

```mermaid
flowchart TD
  A["Lộc dựng cây nhóm và đặt thứ tự trong ERP"] --> B["Máy chủ chặn nhóm thứ ba, chữ cấm, số thứ tự sai"]
  A --> C["Lộc bật Hot deal cho món, có thể đặt ngày hết"]
  B --> D["Danh mục công khai: nhóm cha, nhóm con, số món, cờ Hot deal"]
  C --> D
  D --> E["Trang chủ và trang hàng: ô Hot deal đứng đầu, rồi các mục cấp 1"]
  E --> F["Bấm mục cha thấy cả món của mục con"]
  E --> G["Bấm Hot deal thấy món đang đẩy, giá không đổi"]
  F --> H{"Duy duyệt thiết kế?"}
  G --> H
  H -- "duyệt" --> I["Giao lô cho dev BE và FE"]
  H -- "sửa" --> A
```

> Tech Lead · 2026-12-12 · Trạng thái: **CHỜ DUYỆT**
> Nguồn: `01-analysis.md` (CHỜ DUYỆT) và `02-stories.md` (CHỜ DUYỆT). Thiết kế dùng đúng các giả định PO đã ghi ở mục
> "Giả định chờ Duy" (Q1 tên là dữ liệu; Q2 Hot deal là **nhãn**; Q3 không gạch giá; Q4–Q9 theo PA). Duy chọn khác ở Q2 thì
> bỏ lô 3 phần Hot deal và lô 4, migration 0012 không phát sinh (xem §8).
> Contract này **thay** `doc/features/2026-10-06-shop-giao-dien-moi/02b-tech-design.md` §3.1 cho `GET /api/shop/catalog/`
> (chỉ thêm khoá, không bỏ khoá cũ).

## 1. Kiến trúc

### 1.1 Luồng dữ liệu

```
ERP màn Nhóm hàng ──PATCH /api/catalog/item-groups/<id>/──► ItemGroupSerializer (chặn cấp 3, chữ công khai, sort_order)
ERP chi tiết món  ──PATCH /api/catalog/items/<id>/───────► ItemSerializer (item_group, is_hot_deal, hot_deal_until)
                                                             │ AuditLog update_itemgroup / update_item
Shop (trang chủ, /shop/, header) ──GET /api/shop/catalog/──► shop_api.ShopCatalogView
                                                             ├─ một truy vấn đọc toàn bộ ItemGroup → dựng cây 2 cấp trong bộ nhớ
                                                             ├─ món đang bán có giá (như cũ) → items[] kèm group.parent_slug, is_hot_deal
                                                             └─ groups[] phẳng đã sắp theo cây + hot_deal_count
FE Shop lọc tại chỗ: ?group=<slug cha> gồm món của cha và con · ?group=<slug con> chỉ con · ?deal=hot chỉ món Hot deal
```

### 1.2 Nơi đặt logic

| Logic | Đặt ở | Ghi chú |
|---|---|---|
| Chặn cây quá 2 cấp, chặn vòng, tên công khai, `sort_order` | `apps/catalog/items/serializers.py` `ItemGroupSerializer` | Đúng chỗ đang chặn vòng N13-3 và kiểm slug. Không cần service mới vì chỉ là kiểm dữ liệu một bản ghi, không đổi tồn hay tiền. |
| AuditLog sửa nhóm | `apps/catalog/items/api.py` `ItemGroupViewSet.perform_update` | Mở rộng hàm có sẵn: so `name`, `slug`, `parent`, `sort_order`. |
| Sắp danh sách nhóm ERP theo cây | `ItemGroupViewSet.queryset` (annotate + `order_by`) | Danh sách có phân trang nên phải sắp ở SQL, không sắp ở FE. |
| Kiểm nhãn Hot deal (ngày, cặp trường) | `ItemSerializer.validate` | AuditLog dùng `perform_update` có sẵn (ghi tên trường đã đổi). |
| Nhãn Hot deal còn hiệu lực | **hàm thuần mới** `is_hot_deal_active(item, *, today=None)` trong `apps/catalog/items/services.py` | Chỉ đọc `item.is_hot_deal`, `item.hot_deal_until`. Không import lô, tồn, giá (BR-DM-38). |
| Dựng cây danh mục công khai | `apps/catalog/items/shop_api.py` (hàm module `_category_tree`, `_group_summaries` viết lại) | Dict tường minh như hiện nay, không dùng serializer back-office. |
| Lọc theo cây, Hot deal trên Shop | `frontend/features/catalog/catalogView.ts` (hàm thuần) | Có test bằng `scripts/test-catalog-view.mjs`. |

Không thêm app, không thêm endpoint, không thêm quyền Tầng 2. Không đụng `content/public` (bảng việc ghi phạm vi này
nhưng thiết kế không cần; điều phối viên sửa dòng bảng việc theo §5).

### 1.3 Quy tắc cây (BR-DM-35)

- **Cấp 1** = nhóm có `parent = null`. **Cấp 2** = nhóm có cha là nhóm cấp 1.
- Ghi (POST/PATCH) bị chặn khi kết quả tạo ra cấp 3: (a) nhóm cha được chọn đã có cha; (b) nhóm đang sửa đã có con mà lại được
  gán cha. Kiểm vòng N13-3 chạy **trước** (giữ thông báo cũ có chữ "nhóm"), rồi mới kiểm hai cấp.
- Dữ liệu cũ sâu hơn 2 cấp (nếu đã có trên DB, tạo trước khi có luật) **không** làm vỡ Shop: API công khai gom mọi nhóm sâu về
  dưới **tổ tiên cấp 1** của nó (`parent_slug` = slug tổ tiên cấp 1). Đi ngược chuỗi cha có tập `seen` để dừng nếu dữ liệu cũ bị vòng
  (khi đó coi nhóm là cấp 1).
- Thứ tự: cấp 1 theo (`sort_order`, `name`, `slug`); con theo cùng khoá, đứng ngay sau cha. `sort_order` mặc định 0 nên dữ liệu
  cũ vẫn sắp theo tên như hôm nay (S1-AC12).

### 1.4 Combo (S5, Q9): **lọc theo nhóm**

- `groupHref(slug)` bỏ trường hợp riêng `combo`: mọi nhóm đi `/shop/?group=<slug>`.
- Link cũ `/shop/?type=combo` (footer, trang chủ "Xem tất cả" của khối Combo, link khách đã lưu): khi catalog đã tải, nếu
  `groups` có slug `combo` thì `router.replace` sang `?group=combo` (giữ `q`, `sort`); nếu không có nhóm `combo` thì lọc theo
  `item_type === "BUNDLE"` như hôm nay (S5-AC3). Footer và khối Combo trang chủ giữ link `?type=combo` (đường lùi an toàn).
- Với `?group=combo` chỉ lọc theo nhóm (nhóm là nguồn duy nhất, S5-AC4). `groupRepresentativeImage` bỏ nhánh "BUNDLE hoặc nhóm
  combo", dùng chung luật nhóm/cây.

### 1.5 URL Hot deal (S4)

- **`/shop/?deal=hot`** (giữ đề xuất của PO). Không dùng `?group=hot-deal` để không bao giờ trùng slug nhóm thật.
- Giá trị `deal` khác `hot` bị bỏ qua (coi như không lọc). Link FE sinh ra không bao giờ kèm cả `group` lẫn `deal`; nếu URL có cả
  hai thì áp cả hai (AND), không lỗi.
- Ô "Hot deal" chỉ hiện khi `hot_deal_count > 0`; đứng trước mọi ô cấp 1 ở trang chủ, hàng chip `/shop/`, thanh bên máy tính và
  menu header máy tính. Chữ "Hot deal" là chữ giao diện cố định (BR-DM-34, (L)), không phải tên nhóm.

### 1.6 Màn Shop (FE)

| Chỗ | Trước | Sau |
|---|---|---|
| Trang chủ, ô danh mục | Mọi nhóm trong `groups` | Ô "Hot deal" (nếu có) + chỉ nhóm **cấp 1** (`parent_slug === null`) + "Tất cả" (máy tính). `item_count` của cha đã gồm con (BE tính). |
| `/shop/` hàng chip | "Tất cả" + mọi nhóm | Hàng 1: "Tất cả" · "Hot deal" (nếu có) · nhóm cấp 1. Hàng 2 (chỉ khi mục cấp 1 đang chọn, hoặc cha của mục con đang chọn, có con hiện): các nhóm con theo thứ tự. Cả hai hàng cuộn ngang trong khung, không tạo thanh cuộn ngang trang (S2-AC12). |
| `/shop/` thanh bên máy tính (`SideFilter`) | Danh sách phẳng | "Tất cả hải sản" · "Hot deal" · cây (con thụt lề). Thêm prop `level?: 1 \| 2` cho từng dòng. |
| Lọc `?group=` | Khớp đúng slug | Khớp `item.group.slug === g` **hoặc** `item.group.parent_slug === g`. Không cần tra `groups`. |
| Breadcrumb `/shop/` | Trang chủ › Hàng đang có › Nhóm | Thêm mục cha khi đang ở mục con: … › Tươi sống › Cá. |
| Header máy tính (menu nhóm qua `ShopFrame`) | Mọi nhóm | "Hot deal" (nếu có) + nhóm cấp 1. Mục cấp 1 sáng khi nó hoặc con của nó đang chọn. |
| Biểu tượng (`groupIconOf`) | Theo tiền tố slug | Giữ luật cũ; slug lạ (`tuoi-song`, `hai-san`, `ngam-tuong`, `xyz`) rơi về `fish` (S2-AC11). Ô Hot deal dùng ảnh món Hot deal đầu tiên có ảnh, dự phòng icon `combo` (không thêm icon mới để khỏi đụng bộ icon). |
| Thẻ món (`ProductCard`) | — | Huy hiệu chữ "Hot deal" khi `is_hot_deal` (mọi nơi có thẻ). **Không** giá gạch, không "% giảm" (BR-DM-38). |
| Trang chi tiết món | Link nhóm có nhánh riêng `combo` | Dùng `groupHref(item.group.slug)`. |
| Trang trống (`?group=` rỗng/không có, `?deal=hot` rỗng) | EmptyState có gợi ý nhóm | Gợi ý chỉ nhóm cấp 1 (và Hot deal nếu có) + "Liên hệ chúng tôi" (S2-AC6, S4-AC4). |

### 1.7 Màn ERP (FE)

| Chỗ | Việc |
|---|---|
| `ItemGroupList` | Hàng đã đến từ BE theo thứ tự cây; nhóm con hiện thụt lề (ví dụ tiền tố "› " và lớp CSS thụt lề), thêm cột "Thứ tự". Bộ lọc nhóm cha và ô tìm giữ nguyên (chạy phía máy). |
| `ItemGroupModal` | Sửa được **tên, nhóm cha, thứ tự, slug** (hôm nay chỉ slug). Ô nhóm cha chỉ liệt kê nhóm cấp 1 khác chính nó; nhóm đang có con (`child_count > 0`) thì khoá ô nhóm cha kèm câu "Nhóm này đang có nhóm con nên phải là nhóm cấp 1." BE vẫn chặn. Ô "Thứ tự" số nguyên ≥ 0, mặc định 0. PATCH chỉ gửi trường đã đổi. |
| `ItemForm` (tạo món/combo) | Ô nhóm hàng hiện nhãn "Tươi sống › Cá" theo thứ tự cây; chọn nhóm có `child_count > 0` thì hiện câu nhắc S6-AC2 (tên con lấy từ danh sách nhóm), vẫn lưu được. |
| `ItemDetailScreen` + **mới** `ItemPlacementModal` | Nút "Đổi nhóm, Hot deal" (chỉ khi `changeItem`). Hộp gồm: nhóm hàng (như `ItemForm`, có câu nhắc), công tắc "Hot deal", ngày kết thúc (ô ngày, `min = todayInVietnam()`, chỉ bật khi công tắc bật). Tắt công tắc thì không gửi ngày (BE tự xoá). Đây là đường đổi nhóm cho combo (BR-DM-33) và cho Lộc làm S7 không cần file. Ô "Nhóm hàng" ở lưới thông tin hiện "Cha › Con". |
| `ItemListTab` | Huy hiệu "Hot deal" (kèm "đến dd/mm" nếu có ngày); nhãn đã quá ngày thì huy hiệu xám "Hot deal đã hết hạn". Tính "hết hạn" bằng `todayInVietnam()` so với `hot_deal_until`. |

## 2. Contract API

Định dạng lỗi trường giữ như DRF hiện nay: `400 {"<field>": ["<câu tiếng Việt>"]}`. Không thêm mã lỗi mới.

### 2.1 `GET /api/shop/catalog/` — public (`AllowAny`), chỉ GET (405 cho phương thức khác, như cũ)

```json
200
{
  "groups": [
    {"slug": "tuoi-song", "name": "Tươi sống", "parent_slug": null, "sort_order": 2, "item_count": 7},
    {"slug": "ca", "name": "Cá", "parent_slug": "tuoi-song", "sort_order": 2, "item_count": 2},
    {"slug": "hai-san", "name": "Hải sản", "parent_slug": "tuoi-song", "sort_order": 3, "item_count": 4}
  ],
  "hot_deal_count": 2,
  "items": [
    {"item_code": "CA-THU", "name": "Cá thu", "item_type": "SIMPLE", "unit": "kg", "price": "150000",
     "stock_level": "in", "min_qty": "0.5", "qty_step": "0.5",
     "group": {"slug": "ca", "name": "Cá", "parent_slug": "tuoi-song"},
     "is_hot_deal": true, "short_note": "", "image": null}
  ]
}
```

| Khoá | Luật |
|---|---|
| `groups[]` | Đúng 5 khoá `slug`, `name`, `parent_slug`, `sort_order`, `item_count`. Phẳng, đã sắp theo §1.3 (cha rồi các con của nó). |
| `groups[].item_count` | Con: số món của chính nó trong `items`. Cha: món của chính nó + mọi con (+ nhóm sâu cũ gom về). |
| Có mặt trong `groups` | Con: khi `item_count > 0`. Cha: khi tổng > 0 (cha không có món riêng nhưng con có món vẫn hiện). Nhóm rỗng không hiện (S2-AC5). |
| `hot_deal_count` | Số phần tử `items` có `is_hot_deal = true`. Lô 2 trả `0`, lô 4 điền thật. |
| `items[]` | 12 khoá: 11 khoá cũ + `is_hot_deal`; `group` có thêm `parent_slug` (null khi nhóm của món là cấp 1). Thứ tự: theo vị trí nhóm trong `groups` rồi `item_code` (dữ liệu phẳng cũ cho kết quả y như hôm nay). |
| `items[].is_hot_deal` | `is_hot_deal_active(item)` = `item.is_hot_deal and (item.hot_deal_until is None or item.hot_deal_until >= timezone.localdate())`. Lô 2 trả `false`. |
| Không bao giờ có | giá vốn, mã lô, ngày nhập, hạn dùng, số kg tồn, nhà cung cấp, dữ liệu khách (bộ `FORBIDDEN_KEYS` có sẵn). |

`GET /api/shop/catalog/<item_code>/` dùng chung `_item_public` nên cũng có `is_hot_deal` và `group.parent_slug`. Không đổi gì khác.

Ngày: backend dùng `timezone.localdate()` (`TIME_ZONE = "Asia/Ho_Chi_Minh"`), đúng nghĩa `today_in_vietnam()` mà story ghi; repo
backend chưa có hàm tên đó và giá bán (`effective_price`) cũng dùng `localdate()`, nên **không** thêm hàm mới.

### 2.2 `GET/POST/PATCH /api/catalog/item-groups/` — authenticated, `BusinessModelPermissions`

- Đọc: `catalog.view_itemgroup` (Chủ, Quản lý, NV kho như hiện nay). Tạo: `add_itemgroup`. Sửa: `change_itemgroup`. Hiện chỉ
  `owner` có add/change (accounts `0002`); **không** mở thêm. Chưa đăng nhập: 401.

```http
PATCH /api/catalog/item-groups/12/
{"name": "Cá", "parent": 30, "sort_order": 2}
```
```json
200
{"id": 12, "name": "Cá", "slug": "ca", "parent": 30, "parent_name": "Tươi sống",
 "sort_order": 2, "child_count": 0, "item_count": 2}
```

| Khoá | Luật |
|---|---|
| Khoá trả về | Đúng 8 khoá: `id`, `name`, `slug`, `parent`, `parent_name`, `sort_order`, `child_count`, `item_count`. `fields` liệt kê tường minh. |
| `child_count` | Số nhóm con trực tiếp (kể cả con rỗng). Dùng cho ERP khoá ô cha và câu nhắc S6. |
| Thứ tự `GET` list | Theo cây: annotate `root_sort = Coalesce("parent__sort_order", "sort_order")`, `root_name = Coalesce("parent__name", "name")`, `root_id = Coalesce("parent_id", "id")`, `is_child = parent_id IS NOT NULL`; `order_by(root_sort, root_name, root_id, is_child, "sort_order", "name")`. Không có tham số lọc mới (lọc nhóm cha vẫn chạy phía máy ở ERP như hôm nay). |
| Đếm | `Count("items", distinct=True)` và `Count("children", distinct=True)`: hai `Count` cùng câu phải có `distinct=True`, không thì nhân đôi số. Test số truy vấn có sẵn (`test_r14_query_count_does_not_grow`) phải vẫn xanh. |
| `sort_order` | Ghi được. Số nguyên 0…9999. Sai (âm, số lẻ, chữ, bool) → `400 {"sort_order": ["Thứ tự phải là số nguyên từ 0 trở lên."]}`; lớn hơn 9999 → `["Thứ tự tối đa là 9999."]`. Không gửi khi tạo → 0. |
| `name` | Trùng → `400 {"name": ["Tên nhóm đã có."]}` (đặt `UniqueValidator(message=...)` thay câu mặc định). Khi tạo hoặc đổi tên: `public_text_error(name)` khác None → `400 {"name": ["<câu BR-DM-25>"]}` (cùng hàm với ô chữ món, câu lỗi có chữ "thông tin món" giữ nguyên, không viết hàm thứ hai). |
| `parent` | Vòng → câu N13-3 cũ. Cha đã có cha, hoặc nhóm đang có con mà được gán cha → `400 {"parent": ["Danh mục Shop chỉ có hai cấp."]}`. |
| AuditLog | `update_itemgroup`, `changes = {"<field>": {"from": cũ, "to": mới}}` cho từng trường **đã đổi** trong `name`, `slug`, `parent` (id), `sort_order`. Không đổi gì → không ghi. Giữ đúng định dạng `slug` mà test SHOP-2b-02 đang kiểm. |

### 2.3 `GET/POST/PATCH /api/catalog/items/` — authenticated (thêm 2 khoá)

```http
PATCH /api/catalog/items/7/
{"is_hot_deal": true, "hot_deal_until": "2026-12-31"}
```
```json
200
{"id": 7, "code": "CA-THU", "...": "các khoá hiện có giữ nguyên",
 "is_hot_deal": true, "hot_deal_until": "2026-12-31"}
```

| Khoá | Luật |
|---|---|
| `is_hot_deal` | bool, mặc định false. Ghi bằng `change_item` (Chủ). Mọi vai đọc được món đều thấy (không nhạy cảm). |
| `hot_deal_until` | ngày thuần `YYYY-MM-DD` hoặc null; nghĩa "hết ngày đó theo giờ Việt Nam". |
| `ItemSerializer.validate` | Gọi `final_flag = attrs.get("is_hot_deal", instance.is_hot_deal if instance else False)`. (1) `final_flag` false và `hot_deal_until` có trong `attrs` khác null → `400 {"hot_deal_until": ["Chỉ đặt ngày kết thúc khi bật Hot deal."]}`. (2) `final_flag` false và bản ghi đang có ngày → đặt `attrs["hot_deal_until"] = None` (để AuditLog ghi cả hai trường, S3-AC3). (3) `hot_deal_until` có trong `attrs` khác null và `< timezone.localdate()` → `400 {"hot_deal_until": ["Ngày kết thúc phải từ hôm nay trở đi."]}`. Chỉ kiểm (3) khi ngày được gửi lên, để món có nhãn đã quá hạn vẫn sửa được trường khác. |
| `item_group` | Đã ghi được từ trước; không thêm luật (Q6: cho gắn vào nhóm cha). |
| AuditLog | `update_item` có sẵn, `changes = {"fields": [tên trường đã đổi]}`. Không chép giá trị. |

## 3. Model và migration

Số migration app `catalog` hiện tại kết thúc ở `0010_grant_manage_voucher`. Chỉ thêm field, có mặc định, không đổi nghĩa field cũ,
không data migration nào chứa tên nhóm hay mã món (S7-AC5, bất biến 8).

| Số | File | Lô / story | Nội dung |
|---|---|---|---|
| **0011** | `0011_itemgroup_sort_order.py` | Lô 1 / S1 | `AddField ItemGroup.sort_order = PositiveIntegerField("Thứ tự hiển thị", default=0)`. Phụ thuộc `0010`. |
| **0012** | `0012_item_hot_deal.py` | Lô 3 / S3 | `AddField Item.is_hot_deal = BooleanField("Hot deal", default=False)`; `AddField Item.hot_deal_until = DateField("Hot deal đến hết ngày", null=True, blank=True)`. Phụ thuộc `0011`. |
| — | — | S2, S4, S5, S6 | Không có migration. |

- **Không** đổi `ItemGroup.Meta.ordering` (giữ `["name"]`) để không sinh `AlterModelOptions` và không đổi thứ tự ở chỗ khác (file
  Excel, ô chọn cũ). Thứ tự cây đặt ở queryset của ERP và trong `shop_api`.
- Không index mới: bảng nhóm và món nhỏ (vài chục dòng); Shop đọc toàn bộ nhóm một lần.
- Hai migration nối tiếp nhau nên lô 3 BE **chỉ bắt đầu sau khi lô 1 đã gộp `main`**. Trước khi `makemigrations`, be-dev xem
  `backend/apps/catalog/migrations/` trên `origin/main` mới nhất; nếu đã có việc khác chiếm số 0011/0012 thì lấy số kế tiếp, sửa
  bảng này và báo điều phối viên (không sửa migration của người khác).
- Đường lùi: cả hai migration là `AddField` thuần, chạy ngược được (Django bỏ cột).

## 4. Điểm rủi ro bắt buộc

| # | Rủi ro | Cơ chế chặn | Test bắt lỗi |
|---|---|---|---|
| R1 | **Rò giá vốn hoặc thông tin lô ra Shop** qua cây nhóm hay Hot deal (bất biến 1, BR-BH-01, BR-DM-38) | `shop_api` dựng dict tường minh; `is_hot_deal_active` chỉ đọc 2 trường `Item`, không import `inventory`. Nhóm đọc bằng `.values("id","slug","name","parent_id","sort_order")`. | Lô 2: `set(body) == {"groups","hot_deal_count","items"}`, `set(groups[i])` đúng 5 khoá, `set(items[i])` đúng 12 khoá, `set(group)` đúng 3 khoá; `FORBIDDEN_KEYS` quét mọi độ sâu (test có sẵn vẫn chạy). Lô 4: món có lô cận hạn, tồn nhiều, không bật nhãn → `is_hot_deal` false; đổi `expiry_date`/`qty_available` của lô không đổi cờ; quét chuỗi JSON không có `80000` (giá nhập mốc). |
| R2 | **Rò giá vốn trong ERP** khi thêm khoá | `ItemGroupSerializer.Meta.fields` và `ItemSerializer.Meta.fields` liệt kê tường minh; cấm `__all__`. | Lô 1: đúng 8 khoá nhóm với Chủ, Quản lý, NV kho. Lô 3: Chủ, Quản lý, NV kho đọc món: tập khoá cũ + đúng `is_hot_deal`, `hot_deal_until`; `find_cost_keys` rỗng (helper có sẵn ở `api_base.py`). |
| R3 | **Vượt phân quyền**: Quản lý hoặc vai khác đổi nhóm, thứ tự, nhóm của món, nhãn Hot deal | Không thêm quyền; `BusinessModelPermissions` đòi `change_itemgroup` / `change_item` (chỉ `owner`). FE chỉ ẩn nút. | Lô 1: POST/PATCH nhóm bằng `manager`, `warehouse_staff`, `delivery_staff`, `customer_service`, user không Group → 403; khách → 401; DB và AuditLog không đổi. Lô 3: PATCH `is_hot_deal`, `item_group` bằng 4 vai → 403; khách → 401; nhãn, nhóm, AuditLog không đổi (S3-AC8, S4-AC10, S6-AC7). |
| R4 | **Dữ liệu cá nhân của khách** (bất biến 9) | Không đụng model khách, đơn, phiếu giao. Tên nhóm là chữ công khai: `public_text_error` chặn chuỗi số dài giống SĐT. AuditLog món chỉ ghi tên trường. Test, mock, e2e chỉ dùng dữ liệu giả (`0900000000`). | Lô 1: tên nhóm `"Cá gọi 0900000000"` → 400, không lưu. Lô 2: không có khoá `phone`, `customer`, `delivery_address` ở mọi độ sâu (S2-AC13). |
| R5 | **Chữ sai sự thật về hàng hoá** ("Tươi sống" cho hàng cấp đông, Q1) | Code **không** viết cứng "Tươi sống", "Hải sản", "Ngâm tương" ở đâu (trừ test và seed e2e, là dữ liệu giả). Chỉ "Hot deal" là chữ giao diện cố định. Production chặn ở S7 cho tới khi Lộc chốt. | Soát diff (review): grep chuỗi "Tươi sống" trong `frontend/features`, `frontend/components`, `backend/apps` (trừ `tests/`, `e2e/`) phải rỗng. |
| R6 | **Hot deal đổi giá ngoài ý muốn** (BR-DM-37) | Không đụng `ItemPrice`, `PricingRule`, `effective_price`. | Lô 3: bật rồi tắt nhãn → số dòng `ItemPrice`, `PricingRule` và `effective_price(item)` trước sau bằng nhau (S3-AC6). Lô 4: giá món trong mục Hot deal và nhóm Cá là cùng một `price` (cùng một dòng `items`). |
| R7 | **Cây quá 2 cấp hoặc vòng làm Shop treo / 500** | Serializer chặn khi ghi; `shop_api` đi chuỗi cha có `seen`. | Lô 1: S1-AC4, AC5, AC6. Lô 2: dữ liệu cũ 3 cấp và dữ liệu vòng tạo bằng ORM → API 200, nhóm sâu nằm dưới tổ tiên cấp 1, số đếm đúng. |
| R8 | **Xoá chứng từ / dữ liệu** | Không thêm thao tác xoá; nhóm cũ để rỗng, không xoá (Q5). `PROTECT` giữ nguyên. Migration chỉ `AddField`. | `makemigrations --check` sạch; review đọc 2 file migration. |
| R9 | **Hết hạn Hot deal sai múi giờ** | Dùng `timezone.localdate()` (giờ VN); không job nền, không sửa DB khi hết hạn. | Lô 4: `mock.patch("django.utils.timezone.now")` ở 16:59 UTC ngày 12/12 (23:59 VN) → true; 17:00 UTC (00:00 VN 13/12) → false; DB không đổi (S4-AC5). Lô 3: ngày hôm qua theo giờ VN → 400, hôm nay → 200. |
| R10 | **Lệch FE khi BE trả dữ liệu phẳng cũ** (staging trước khi Lộc dựng cây) | `parent_slug = null` cho mọi nhóm thì FE hiển thị y như hôm nay. | Lô 2 FE: test `test-catalog-view.mjs` có ca dữ liệu phẳng; e2e GUI-07 dùng catalog giả phẳng vẫn đạt. |

## 5. Thứ tự thực hiện và lô giao việc

Chi tiết từng lô (file được sửa, không được đụng, test bắt buộc, lệnh kiểm chứng) ở `02c-giao-viec.md`. Tóm tắt:

```
Lô 1  S1        BE ∥ FE(ERP)    migration 0011
   ├─► Lô 2  S2 + S5   BE ∥ FE(Shop)   không migration          ┐  lô 2 và lô 3 được chạy song song
   └─► Lô 3  S3 + S6   BE ∥ FE(ERP)    migration 0012           ┘  (phạm vi file tách rời)
            └─► Lô 4  S4   BE ∥ FE(Shop)   cần lô 2 và lô 3 đã gộp
S7  vận hành (điều phối viên + Lộc): staging sau lô 4 → Ready UAT → Lộc chốt Q1 + Duy duyệt → production
```

- **FE mock theo contract**: lô 1 FE mock `child_count`, `sort_order` và lỗi 2 cấp trong `erp-console/features/catalog/mock.ts`;
  lô 2 FE mock `groups` có `parent_slug`, `hot_deal_count`, `is_hot_deal` trong `frontend/lib/mock.ts` (cây mẫu: Tươi sống › Combo,
  Cá, Hải sản; một nhóm rỗng không xuất hiện); lô 3 FE mock 2 khoá Hot deal và lỗi ngày; lô 4 FE mock 2 món có nhãn.
- Mỗi lô FE không chờ BE: dựng trên mock, rồi chạy lại với `NEXT_PUBLIC_USE_MOCK=0` khi BE của lô đã có ở worktree điều phối.
- e2e chỉ lô 2 và lô 4 cần chạy (`frontend/e2e`); một lúc một worker (cổng cố định).

## 6. Test bắt buộc theo AC (cho be-dev, fe-dev, QA)

| Story | BE (Django `TestCase`) | FE |
|---|---|---|
| S1 | AC1–AC13 trong file mới `apps/catalog/items/tests/test_item_group_tree.py`; migration 0011 (TransactionTestCase theo mẫu `test_itemgroup_slug_migration.py`: dữ liệu trước có `sort_order = 0`, chạy ngược được). Sửa test cũ: `test_r14_parent_name_and_item_count` (tập khoá 8), `test_n13_3_valid_moves_still_work` (POST nhóm với cha là nhóm cấp 2 nay phải 400; đổi sang cha cấp 1). | `catalog.test.ts`: hàm thuần nhãn "Cha › Con", lọc ô nhóm cha (chỉ cấp 1, trừ chính nó), khoá khi có con, kiểm `sort_order` phía FE. |
| S2 | File mới `test_shop_category_tree.py`: AC1, AC2 (bộ món dưới cha qua `parent_slug`), AC4 (7 = 2 + 4 + 1), AC5, AC8, AC9 (tập khoá chính xác), AC10 (405), AC13, R7 (3 cấp cũ, vòng cũ). Sửa `test_contract_shape_groups_and_items`, `test_inactive_and_unpriced_items_hidden_and_not_counted`, `test_empty_catalog` cho khoá mới. `test_items_sorted_by_group_name_then_code` phải xanh **không sửa**. | `test-catalog-view.mjs`: lọc cha gồm con, lọc con chỉ con, dữ liệu phẳng như cũ, nhóm cấp 1 và con theo thứ tự, ảnh đại diện cho cha. e2e: S2-AC1, AC2, AC3, AC6, AC7, AC11, AC12 (ảnh 360 và 1280). |
| S3 | File mới `test_item_hot_deal.py`: AC1–AC9 (AC6 so giá trước sau; AC9 tập khoá theo vai). | `catalog.test.ts`: dựng PATCH (tắt thì không gửi ngày), nhãn huy hiệu hết hạn theo `todayInVietnam`. |
| S4 | File mới `test_shop_hot_deal.py`: AC1, AC3 (một món, cả hai chỗ), AC5 (biên giờ VN), AC6, AC7, AC9, AC10. | `test-catalog-view.mjs`: lọc `deal=hot`, bỏ qua `deal` lạ. e2e: AC1, AC2, AC4, AC6, AC8. |
| S5 | (không có BE) | `test-catalog-view.mjs` + e2e: AC1, AC2 (chuyển `?type=combo` → `?group=combo`), AC3 (không có nhóm combo), AC4. |
| S6 | File mới `apps/catalog/item_files/tests/test_group_tree_import.py`: AC4, AC5, AC6 (file Excel với nhóm cấp 2), AC7 (403). | `catalog.test.ts`: câu nhắc khi nhóm có con, không nhắc khi không có con (AC2, AC3). Playwright hoặc ảnh cho AC1, AC2. |

## 7. Câu hỏi kỹ thuật

Không có câu 🔴 chặn thiết kế. Các điểm đã tự chốt (Duy muốn khác thì nói, đổi trước khi giao lô):

| # | Mức | Điểm | Chốt |
|---|---|---|---|
| TL-1 | 🟡 | Câu lỗi chữ công khai cho tên nhóm dùng lại câu của món ("Không ghi số điện thoại trong thông tin món.") | Dùng lại nguyên hàm (story S1-AC8 ghi "cùng hàm kiểm"). Muốn câu riêng "…trong tên nhóm" thì thêm tham số, làm sau. |
| TL-2 | 🟡 | ERP cần chỗ đổi nhóm cho món đã có (hôm nay chỉ đổi được bằng file Excel, combo thì không đổi được) | Thêm hộp "Đổi nhóm, Hot deal" ở chi tiết món (lô 3). Không có thì S7 phải làm bằng file và combo không chuyển được. |
| TL-3 | 🟢 | Ô Hot deal không có icon riêng | Dùng ảnh món Hot deal đầu tiên, dự phòng icon `combo`. Muốn icon riêng thì `ux-designer` vẽ, thêm vào `Icon.tsx` sau. |
| TL-4 | 🟢 | `sort_order` trần 9999 | Chặn tràn cột và số vô lý; story không nêu trần. |

## 8. Nếu Duy chọn khác giả định

- **Q2 = Hot deal là nhóm**: bỏ migration 0012, bỏ S3, S4 (lô 3 chỉ còn S6, lô 4 bỏ); bỏ `is_hot_deal`, `hot_deal_count` khỏi
  contract §2.1 (lô 2 không thêm hai khoá đó). Hot deal thành một nhóm cấp 1 thường, URL `/shop/?group=<slug Lộc đặt>`.
- **Q9 = Combo lọc theo loại**: giữ `groupHref` có nhánh `combo` như hôm nay, bỏ chuyển hướng ở §1.4; PO sửa S5-AC1, AC4.
- **Q1**: không đổi thiết kế (tên là dữ liệu).

## 9. Review code

_(Tech Lead ghi REVIEW PASS / REVIEW FAIL theo từng lô sau khi QA APPROVED.)_
