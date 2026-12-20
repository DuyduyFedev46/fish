# Soạn lại chữ công khai "cấp đông" và mục "Hot deal" trong Chính sách thanh toán

```mermaid
flowchart TD
  A["Rà toàn bộ chữ cấp đông đang hiện trên Shop"] --> B["Tách phần phải đổi và bài mẹo rã đông cần giữ"]
  B --> C["Soạn câu thay thế: hải sản tươi và cấp đông"]
  B --> D["Soạn mục Hot deal trong Chính sách thanh toán"]
  C --> E{"Lộc xác nhận từng dòng đúng sự thật?"}
  D --> E
  E -- "chưa xác nhận dòng nào" --> F["Giữ nguyên dòng đó, không tự sửa"]
  E -- "đã ghi (L) và ngày" --> G["Sửa tệp nguồn, chữ giao diện và dữ liệu giả"]
  G --> H["Sửa từng bài bằng màn Nội dung trên staging, không nạp đè"]
  H --> I{"Duy duyệt lên thật?"}
  I -- "duyệt" --> J["Sửa từng bài bằng màn Nội dung trên môi trường thật"]
```

> `mkt-brand` · 2026-12-21 · Lô **E1** (`CR-12` phần soạn) · **Trạng thái: CHỜ DUYỆT** (chờ Lộc ghi `(L)` + ngày xác nhận sự thật hàng hoá theo `CR-12-AC1`, `CR-12-AC3` trước khi chạy lô E2, E3 và lô F)
> Nguồn đối chiếu: `01-analysis.md` mục 3.3 và "Duy chốt 20/12" (N1, N2, N3), `02-stories.md` (`CR-12`, luật L1–L9), `02b-tech-design.md` (§3, §6.1, §8 R7), `02c-giao-viec.md` (lô E1, E2, E3, F), `05-phap-ly.md` (§1.5, §2, §3.4), `doc/decisions.md` (mục 2026-10-10/11, 2026-11-14, 2026-12-20), `doc/business-process-spec.md` (BR-DM-25, BR-BH-10), `doc/ops/cms-cho-mkt.md`.

Quy ước trạng thái từng dòng:
- **ĐÃ ĐỐI CHIẾU · CHỜ `(L)`**: đã khớp quyết định của Duy và memo pháp lý `05-phap-ly.md`; chờ Lộc ghi `(L) dd/mm/2026` để mở khoá sửa tệp ở lô E2/E3 và sửa màn Nội dung ở lô F (`CR-12-AC1`).
- **GIỮ NGUYÊN · CHỜ `(L)`**: bài hoặc chuyên mục hướng dẫn rã đông cho hàng cấp đông (vẫn đúng khi Shop có mục **Cấp đông**, theo chốt N2 và `CR-12-AC2` *"giữ bài mẹo rã đông"*); Lộc xác nhận giữ.
- **PHÁT HIỆN THÊM NGOÀI `02c`**: chữ công khai/test còn khẳng định "hải sản cấp đông" ở tệp chưa nằm trong cột "Được sửa" của lô E2/E3; đề xuất Lộc xác nhận cùng lượt và điều phối viên mở phạm vi tệp trước khi chạy E2/E3.
- Dòng nào Lộc **chưa** ghi `(L)` + ngày thì lô E2, E3 và lô F **giữ nguyên dòng đó**, không chặn các lô khác (`02c-giao-viec.md:201`).

---

## 1. Thông điệp và giọng văn (cập nhật theo quyết định 20/12/2026)

**Thông điệp chính:** *"Từ cảng về bếp nhà bạn"* (khẩu hiệu cố định `K1`, giữ nguyên). Cá Về mua hải sản theo từng lô tại cảng, bán **hải sản tươi và cấp đông** theo kg (từ 0,5 kg, bước 0,5 kg) và combo/hũ theo số nguyên; khách trả một lần bằng chuyển khoản quét mã QR, giao tận nhà ở Phan Thiết.

1. **Đúng sự thật từng loại hàng (`BR-DM-25`, `BR-DM-36`, `decisions.md:320-323`).** Không gọi gộp mọi mặt hàng trên web là "hải sản cấp đông" và không hướng dẫn "cất ngay vào ngăn đá" cho mọi đơn. Khi nói chung về vựa, dùng cụm **"hải sản tươi và cấp đông"**; hướng dẫn bảo quản tách rõ **hàng tươi giữ ngăn mát, hàng cấp đông giữ ngăn đá** và trỏ khách xem mục **Bảo quản** trên trang từng món.
2. **Không chạm cụm cấm của pháp lý và máy quét (`02-stories.md` L9, `02b` §8 R7, `scan.py:82-93`, `shop_content_pages.py:22`).**
   - Không dùng ở bất kỳ chỗ nào: *"rẻ nhất"*, *"giá sốc nhất thị trường"*, *"giá gốc"*, *"xả kho"*, *"cận hạn"*.
   - Trong bài/trang CMS, dùng chữ **"hải sản tươi và cấp đông"** (không gõ *"tươi sống"* hay *"cá tươi"* trong thân bài CMS để không bật cảnh báo `DEFAULT_BLOCKED_CLAIMS` ở `backend/apps/content/body/scan.py:82-93` và bộ kiểm E2E `frontend/e2e/shop_content_pages.py:22`; chữ **"Tươi sống"** chỉ là tên nhóm hàng trong danh mục dữ liệu ERP theo `05-phap-ly.md` §2).
   - Không hứa *"đánh bắt sáng nay"*, *"về cảng mỗi ngày"*, *"luôn có hàng"*, *"miễn phí giao"*, *"giao trong ngày"*, không ghi nhiệt độ cụ thể (*"0–4°C"*), tên tàu, nhà cung cấp hay ngày nhập lô.
   - Với món Ngâm tương trạng thái **"Sắp có"**: không ghi giá, không hẹn ngày mở bán cụ thể, không dùng chữ công dụng/sức khoẻ hay *"an toàn"*, *"sạch"*, *"đạt chuẩn"*, *"đã kiểm nghiệm"* khi chưa có bản tự công bố (`05-phap-ly.md` §3.4).
3. **Minh bạch giá giảm Hot deal (`05-phap-ly.md` §1.4–1.5, `BR-DM-37…41`).** Nêu rõ thời hạn áp dụng, ý nghĩa giá cũ (giá Cá Về bán ngay trước đợt giảm, hệ thống tự lấy khi đủ 7 ngày), quy tắc giữ giá cho đơn đã đặt trong thời hạn và quy tắc cộng mã giảm giá (tổng giảm tối đa 50% giá niêm yết).
4. **Giữ nguyên các quy tắc giọng văn Cá Về đang áp dụng (`decisions.md:235-247`).** Xưng *"bạn"*, câu ngắn, một ý mỗi đoạn; thanh toán ghi *"chuyển khoản ngân hàng (quét mã QR)"*; phí giao ghi *"Giá đã gồm giao hàng… trả một lần, không trả thêm khi nhận hàng"*; chữ *"hoàn tiền"* chỉ nằm trong tên trang *"Chính sách đổi trả và hoàn tiền"*.

---

## 2. Bảng Trước → Sau theo từng `file:dòng` của `CR-12`

> **Cách Lộc xác nhận (`CR-12-AC1`):** Ở cột cuối **"Xác nhận của Lộc"**, Lộc ghi `(L) 21/12/2026 — Đồng ý` (hoặc ghi câu Lộc muốn sửa lại). Dòng còn `[ ] Chờ (L)` thì dev lô E2/E3 không sửa.

### 2.1 Nội dung CMS nạp sẵn — `backend/apps/content/management/shop_content/pages.json`

| Mã | `file:dòng` | Trang · Vị trí | Trước (nguyên văn trong repo) | Sau (đề xuất) | Nguồn đối chiếu · Trạng thái | Xác nhận của Lộc |
|---|---|---|---|---|---|---|
| E1-P01 | `backend/apps/content/management/shop_content/pages.json:9` | `cach-mua-hang` · `seo_description` | `"Năm bước đặt hải sản cấp đông ở Cá Về: chọn món từ {min_qty_kg} kg, đặt hàng, chuyển khoản quét mã QR và nhận hàng tận nhà."` | `"Năm bước đặt hải sản tươi và cấp đông ở Cá Về: chọn món từ {min_qty_kg} kg, đặt hàng, chuyển khoản quét mã QR và nhận hàng tận nhà."` | Chốt N2, `decisions.md:321-323` (122 ký tự khi thay `0,5`, ≤ 160) · ĐÃ ĐỐI CHIẾU · CHỜ `(L)` | `[ ] Chờ (L) — ngày: …` |
| E1-P02 | `backend/apps/content/management/shop_content/pages.json:32` | `cach-mua-hang` · Hỏi đáp `### Cá Về bán hàng gì?` | `"Hải sản cấp đông, mua theo từng lô tại cảng. Nhận hàng xong, bạn cất ngay vào ngăn đá nếu chưa nấu."` | `"Hải sản tươi và cấp đông, mua theo từng lô tại cảng. Khi nhận hàng, hàng tươi chưa nấu ngay bạn giữ ngăn mát, hàng cấp đông giữ ngăn đá; xem mục Bảo quản trên trang từng món."` | Chốt N2, `CR-12-AC2`, `05-phap-ly.md` §2 mục 4–5, `BR-DM-25` · ĐÃ ĐỐI CHIẾU · CHỜ `(L)` | `[ ] Chờ (L) — ngày: …` |
| E1-P03 | `backend/apps/content/management/shop_content/pages.json:56` | `gioi-thieu` (`/about/`) · `excerpt` | `"Cá Về mua hải sản theo từng lô tại cảng, bán hàng cấp đông theo kg, mua từ {min_qty_kg} kg, giao tận nhà bạn ở Phan Thiết."` | `"Cá Về mua hải sản theo từng lô tại cảng, bán hải sản tươi và cấp đông theo kg từ {min_qty_kg} kg, giao tận nhà bạn ở Phan Thiết."` | Chốt N2, `decisions.md:281,321` · ĐÃ ĐỐI CHIẾU · CHỜ `(L)` | `[ ] Chờ (L) — ngày: …` |
| E1-P04 | `backend/apps/content/management/shop_content/pages.json:58` | `gioi-thieu` (`/about/`) · `seo_description` | `"Cá Về mua hải sản theo từng lô tại cảng, bán hàng cấp đông theo kg và giao tận nhà ở Phan Thiết. Xem cách chúng tôi mua, bảo quản và giao hàng."` | `"Cá Về mua hải sản theo từng lô tại cảng, bán hải sản tươi và cấp đông theo kg, giao tận nhà ở Phan Thiết. Xem cách chúng tôi mua, bảo quản và giao hàng."` | Chốt N2 (152 ký tự ≤ 160) · ĐÃ ĐỐI CHIẾU · CHỜ `(L)` | `[ ] Chờ (L) — ngày: …` |
| E1-P05 | `backend/apps/content/management/shop_content/pages.json:64` | `gioi-thieu` (`/about/`) · Đoạn mở đầu hero | `"Cá Về mua hải sản theo từng lô tại cảng, bán hàng cấp đông theo kg và giao tận nhà bạn."` | `"Cá Về mua hải sản theo từng lô tại cảng, bán hải sản tươi và cấp đông theo kg, giao tận nhà bạn."` | Chốt N2, `CR-12-AC2` · ĐÃ ĐỐI CHIẾU · CHỜ `(L)` | `[ ] Chờ (L) — ngày: …` |
| E1-P06 | `backend/apps/content/management/shop_content/pages.json:68` *(bổ sung cùng mục `gioi-thieu`)* | `gioi-thieu` (`/about/`) · Bước 02 dưới H2 `"Chúng tôi mua tại cảng, theo từng lô"` | `"2. **Giữ đông theo lô.** Lô nào hạn dùng sớm hơn thì bán trước, để không lô nào nằm kho quá lâu."` | `"2. **Giữ lạnh theo lô.** Lô nào hạn dùng sớm hơn thì bán trước, để không lô nào nằm kho quá lâu."` | `CR-12-AC2` (bỏ khẳng định mọi lô đều giữ đông), `05-phap-ly.md` §2 mục 3, FEFO `decisions.md:163` · ĐÃ ĐỐI CHIẾU · CHỜ `(L)` | `[ ] Chờ (L) — ngày: …` |
| E1-P07 | `backend/apps/content/management/shop_content/pages.json:76` | `gioi-thieu` (`/about/`) · Tiêu đề H2 mục bảo quản | `"## Cấp đông theo lô, rã đông là nấu"` | `"## Bảo quản theo từng loại hàng"` | Chốt N2, `CR-12-AC2` (giữ thẻ H3 `"### Rã đông đúng"` ở dòng 79–80 cho hàng cấp đông) · ĐÃ ĐỐI CHIẾU · CHỜ `(L)` | `[ ] Chờ (L) — ngày: …` |
| E1-P08 | `backend/apps/content/management/shop_content/pages.json:78` | `gioi-thieu` (`/about/`) · Thẻ H3 `"### Khi nhận hàng"` | `"Cất ngay vào ngăn đá nếu chưa nấu. Hạn dùng ghi theo từng lô."` | `"Hàng tươi chưa nấu ngay bạn giữ ngăn mát; hàng cấp đông cất vào ngăn đá. Cách bảo quản ghi riêng ở từng món, hạn dùng ghi theo từng lô."` | Chốt N2, `CR-12-AC2`, `05-phap-ly.md` §2 mục 4–5 (không ghi nhiệt độ chưa đo) · ĐÃ ĐỐI CHIẾU · CHỜ `(L)` | `[ ] Chờ (L) — ngày: …` |
| E1-P09 | `backend/apps/content/management/shop_content/pages.json:282` | `home-banner` (`/`) · `excerpt` (dải tin trên cùng máy tính) | `"Hải sản cấp đông theo lô · mua từ {min_qty_kg} kg · giao tận nhà"` | `"Hải sản tươi và cấp đông theo lô · mua từ {min_qty_kg} kg · giao tận nhà"` | Chốt N2, `CR-12-AC2`, khớp chữ dự phòng `homeBlocks.ts:148` · ĐÃ ĐỐI CHIẾU · CHỜ `(L)` | `[ ] Chờ (L) — ngày: …` |
| E1-P10 | `backend/apps/content/management/shop_content/pages.json:289` | `home-banner` (`/`) · Câu phụ slide 1 (dưới `"## Mua theo lô tại cảng"`) | `"Hải sản cấp đông, giá theo kg, mua từ {min_qty_kg} kg."` | `"Hải sản tươi và cấp đông, giá theo kg, mua từ {min_qty_kg} kg."` | Chốt N2, `CR-12-AC2` · ĐÃ ĐỐI CHIẾU · CHỜ `(L)` | `[ ] Chờ (L) — ngày: …` |
| E1-P11 | `backend/apps/content/management/shop_content/pages.json:297` | `home-commitments` (`/`) · `excerpt` | `"Cấp đông theo lô, giao tận nhà ở Phan Thiết, thanh toán bằng chuyển khoản quét mã QR."` | `"Hải sản tươi và cấp đông theo lô, giao tận nhà ở Phan Thiết, thanh toán bằng chuyển khoản quét mã QR."` | Chốt N2, `decisions.md:245,266` · ĐÃ ĐỐI CHIẾU · CHỜ `(L)` | `[ ] Chờ (L) — ngày: …` |
| E1-P12 | `backend/apps/content/management/shop_content/pages.json:302` | `home-commitments` (`/`) · Dòng cam kết 1 (điện thoại hiện phần đậm 16 ký tự; máy tính hiện cả câu) | `"- **Cấp đông theo lô** Mua tại cảng, mỗi lô có hạn dùng riêng."` | `"- **Tươi và cấp đông** Mua theo lô tại cảng, mỗi lô có hạn dùng riêng."` | Chốt N2, `CR-12-AC2`; tiêu đề đậm dài đúng 16 ký tự như bản cũ nên không tràn ở 360 px · ĐÃ ĐỐI CHIẾU · CHỜ `(L)` | `[ ] Chờ (L) — ngày: …` |

*(Phần thêm mục **"Hot deal"** vào trang `thanh-toan` tại `pages.json:157-164` xem chi tiết ở **Mục 3** bên dưới.)*

### 2.2 Chuyên mục Góc bếp — `backend/apps/content/management/shop_content/categories.json`

| Mã | `file:dòng` | Chuyên mục · Trường | Trước (nguyên văn trong repo) | Sau (đề xuất) | Nguồn đối chiếu · Trạng thái | Xác nhận của Lộc |
|---|---|---|---|---|---|---|
| E1-C01 | `backend/apps/content/management/shop_content/categories.json:7` | `Rã đông` · `description` | `"Cách rã đông từng loại hải sản cấp đông trước khi nấu."` | **Giữ nguyên:** `"Cách rã đông từng loại hải sản cấp đông trước khi nấu."` | Chốt N2, `CR-12-AC2` (*"giữ bài mẹo rã đông"*; chỉ hàng cấp đông mới rã đông, Shop có mục **Cấp đông**) · GIỮ NGUYÊN · CHỜ `(L)` | `[ ] Chờ (L) — ngày: …` |
| E1-C02 | `backend/apps/content/management/shop_content/categories.json:12` | `Món hấp` · `description` | `"Món hấp đơn giản từ cá, mực, tôm cấp đông."` | `"Món hấp đơn giản từ cá, mực, tôm tươi và cấp đông."` | Chốt N1, N2 (`CA-THU`, `MUC-ONG`, `TOM-SU-1` nay thuộc mục Tươi sống; tránh cụm `"cá tươi"` bị chặn ở `shop_content_pages.py:22`) · ĐÃ ĐỐI CHIẾU · CHỜ `(L)` | `[ ] Chờ (L) — ngày: …` |

### 2.3 Bài viết Góc bếp — `backend/apps/content/management/shop_content/posts.json`

| Mã | `file:dòng` | Bài viết · Vị trí | Trước (nguyên văn trong repo) | Sau (đề xuất) | Nguồn đối chiếu · Trạng thái | Xác nhận của Lộc |
|---|---|---|---|---|---|---|
| E1-B01 | `backend/apps/content/management/shop_content/posts.json:10` | `ra-dong-ca-dung-cach` · `seo_description` | `"Rã đông cá cấp đông trong ngăn mát hoặc nước lạnh để thịt vẫn chắc. Những điều nên tránh khi rã đông cá."` | **Giữ nguyên** (bài hướng dẫn rã đông cá cấp đông) | Chốt N2, `CR-12-AC2` (*"bài mẹo rã đông còn"*) · GIỮ NGUYÊN · CHỜ `(L)` | `[ ] Chờ (L) — ngày: …` |
| E1-B02 | `backend/apps/content/management/shop_content/posts.json:12` | `ra-dong-ca-dung-cach` · Đoạn mở bài | `"Cá cấp đông rã đúng cách thì thịt vẫn chắc. Rã vội bằng nước nóng hay để ngoài lâu thì phần ngoài mềm nhũn trong khi lõi còn đá, nấu lên dễ bở."` | **Giữ nguyên** (bài hướng dẫn rã đông cá cấp đông) | Chốt N2, `CR-12-AC2` · GIỮ NGUYÊN · CHỜ `(L)` | `[ ] Chờ (L) — ngày: …` |
| E1-B03 | `backend/apps/content/management/shop_content/posts.json:26` | `ra-dong-ca-dung-cach` · Mục `"Những điều nên tránh"` | `"- Cá đã rã đông thì không cấp đông lại."` | **Giữ nguyên** (nguyên tắc an toàn khi rã đông đồ đông) | Chốt N2, `CR-12-AC2` · GIỮ NGUYÊN · CHỜ `(L)` | `[ ] Chờ (L) — ngày: …` |
| E1-B04 | `backend/apps/content/management/shop_content/posts.json:36` | `ra-dong-tom` · `seo_description` | `"Cách rã đông tôm cấp đông trong ngăn mát hoặc nước lạnh để tôm không nhũn và giữ được vị."` | **Giữ nguyên** (bài hướng dẫn rã đông tôm cấp đông) | Chốt N2, `CR-12-AC2` · GIỮ NGUYÊN · CHỜ `(L)` | `[ ] Chờ (L) — ngày: …` |
| E1-B05 | `backend/apps/content/management/shop_content/posts.json:46` | `ra-dong-tom` · Mục `"Khi cần gấp"` | `"- Rã xong thì nấu ngay, không cấp đông lại."` | **Giữ nguyên** (nguyên tắc an toàn khi rã đông tôm đông) | Chốt N2, `CR-12-AC2` · GIỮ NGUYÊN · CHỜ `(L)` | `[ ] Chờ (L) — ngày: …` |
| E1-B06 | `backend/apps/content/management/shop_content/posts.json:56` | `muc-ong-hap-chien-hay-xao` · `seo_description` | `"Mực ống cấp đông nấu món gì: hấp gừng hành, chiên giòn hay xào lửa lớn. Cách cắt mực cho từng món."` | `"Mực ống nấu món gì: hấp gừng hành, chiên giòn hay xào lửa lớn. Cách sơ chế và cắt mực cho từng món."` | Chốt N1, N2 (`MUC-ONG` nay thuộc Tươi sống › Hải sản, bài gắn `@item_card MUC-ONG`) · ĐÃ ĐỐI CHIẾU · CHỜ `(L)` | `[ ] Chờ (L) — ngày: …` |
| E1-B07 | `backend/apps/content/management/shop_content/posts.json:58` *(bổ sung cùng bài)* | `muc-ong-hap-chien-hay-xao` · Đoạn mở bài | `"Mực ống đã làm sạch chỉ cần rã đông, rửa lại là nấu được. Cách cắt quyết định món nào hợp hơn."` | `"Mực ống tươi đã làm sạch chỉ cần rửa lại là nấu được; nếu là mực cấp đông thì rã đông trong ngăn mát trước. Cách cắt quyết định món nào hợp hơn."` | Chốt N1, N2 (để thân bài khớp `seo_description` dòng 56, đúng cho cả mực tươi lẫn mực cấp đông) · ĐÃ ĐỐI CHIẾU · CHỜ `(L)` | `[ ] Chờ (L) — ngày: …` |
| E1-B08 | `backend/apps/content/management/shop_content/posts.json:75` | `ca-thu-hap-gung-hanh` · `seo_description` | `"Cách làm cá thu hấp gừng hành cho 2–3 người từ cá thu cắt khúc cấp đông: nguyên liệu và 4 bước làm."` | `"Cách làm cá thu hấp gừng hành cho 2–3 người từ cá thu cắt khúc: nguyên liệu và 4 bước làm."` | Chốt N1, N2 (`CA-THU` nay thuộc Tươi sống › Cá; không viết `"cá tươi"` để tránh `BLOCKED` E2E) · ĐÃ ĐỐI CHIẾU · CHỜ `(L)` | `[ ] Chờ (L) — ngày: …` |
| E1-B09 | `backend/apps/content/management/shop_content/posts.json:78` *(bổ sung cùng bài)* | `ca-thu-hap-gung-hanh` · Dòng nguyên liệu 1 | `"- 500 g cá thu cắt khúc, đã rã đông"` | `"- 500 g cá thu cắt khúc (nếu dùng hàng cấp đông thì rã đông trước)"` | Chốt N1, N2 (khớp dòng 75 và thẻ `@item_card CA-THU`) · ĐÃ ĐỐI CHIẾU · CHỜ `(L)` | `[ ] Chờ (L) — ngày: …` |
| E1-B10 | `backend/apps/content/management/shop_content/posts.json:96` | `ca-thu-chien-sa-ot` · `seo_description` | `"Cách làm cá thu chiên sả ớt cho 2–3 người từ cá thu cắt khúc cấp đông: nguyên liệu và 3 bước làm."` | `"Cách làm cá thu chiên sả ớt cho 2–3 người từ cá thu cắt khúc: nguyên liệu và 3 bước làm."` | Chốt N1, N2 (`CA-THU` nay thuộc Tươi sống › Cá) · ĐÃ ĐỐI CHIẾU · CHỜ `(L)` | `[ ] Chờ (L) — ngày: …` |
| E1-B11 | `backend/apps/content/management/shop_content/posts.json:99` *(bổ sung cùng bài)* | `ca-thu-chien-sa-ot` · Dòng nguyên liệu 1 | `"- 500 g cá thu cắt khúc, đã rã đông"` | `"- 500 g cá thu cắt khúc (nếu dùng hàng cấp đông thì rã đông trước)"` | Chốt N1, N2 (khớp dòng 96 và thẻ `@item_card CA-THU`) · ĐÃ ĐỐI CHIẾU · CHỜ `(L)` | `[ ] Chờ (L) — ngày: …` |

### 2.4 Chữ giao diện cứng trong Shop FE — `frontend/features/` (lô E2 và lô E3)

| Mã | `file:dòng` | Lô sửa | Màn hình · Hằng/Hàm | Trước (nguyên văn trong repo) | Sau (đề xuất) | Nguồn đối chiếu · Trạng thái | Xác nhận của Lộc |
|---|---|---|---|---|---|---|---|
| E1-F01 | `frontend/features/home/homeBlocks.ts:148` | E2 | `/` Trang chủ · `fallbackStripText()` (dải tin dự phòng khi chưa có `home-banner`) | `` return `Hải sản cấp đông theo lô · mua từ ${kg} kg · giao tận nhà`; `` | `` return `Hải sản tươi và cấp đông theo lô · mua từ ${kg} kg · giao tận nhà`; `` | Chốt N2, `CR-12-AC2`, khớp `pages.json:282` · ĐÃ ĐỐI CHIẾU · CHỜ `(L)` | `[ ] Chờ (L) — ngày: …` |
| E1-F02 | `frontend/features/home/components/HomeScreen.tsx:38` | E3 | `/` Trang chủ · `DEFAULT_BANNER_TITLE` (tiêu đề banner dự phòng) | `const DEFAULT_BANNER_TITLE = "Cá Về: hải sản cấp đông theo lô";` | `const DEFAULT_BANNER_TITLE = "Cá Về: hải sản tươi và cấp đông theo lô";` | Chốt N2, `CR-12-AC2`, `02c:65` · ĐÃ ĐỐI CHIẾU · CHỜ `(L)` | `[ ] Chờ (L) — ngày: …` |
| E1-F03 | `frontend/features/content/components/KitchenListView.tsx:25` | E2 | `/blog/` Góc bếp · `LEAD` (câu dẫn dưới tiêu đề H1) | `const LEAD = "Mẹo rã đông và cách nấu hải sản cấp đông.";` | `const LEAD = "Mẹo sơ chế, rã đông và nấu hải sản tươi và cấp đông.";` | Chốt N2, `CR-12-AC2` (giữ `"rã đông"`, mở cho cả hàng tươi và cấp đông) · ĐÃ ĐỐI CHIẾU · CHỜ `(L)` | `[ ] Chờ (L) — ngày: …` |
| E1-F04 | `frontend/features/content/components/KitchenListView.tsx:27` | E2 | `/blog/` Góc bếp · `LIST_DESCRIPTION` (thẻ meta description) | `const LIST_DESCRIPTION = "Góc bếp Cá Về: mẹo rã đông và cách nấu hải sản cấp đông tại nhà.";` | `const LIST_DESCRIPTION = "Góc bếp Cá Về: mẹo sơ chế, rã đông và cách nấu hải sản tươi và cấp đông tại nhà.";` | Chốt N2, `CR-12-AC2` (80 ký tự ≤ 160) · ĐÃ ĐỐI CHIẾU · CHỜ `(L)` | `[ ] Chờ (L) — ngày: …` |

*(Ghi chú: dòng chú thích kỹ thuật `HomeScreen.tsx:345` là comment trong code, không hiển thị cho khách — không sửa theo `01-analysis.md:131` và phạm vi lô E3.)*

### 2.5 Dữ liệu giả đồng bộ với CMS — `frontend/features/content/mock.ts` (lô E2 sửa theo mục 2.1–2.3 và mục 3)

Mỗi dòng dưới đây là bản dữ liệu giả tương ứng 1–1 với `categories.json`, `pages.json`, `posts.json` (với `{min_qty_kg}` = `0,5`, `{qty_step_kg}` = `0,5`, `{hold_minutes}` = `30`). Lô E2 chỉ cập nhật các dòng mà mục gốc tương ứng đã có `(L)` của Lộc (`CR-12-AC1`, `CR-12-AC6`).

| Mã | `file:dòng` | Khớp mã gốc | Trước (nguyên văn trong repo) | Sau (đồng bộ theo bản gốc) | Xác nhận của Lộc |
|---|---|---|---|---|---|
| E1-M01 | `frontend/features/content/mock.ts:20` | E1-C01 (`categories.json:7`) | `"description": "Cách rã đông từng loại hải sản cấp đông trước khi nấu."` | **Giữ nguyên** | Theo E1-C01 |
| E1-M02 | `frontend/features/content/mock.ts:25` | E1-C02 (`categories.json:12`) | `"description": "Món hấp đơn giản từ cá, mực, tôm cấp đông."` | `"description": "Món hấp đơn giản từ cá, mực, tôm tươi và cấp đông."` | Theo E1-C02 |
| E1-M03 | `frontend/features/content/mock.ts:40` | E1-P01 (`pages.json:9`) | `"description": "Năm bước đặt hải sản cấp đông ở Cá Về: chọn món từ 0,5 kg, đặt hàng, chuyển khoản quét mã QR và nhận hàng tận nhà.",` | `"description": "Năm bước đặt hải sản tươi và cấp đông ở Cá Về: chọn món từ 0,5 kg, đặt hàng, chuyển khoản quét mã QR và nhận hàng tận nhà.",` | Theo E1-P01 |
| E1-M04 | `frontend/features/content/mock.ts:199` | E1-P02 (`pages.json:32`) | `"text": "Hải sản cấp đông, mua theo từng lô tại cảng. Nhận hàng xong, bạn cất ngay vào ngăn đá nếu chưa nấu."` | `"text": "Hải sản tươi và cấp đông, mua theo từng lô tại cảng. Khi nhận hàng, hàng tươi chưa nấu ngay bạn giữ ngăn mát, hàng cấp đông giữ ngăn đá; xem mục Bảo quản trên trang từng món."` | Theo E1-P02 |
| E1-M05 | `frontend/features/content/mock.ts:270` | E1-P04 (`pages.json:58`) | `"description": "Cá Về mua hải sản theo từng lô tại cảng, bán hàng cấp đông theo kg và giao tận nhà ở Phan Thiết. Xem cách chúng tôi mua, bảo quản và giao hàng.",` | `"description": "Cá Về mua hải sản theo từng lô tại cảng, bán hải sản tươi và cấp đông theo kg, giao tận nhà ở Phan Thiết. Xem cách chúng tôi mua, bảo quản và giao hàng.",` | Theo E1-P04 |
| E1-M06 | `frontend/features/content/mock.ts:271` | E1-P03 (`pages.json:56`) | `"excerpt": "Cá Về mua hải sản theo từng lô tại cảng, bán hàng cấp đông theo kg từ 0,5 kg và giao tận nhà bạn ở Phan Thiết.",` | `"excerpt": "Cá Về mua hải sản theo từng lô tại cảng, bán hải sản tươi và cấp đông theo kg từ 0,5 kg, giao tận nhà bạn ở Phan Thiết.",` | Theo E1-P03 |
| E1-M07 | `frontend/features/content/mock.ts:281` | E1-P05 (`pages.json:64`) | `"text": "Cá Về mua hải sản theo từng lô tại cảng, bán hàng cấp đông theo kg và giao tận nhà bạn."` | `"text": "Cá Về mua hải sản theo từng lô tại cảng, bán hải sản tươi và cấp đông theo kg, giao tận nhà bạn."` | Theo E1-P05 |
| E1-M08 | `frontend/features/content/mock.ts:315` | E1-P06 (`pages.json:68`) | `"text": "Giữ đông theo lô.",` | `"text": "Giữ lạnh theo lô.",` | Theo E1-P06 |
| E1-M09 | `frontend/features/content/mock.ts:365` | E1-P07 (`pages.json:76`) | `"text": "Cấp đông theo lô, rã đông là nấu"` | `"text": "Bảo quản theo từng loại hàng"` | Theo E1-P07 |
| E1-M10 | `frontend/features/content/mock.ts:376` | E1-P08 (`pages.json:78`) | `"text": "Cất ngay vào ngăn đá nếu chưa nấu. Hạn dùng ghi theo từng lô."` | `"text": "Hàng tươi chưa nấu ngay bạn giữ ngăn mát; hàng cấp đông cất vào ngăn đá. Cách bảo quản ghi riêng ở từng món, hạn dùng ghi theo từng lô."` | Theo E1-P08 |
| E1-M11 | `frontend/features/content/mock.ts:1396` | E1-B01 (`posts.json:10`) | `"description": "Rã đông cá cấp đông trong ngăn mát hoặc nước lạnh để thịt vẫn chắc. Những điều nên tránh khi rã đông cá.",` | **Giữ nguyên** | Theo E1-B01 |
| E1-M12 | `frontend/features/content/mock.ts:1410` | E1-B02 (`posts.json:12`) | `"text": "Cá cấp đông rã đúng cách thì thịt vẫn chắc. Rã vội bằng nước nóng hay để ngoài lâu thì phần ngoài mềm nhũn trong khi lõi còn đá, nấu lên dễ bở."` | **Giữ nguyên** | Theo E1-B02 |
| E1-M13 | `frontend/features/content/mock.ts:1509` | E1-B03 (`posts.json:26`) | `"text": "Cá đã rã đông thì không cấp đông lại."` | **Giữ nguyên** | Theo E1-B03 |
| E1-M14 | `frontend/features/content/mock.ts:1531` | E1-B04 (`posts.json:36`) | `"description": "Cách rã đông tôm cấp đông trong ngăn mát hoặc nước lạnh để tôm không nhũn và giữ được vị.",` | **Giữ nguyên** | Theo E1-B04 |
| E1-M15 | `frontend/features/content/mock.ts:1596` | E1-B05 (`posts.json:46`) | `"text": "Rã xong thì nấu ngay, không cấp đông lại."` | **Giữ nguyên** | Theo E1-B05 |
| E1-M16 | `frontend/features/content/mock.ts:1618` | E1-B06 (`posts.json:56`) | `"description": "Mực ống cấp đông nấu món gì: hấp gừng hành, chiên giòn hay xào lửa lớn. Cách cắt mực cho từng món.",` | `"description": "Mực ống nấu món gì: hấp gừng hành, chiên giòn hay xào lửa lớn. Cách sơ chế và cắt mực cho từng món.",` | Theo E1-B06 |
| E1-M17 | `frontend/features/content/mock.ts:1632` | E1-B07 (`posts.json:58`) | `"text": "Mực ống đã làm sạch chỉ cần rã đông, rửa lại là nấu được. Cách cắt quyết định món nào hợp hơn."` | `"text": "Mực ống tươi đã làm sạch chỉ cần rửa lại là nấu được; nếu là mực cấp đông thì rã đông trong ngăn mát trước. Cách cắt quyết định món nào hợp hơn."` | Theo E1-B07 |
| E1-M18 | `frontend/features/content/mock.ts:1700` | E1-B08 (`posts.json:75`) | `"description": "Cách làm cá thu hấp gừng hành cho 2–3 người từ cá thu cắt khúc cấp đông: nguyên liệu và 4 bước làm.",` | `"description": "Cách làm cá thu hấp gừng hành cho 2–3 người từ cá thu cắt khúc: nguyên liệu và 4 bước làm.",` | Theo E1-B08 |
| E1-M19 | `frontend/features/content/mock.ts:1721` | E1-B09 (`posts.json:78`) | `"text": "500 g cá thu cắt khúc, đã rã đông"` | `"text": "500 g cá thu cắt khúc (nếu dùng hàng cấp đông thì rã đông trước)"` | Theo E1-B09 |
| E1-M20 | `frontend/features/content/mock.ts:1797` | E1-B10 (`posts.json:96`) | `"description": "Cách làm cá thu chiên sả ớt cho 2–3 người từ cá thu cắt khúc cấp đông: nguyên liệu và 3 bước làm.",` | `"description": "Cách làm cá thu chiên sả ớt cho 2–3 người từ cá thu cắt khúc: nguyên liệu và 3 bước làm.",` | Theo E1-B10 |
| E1-M21 | `frontend/features/content/mock.ts:1818` | E1-B11 (`posts.json:99`) | `"text": "500 g cá thu cắt khúc, đã rã đông"` | `"text": "500 g cá thu cắt khúc (nếu dùng hàng cấp đông thì rã đông trước)"` | Theo E1-B11 |
| E1-M22 | `frontend/features/content/mock.ts:1892` | E1-P09 (`pages.json:282`) | `description: "Hải sản cấp đông theo lô · mua từ 0,5 kg · giao tận nhà",` | `description: "Hải sản tươi và cấp đông theo lô · mua từ 0,5 kg · giao tận nhà",` | Theo E1-P09 |
| E1-M23 | `frontend/features/content/mock.ts:1893` | E1-P09 (`pages.json:282`) | `excerpt: "Hải sản cấp đông theo lô · mua từ 0,5 kg · giao tận nhà",` | `excerpt: "Hải sản tươi và cấp đông theo lô · mua từ 0,5 kg · giao tận nhà",` | Theo E1-P09 |
| E1-M24 | `frontend/features/content/mock.ts:1898` | E1-P10 (`pages.json:289`) | `{ type: "paragraph", children: [{ text: "Hải sản cấp đông, giá theo kg, mua từ 0,5 kg." }] },` | `{ type: "paragraph", children: [{ text: "Hải sản tươi và cấp đông, giá theo kg, mua từ 0,5 kg." }] },` | Theo E1-P10 |
| E1-M25 | `frontend/features/content/mock.ts:1907` | E1-P11 (`pages.json:297`) | `description: "Cấp đông theo lô, giao tận nhà ở Phan Thiết, thanh toán bằng chuyển khoản quét mã QR.",` | `description: "Hải sản tươi và cấp đông theo lô, giao tận nhà ở Phan Thiết, thanh toán bằng chuyển khoản quét mã QR.",` | Theo E1-P11 |
| E1-M26 | `frontend/features/content/mock.ts:1908` | E1-P11 (`pages.json:297`) | `excerpt: "Cấp đông theo lô, giao tận nhà ở Phan Thiết, thanh toán bằng chuyển khoản quét mã QR.",` | `excerpt: "Hải sản tươi và cấp đông theo lô, giao tận nhà ở Phan Thiết, thanh toán bằng chuyển khoản quét mã QR.",` | Theo E1-P11 |
| E1-M27 | `frontend/features/content/mock.ts:1916` | E1-P12 (`pages.json:302`) | `[{ text: "Cấp đông theo lô", marks: ["bold"] }, { text: " Mua tại cảng, mỗi lô có hạn dùng riêng." }],` | `[{ text: "Tươi và cấp đông", marks: ["bold"] }, { text: " Mua tại cảng, mỗi lô có hạn dùng riêng." }],` | Theo E1-P12 |
| E1-M28 | `frontend/features/content/mock.ts:791` | E1-HD01 (`pages.json:158`) | `"text": "Mỗi đơn dùng tối đa 1 mã giảm giá. Mã không cộng dồn với ưu đãi khác; Cá Về tự chọn mức có lợi hơn cho bạn."` | `"text": "Mỗi đơn dùng tối đa 1 mã giảm giá. Mã không cộng dồn với ưu đãi tự động khác; Cá Về tự chọn mức có lợi hơn cho bạn. Riêng món đang Hot deal vẫn dùng được mã theo mục 6."` | Theo E1-HD01 |
| E1-M29 | `frontend/features/content/mock.ts:814` | E1-HD02 (`pages.json:162-163`) | `"text": "6. Hoá đơn"` (chưa có mục Hot deal trước đó) | Chèn 2 khối JSON `heading` `"6. Hot deal"` + `paragraph` (Mục 3.3) ngay trước khối này, và đổi `"text": "6. Hoá đơn"` → `"text": "7. Hoá đơn"` | Theo E1-HD02 |

---

## 3. Mục mới "Hot deal" trong trang Chính sách thanh toán (`CR-12-AC3`, `05-phap-ly.md` §1.5)

### 3.1 Đối chiếu căn cứ

- **Căn cứ pháp lý (`05-phap-ly.md` §1.4, §1.5, §1.6):** Luật Thương mại Đ.97 k1 và NĐ 248/2026 Đ.6 k1 điểm d yêu cầu công khai thông tin khuyến mại cho người mua trước khi đặt hàng (thời gian áp dụng, ý nghĩa giá cũ, quy tắc giữ giá đơn đã đặt, quan hệ với mã giảm giá).
- **Căn cứ quyết định (`01-analysis.md` chốt N3/Q-L2, `02-stories.md` L1–L6, `CR-12-AC3`):** thêm mục **"Hot deal"** vào trang CMS `thanh-toan` (`page_role: "payment"`), kèm đúng câu *"Mã giảm giá dùng được cùng Hot deal; tổng giảm của đơn tối đa 50% giá niêm yết."* Đồng thời làm rõ chữ *"ưu đãi tự động khác"* ở mục `5. Mã giảm giá` ngay phía trên để hai mục không mâu thuẫn nhau khi khách đọc liền mạch.

### 3.2 Bảng Trước → Sau trên `pages.json` và `content/mock.ts`

| Mã | `file:dòng` | Vị trí trong trang `thanh-toan` (`/pages/?slug=thanh-toan`) | Trước (nguyên văn trong repo) | Sau (đề xuất) | Nguồn đối chiếu · Trạng thái | Xác nhận của Lộc |
|---|---|---|---|---|---|---|
| E1-HD01 | `backend/apps/content/management/shop_content/pages.json:158` | Mục `## 5. Mã giảm giá`, ý 1 (đồng bộ `E1-M28`) | `"- Mỗi đơn dùng tối đa 1 mã giảm giá. Mã không cộng dồn với ưu đãi khác; Cá Về tự chọn mức có lợi hơn cho bạn."` | `"- Mỗi đơn dùng tối đa 1 mã giảm giá. Mã không cộng dồn với ưu đãi tự động khác; Cá Về tự chọn mức có lợi hơn cho bạn. Riêng món đang Hot deal vẫn dùng được mã theo mục 6."` | `BR-DM-18`, `BR-DM-40`, chốt N3/Q-L2 (tránh khách hiểu nhầm "ưu đãi khác" gồm cả Hot deal) · ĐÃ ĐỐI CHIẾU (`05-phap-ly.md` §1.6 đã soát) · CHỜ `(L)` | `[ ] Chờ (L) — ngày: …` |
| E1-HD02 | `backend/apps/content/management/shop_content/pages.json:162-163` | Chèn mục mới `## 6. Hot deal` ngay sau mục `5. Mã giảm giá`; đánh số lại `## 6. Hoá đơn` → `## 7. Hoá đơn` (đồng bộ `E1-M29`) | `"## 6. Hoá đơn"` + đoạn hoá đơn dòng 163 (chưa có mục Hot deal) | Thêm khối:<br>`"## 6. Hot deal",`<br>`"Hot deal là giá giảm của từng món trong thời gian ghi kèm món. Giá cũ hiển thị là giá Cá Về bán ngay trước đợt giảm. Đơn đặt trong thời gian Hot deal giữ giá Hot deal; nếu Hot deal kết thúc trước khi bạn bấm Đặt hàng, Shop báo giá mới trước khi tạo đơn. Mã giảm giá dùng được cùng Hot deal; tổng giảm của đơn tối đa 50% giá niêm yết.",`<br>rồi giữ nguyên nội dung mục Hoá đơn dưới tiêu đề `"## 7. Hoá đơn"` | `05-phap-ly.md` §1.5 (dòng 119), `CR-12-AC3` (`02-stories.md:480`), `BR-DM-40`, `BR-DM-41` · ĐÃ QUA `legal-vn` (`05-phap-ly.md` §1.5) · CHỜ `(L)` | `[ ] Chờ (L) — ngày: …` |

### 3.3 Bản nạp CMS (`pages.json`) và khối thân bài (`content/mock.ts`) để lô E2 và lô F dán trực tiếp

**Dạng dòng markup trong `backend/apps/content/management/shop_content/pages.json` (trang `slug: "thanh-toan"`):**

```json
        "## 5. Mã giảm giá",
        "- Mỗi đơn dùng tối đa 1 mã giảm giá. Mã không cộng dồn với ưu đãi tự động khác; Cá Về tự chọn mức có lợi hơn cho bạn. Riêng món đang Hot deal vẫn dùng được mã theo mục 6.",
        "- Mã chỉ dùng trong thời gian và với điều kiện ghi kèm mã. Mã có giới hạn tổng số lượt; hết lượt thì mã ngừng nhận dù chưa hết hạn. Mã không đổi ra tiền.",
        "- Số tiền giảm hiện trong tổng tiền trước khi bạn thanh toán.",
        "- Đơn quá {hold_minutes} phút mà chưa thanh toán thì lượt dùng mã được trả lại. Đơn đã thanh toán rồi bị huỷ thì Cá Về trả lại đúng số tiền bạn đã thanh toán, lượt dùng mã không được trả lại.",
        "## 6. Hot deal",
        "Hot deal là giá giảm của từng món trong thời gian ghi kèm món. Giá cũ hiển thị là giá Cá Về bán ngay trước đợt giảm. Đơn đặt trong thời gian Hot deal giữ giá Hot deal; nếu Hot deal kết thúc trước khi bạn bấm Đặt hàng, Shop báo giá mới trước khi tạo đơn. Mã giảm giá dùng được cùng Hot deal; tổng giảm của đơn tối đa 50% giá niêm yết.",
        "## 7. Hoá đơn",
        "Cần hoá đơn mang tên công ty, bạn gọi {hotline} hoặc nhắn Zalo [số Zalo] kèm mã đơn (bắt đầu bằng SO) và tên công ty, mã số thuế, địa chỉ, email nhận hoá đơn, trước khi Cá Về giao hàng."
```

**Dạng khối JSON trong `frontend/features/content/mock.ts` (`MOCK_ENTRY_MAP["thanh-toan"].body.blocks`):**

```json
        {
          "type": "heading",
          "level": 2,
          "text": "6. Hot deal"
        },
        {
          "type": "paragraph",
          "children": [
            {
              "text": "Hot deal là giá giảm của từng món trong thời gian ghi kèm món. Giá cũ hiển thị là giá Cá Về bán ngay trước đợt giảm. Đơn đặt trong thời gian Hot deal giữ giá Hot deal; nếu Hot deal kết thúc trước khi bạn bấm Đặt hàng, Shop báo giá mới trước khi tạo đơn. Mã giảm giá dùng được cùng Hot deal; tổng giảm của đơn tối đa 50% giá niêm yết."
            }
          ]
        },
```

---

## 4. Câu mô tả mục danh mục (Lộc nhập ở ERP tại lô F) và câu giao diện Hot deal / Ngâm tương

Bảng này gom các câu chữ công khai ngoài CMS của đợt `2026-12-12-shop-category-rename` để Lộc xác nhận một chỗ và đội đối chiếu ở lô C, D, F:

| Mã | Nơi lưu | Vị trí hiển thị trên Shop | Câu chữ | Nguồn đối chiếu · Trạng thái | Xác nhận của Lộc |
|---|---|---|---|---|---|
| E1-D01 | Dữ liệu `ItemGroup.description` (ERP Nhóm hàng, lô F) | Dưới tiêu đề mục **Tươi sống** (`/shop/?group=tuoi-song`) | `"Hải sản tươi, chưa cấp đông, giữ lạnh từ lúc về vựa tới khi giao."` (66/200 ký tự) | `05-phap-ly.md` §2 mục 3, `CR-1-AC4`, `CR-13-AC1` · ĐÃ QUA `legal-vn` · CHỜ `(L)` | `[ ] Chờ (L) — ngày: …` |
| E1-D02 | Dữ liệu `ItemGroup.description` (ERP Nhóm hàng, lô F — tuỳ chọn) | Dưới tiêu đề mục **Cấp đông** (`/shop/?group=cap-dong`) | `"Hải sản cấp đông, giữ đông ở vựa tới khi giao. Rã đông trong ngăn mát trước khi nấu."` (84/200 ký tự; hoặc để trống nếu Lộc chưa cần) | Chốt N1 (`CA-HOI-NU` vào Cấp đông), `BR-DM-25`, `BR-DM-36` · ĐÃ ĐỐI CHIẾU · CHỜ `(L)` | `[ ] Chờ (L) — ngày: …` |
| E1-D03 | Dữ liệu `ItemGroup.description` (ERP Nhóm hàng, lô F) | Dưới tiêu đề mục **Ngâm tương** (`/shop/?group=ngam-tuong`) | `"Các món ngâm tương do Cá Về tự làm sẽ mở bán sớm. Hiện chưa nhận đặt."` (69/200 ký tự) | `05-phap-ly.md` §3.4 mục 5, `CR-11-AC2`, `CR-13-AC1` · ĐÃ QUA `legal-vn` · CHỜ `(L)` | `[ ] Chờ (L) — ngày: …` |
| E1-U01 | Chữ giao diện FE (lô C-SHOP) | Đầu mục **Hot deal** (`/shop/?deal=hot`) | `"Hot deal hôm nay: món đang giảm giá, giá áp dụng tới giờ ghi trên từng món. Số lượng có hạn."` | `05-phap-ly.md` §1.5, `CR-7-AC1` · ĐÃ DUYỆT ở `02-stories.md` | (chữ giao diện đã chốt) |
| E1-U02 | Chữ giao diện FE (lô C-SHOP) | Trang chi tiết món, dưới giá (chỉ khi đủ điều kiện giá gạch 7 ngày) | `"Giá Hot deal áp dụng tới 23:59 dd/mm. Giá cũ {x}đ là giá bán ngay trước đợt giảm."` | `05-phap-ly.md` §1.5, `CR-7-AC3`, `02b` §6.1 · ĐÃ DUYỆT | (chữ giao diện đã chốt) |
| E1-U03 | Chữ giao diện FE (lô C-SHOP) | Hộp báo giá đổi ở bước Đặt hàng (`PRICE_CHANGED`) | Khi `PROMOTION_ENDED`: `"Giá món {tên} đã đổi vì Hot deal kết thúc lúc 23:59."` · Nút: `"Đặt tiếp với giá mới"` / `"Quay lại giỏ"` | `05-phap-ly.md` §1.5, `CR-8-AC2`, `02b` §6.1 · ĐÃ DUYỆT | (chữ giao diện đã chốt) |
| E1-U04 | Phản hồi API kiểm mã (`cap_note`, lô C-BE/C-SHOP) | Giỏ hàng / Đặt hàng khi chạm trần tổng 50% | `"Mã giảm còn {x}đ vì tổng giảm của đơn tối đa 50% giá niêm yết."` | `CR-9-AC2`, `02b` §3.4 · ĐÃ DUYỆT | (chữ giao diện đã chốt) |
| E1-U05 | Chữ giao diện FE (lô D-SHOP) | Thẻ/trang món `"Sắp có"` và dòng giỏ cũ của món vừa chuyển `"Sắp có"` | Trên thẻ/trang món: nhãn `"Sắp có"` (không giá, không nút giỏ) · Trong giỏ cũ: `"Sắp có, chưa nhận đặt"` | `05-phap-ly.md` §3.4, `CR-11-AC2`, `CR-11-AC5`, `02b` §6.1 · ĐÃ DUYỆT | (chữ giao diện đã chốt) |

---

## 5. Phát hiện thêm ngoài danh sách `CR-12` khi rà code (cần điều phối viên mở phạm vi trước E2/E3)

Khi rà toàn bộ `frontend/` và `backend/apps/content/` cho `CR-12-AC2` (*"Khách mở trang chủ (dải tin, banner mặc định), `/about/`, trang cách mua, Góc bếp ở 360 và 1280 → không còn câu khẳng định mọi hàng là cấp đông"*), còn **2 chỗ hiển thị trực tiếp trên giao diện**, **nhóm metadata SEO trong `frontend/app/`** (đang khoá bởi hồ sơ 20/12 khác theo `02c:42`), và **2 tệp kiểm thử** sẽ đỏ nếu chưa cập nhật cùng E2/E3:

### 5.1 Chữ hiển thị và SEO ngoài danh sách `CR-12` (đề xuất Lộc xác nhận luôn cùng lượt)

| Mã | `file:dòng` | Đang hiện ở đâu | Trước (nguyên văn trong repo) | Sau (đề xuất) | Ghi chú phạm vi `02c` | Xác nhận của Lộc |
|---|---|---|---|---|---|---|
| E1-X01 | `frontend/components/ShopFooter.tsx:213` | Chân trang F1 trên **mọi màn** (`/`, `/about/`, `/pages/?slug=cach-mua-hang`, `/blog/`, `/shop/`) | `<p className={s.sentence}>Hải sản cấp đông theo lô, giá tính theo kg, giao tận nhà.</p>` | `<p className={s.sentence}>Hải sản tươi và cấp đông theo lô, giá tính theo kg, giao tận nhà.</p>` | **PHÁT HIỆN THÊM NGOÀI `02c`**: chưa có trong cột "Được sửa" của E2/E3; không sửa thì ảnh chụp `CR-12-AC2` vẫn còn câu này ở cuối trang | `[ ] Chờ (L) — ngày: …` |
| E1-X02 | `frontend/app/about/AboutScreen.tsx:272` | Huy hiệu ngay trên tiêu đề H1 của trang `/about/` | `<span className={s.badge}>Hải sản cấp đông theo lô</span>` | `<span className={s.badge}>Hải sản tươi và cấp đông theo lô</span>` | **PHÁT HIỆN THÊM NGOÀI `02c`**: nằm trong `frontend/app/` đang khoá (`02c:42`); cần mở khoá sau khi việc install-topbar xong để `/about/` đạt `CR-12-AC2` | `[ ] Chờ (L) — ngày: …` |
| E1-X03 | `frontend/app/layout.tsx:23, 27` | `<title>` mặc định và `<meta name="description">` gốc Shop | `:23` `"Cá Về — Hải sản cấp đông theo lô, giao tận nhà"`<br>`:27` `"Hải sản cấp đông theo kg, từ 0,5 kg: cá, tôm, mực, cua ghẹ và combo nấu nhanh. Thanh toán quét mã QR, giao tận nhà."` | `:23` `"Cá Về — Hải sản tươi và cấp đông theo lô, giao tận nhà"`<br>`:27` `"Hải sản tươi và cấp đông theo kg, từ 0,5 kg: cá, tôm, mực, cua ghẹ và combo nấu nhanh. Thanh toán quét mã QR, giao tận nhà."` | Đang khoá `frontend/app/` (`02c:42`); đề xuất gộp vào lô dọn sau khi mở khoá | `[ ] Chờ (L) — ngày: …` |
| E1-X04 | `frontend/app/page.tsx:7, 9` | `<title>` và `<meta name="description">` trang chủ `/` | `:7` `"Cá Về — Hải sản cấp đông theo lô, giao tận nhà"`<br>`:9` `"Mua hải sản cấp đông theo kg, từ 0,5 kg: cá, tôm, mực, cua ghẹ và combo nấu nhanh. Thanh toán quét mã QR, giao tận nhà ở Phan Thiết."` | `:7` `"Cá Về — Hải sản tươi và cấp đông theo lô, giao tận nhà"`<br>`:9` `"Mua hải sản tươi và cấp đông theo kg, từ 0,5 kg: cá, tôm, mực, cua ghẹ và combo nấu nhanh. Thanh toán quét mã QR, giao tận nhà ở Phan Thiết."` | Đang khoá `frontend/app/` (`02c:42`) | `[ ] Chờ (L) — ngày: …` |
| E1-X05 | `frontend/app/about/page.tsx:10` | `<meta name="description">` tĩnh của `/about/` | `"Cá Về mua hải sản theo từng lô tại cảng, bán hàng cấp đông theo kg và giao tận nhà ở Phan Thiết. Xem cách chúng tôi mua, bảo quản và giao hàng."` | `"Cá Về mua hải sản theo từng lô tại cảng, bán hải sản tươi và cấp đông theo kg, giao tận nhà ở Phan Thiết. Xem cách chúng tôi mua, bảo quản và giao hàng."` | Đang khoá `frontend/app/` (`02c:42`); khớp `E1-P04` | `[ ] Chờ (L) — ngày: …` |
| E1-X06 | `frontend/app/shop/layout.tsx:6, 7` | `<title>` và `<meta name="description">` của `/shop/` | `:6` `title: "Shop hải sản cấp đông"`<br>`:7` `description: "Đặt mua hải sản đông lạnh: cá, tôm, mực, cua ghẹ và combo — giao tận nhà."` | `:6` `title: "Bảng hàng hải sản tươi và cấp đông"`<br>`:7` `description: "Đặt mua hải sản tươi và cấp đông: cá, tôm, mực, cua ghẹ và combo — giao tận nhà."` | Đang khoá `frontend/app/` (`02c:42`) | `[ ] Chờ (L) — ngày: …` |
| E1-X07 | `frontend/app/install-app/page.tsx:8` · `frontend/lib/siteUrl.ts:29` | Mô tả trang `/install-app/` và `alt` ảnh chia sẻ mặc định | `install-app/page.tsx:8` `"…đặt hải sản cấp đông giao tận nhà."`<br>`siteUrl.ts:29` `"Cá Về — Hải sản cấp đông theo lô, giao tận nhà"` | `install-app/page.tsx:8` `"…đặt hải sản tươi và cấp đông giao tận nhà."`<br>`siteUrl.ts:29` `"Cá Về — Hải sản tươi và cấp đông theo lô, giao tận nhà"` | Đang khoá `frontend/app/` (`02c:42`) | `[ ] Chờ (L) — ngày: …` |

### 5.2 Tệp kiểm thử cần mở phạm vi cho lô E2 và lô E3

- **Cho lô E2:** thêm `frontend/scripts/test-home-content.mjs` (dòng `54, 57, 94–96, 108, 116` đang kiểm chuỗi cũ của `fallbackStripText`, `home-banner`, `home-commitments`); `backend/apps/content/tests/test_load_shop_content.py` (dòng `430, 449`) đã thuộc mục *"test của lệnh đó"* của lô E2.
- **Cho lô E3:** `frontend/e2e/shop_general_rules.py` dòng `703` đang kiểm `"Cá Về: hải sản cấp đông theo lô" in h1_404.inner_text()` (khớp `DEFAULT_BANNER_TITLE`) và dòng `715, 716, 728` kiểm chữ giả lập `home-banner` — cần cập nhật cùng E3 (hoặc C-SHOP/D-SHOP nếu hai lô đó chạm tệp này trước).

---

## 6. Quy trình cập nhật CMS không ghi đè bài sửa tay (`CR-12-AC4`)

1. **Hiện trạng lệnh `load_shop_content.py` đã đọc (`backend/apps/content/management/commands/load_shop_content.py:163-176, 316-341`):**
   - Chuyên mục (`_load_categories`, `:167-174`): nếu chuyên mục đã tồn tại theo `name_key`, lệnh in `"chuyên mục đã có"` và **không ghi đè** `description`.
   - Trang và bài (`_process_one`, `:316-330`): nếu bản ghi đã tồn tại và có dấu hiệu sửa tay (`last_hash is None`, `updated_by` khác người chạy lệnh, hoặc `draft_hash != last_loaded_hash`) mà không truyền `--overwrite`, lệnh nâng `EntrySkipped("đã sửa")` và **bỏ qua**, giữ nguyên bài đang đăng. Ngược lại, nếu bài trên môi trường đó chỉ mới nạp bằng lệnh và chưa ai sửa tay (`draft_hash == last_loaded_hash`, cùng `author`), chạy lại lệnh **sẽ cập nhật** sang bản JSON mới.
2. **Cách triển khai ở lô E2 và lô F (`CR-12-AC4`, `02c:64, 66, 94`):**
   - **Không chạy `load_shop_content --overwrite`** trên staging và production.
   - Ở lô F (staging trước, production sau khi Duy duyệt), Chủ/điều phối mở **ERP → Nội dung** đối chiếu từng mục đã có `(L)` trong bảng Mục 2 và Mục 3 (`cach-mua-hang`, `gioi-thieu`, `thanh-toan`, `home-banner`, `home-commitments`, chuyên mục `Món hấp`, 3 bài `muc-ong-hap-chien-hay-xao`, `ca-thu-hap-gung-hanh`, `ca-thu-chien-sa-ot`), sửa tay phần chữ tương ứng rồi bấm **Đăng bản sửa**.
   - Các tệp `pages.json`, `categories.json`, `posts.json` vẫn được cập nhật ở lô E2 để môi trường mới/test E2E sạch (`run_shop_e2e.py --suite content_pages`) nạp ra đúng chữ mới.

---

## 7. Kiểm tra bộ lọc chữ công khai & điểm chờ duyệt

- **Đã kiểm tự động toàn bộ câu "Sau" ở Mục 2, 3, 4, 5:**
  - `public_text_error` (`backend/apps/catalog/items/public_text.py:27-38`): **0 lỗi** (không SĐT, không giá tiền `đ/k`, không mã lô, không `"giá vốn"`, `"nhà cung cấp"`, `"tên tàu"`, `"ngày nhập"`, `"nhập lô"`).
  - `public_claim_error` (`02b-tech-design.md` §8 R7, L9): **0 lỗi** (không `"rẻ nhất"`, `"giá sốc nhất thị trường"`, `"giá gốc"`, `"xả kho"`, `"cận hạn"`; câu mục Ngâm tương `E1-D03` không chứa cụm cấm `"an toàn"`, `"sạch"`, `"đạt chuẩn"`, `"đã kiểm nghiệm"`, `"tốt cho sức khoẻ"`, `"chữa"`, `"bổ"` có dấu).
  - Máy quét CMS `DEFAULT_BLOCKED_CLAIMS` + `CONTENT_COST_KEYWORDS` (`backend/apps/content/body/scan.py:64-93`) và `BLOCKED` của E2E (`frontend/e2e/shop_content_pages.py:22`): **0 cảnh báo, 0 cụm chặn** (không có `"tươi sống"`, `"cá tươi"`, `"miễn phí giao"`, `"phí giao"`, `"giao trong ngày"`, `"cân đúng"`, `"hút chân không"`, `"cấp đông ngay tại cảng"`).
- **Câu cần `legal-vn` soát:**
  - Mục `## 6. Hot deal` (`E1-HD02`) và câu làm rõ ở `## 5. Mã giảm giá` (`E1-HD01`) đã bám nguyên văn khung `05-phap-ly.md` §1.5–1.6 và chốt Q-L2 của Duy (`CR-12-AC3`). Không phát sinh cam kết pháp lý mới.
- **Câu cần Lộc xác nhận `(L)` + ngày (`CR-12-AC1`, `CR-12-AC3`):**
  - 12 dòng `pages.json` (`E1-P01`…`E1-P12`), 2 dòng `categories.json` (`E1-C01`, `E1-C02`), 11 dòng `posts.json` (`E1-B01`…`E1-B11`), 4 dòng chữ cứng FE (`E1-F01`…`E1-F04`), 2 dòng Chính sách thanh toán (`E1-HD01`, `E1-HD02`), 3 câu mô tả mục ERP (`E1-D01`…`E1-D03`), và 7 mục bổ sung ngoài `02c` (`E1-X01`…`E1-X07`).
  - *(Tuỳ chọn hỏi thêm Lộc cho sau này, không chặn đợt này)*: hai bài rã đông `ra-dong-ca-dung-cach` (`posts.json:27`, `@item_card CA-THU`) và `ra-dong-tom` (`posts.json:47`, `@item_card TOM-SU-1`) đang gắn thẻ mặt hàng nay thuộc nhóm Tươi sống; Lộc muốn giữ thẻ món như gợi ý mua kèm hay đổi bài rã đông cá sang `@item_card CA-HOI-NU` (món thuộc mục Cấp đông)?
- **Số `[placeholder]` mới sinh trong tài liệu này:** **0** (các chỗ `{min_qty_kg}`, `{qty_step_kg}`, `{hold_minutes}`, `{hotline}` là biến hệ thống có sẵn của `load_shop_content.py:140-150`; `[số Zalo]` ở mục `7. Hoá đơn` là placeholder cũ giữ nguyên).
