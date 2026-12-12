# Nghiên cứu tối ưu chi phí hạ tầng Cá Về (dưới 300.000 đ/tháng, không chậm, không tự dừng)

```mermaid
flowchart TD
  A["Mục tiêu: tổng chi phí dưới 300.000 đ mỗi tháng"] --> B["Hai yêu cầu cứng: web mở nhanh, dữ liệu không tự tạm dừng"]
  B --> C["Rà các khoản đang tốn và các phương án hạ tầng"]
  C --> D["Dọn kho ảnh gói cài đặt cũ và phiên bản khoá bí mật thừa"]
  C --> E["Lưu đệm danh mục hàng và bài viết trên mạng phân phối nội dung"]
  C --> F["Lịch gọi định kỳ 10 đến 15 phút vừa dọn đơn quá hạn vừa giữ ấm máy chủ và dữ liệu"]
  D --> G{"Duy duyệt phương án giữ kiến trúc hiện tại kèm tối ưu?"}
  E --> G
  F --> G
  G -- "duyệt" --> H["Thử toàn bộ cấu hình trên môi trường thử trước"]
  H --> I{"Kiểm thử đạt và không rò dữ liệu?"}
  I -- "chưa đạt" --> J["Quay lại cấu hình cũ trong vài phút"]
  I -- "đạt" --> K{"Duy duyệt đưa lên hệ thống thật?"}
  K -- "duyệt" --> L["Áp lên hệ thống thật, tổng chi khoảng 10.000 đến 32.000 đ mỗi tháng"]
  G -- "sau này dữ liệu vượt 500 MB" --> M{"Duy duyệt chuyển dữ liệu khách sang nhà cung cấp mới?"}
  M -- "duyệt" --> N["Thử bằng dữ liệu giả ở môi trường thử rồi mới chuyển thật"]
```

> Nghiên cứu hạ tầng · Ngày thực hiện: **2026-12-12** · Người duyệt: **Duy (PO)**
> Ràng buộc: Tổng chi phí **Supabase + Firebase / Google Cloud ≤ 300.000 đ/tháng** (~11,54 – 12,00 USD/tháng), web **không bị chậm** và **không bị tự tạm dừng (pause)**.
> Tuân thủ: `AGENTS.md` (bất biến 1 — không rò giá vốn, bất biến 3 — không xoá chứng từ, bất biến 9 — bảo vệ dữ liệu cá nhân khách), `doc/ops/moi-truong.md` và `doc/ops/go-live-phap-ly.md`.

---

## 1. Tóm tắt điều hành & Giả định tính toán

### 1.1. Tỷ giá giả định và quy tắc quy đổi
- **Tỷ giá tham chiếu thực tế**: Tỷ giá USD bán ra tại Vietcombank ngày **2026-12-12** là **26.250 VND/USD** (mua chuyển khoản 25.870 VND/USD — nguồn: `https://www.vietcombank.com.vn/vi-VN/KHCN/Cong-cu-Tien-ich/Ty-gia`, đọc ngày 2026-12-12).
- **Tỷ giá giả định dùng xuyên suốt báo cáo**: **1 USD = 26.000 VND** (mức bảo thủ sát thực tế thanh toán thẻ quốc tế; với tỷ giá này, trần **300.000 đ/tháng** tương đương **11,54 USD/tháng**; nếu tính chẵn 25.000 VND/USD như ước tính nhanh của anh Duy thì tương đương **12,00 USD/tháng**).
- **Tháng tính cước chuẩn**: **730 giờ = 2.628.000 giây** (ngoại trừ Cloud Scheduler được Google niêm yết theo chu kỳ 31 ngày).

### 1.2. Kết luận nhanh trong 5 ý
1. **Hiện trạng Google Cloud rất nhẹ ở phần chạy code, nhưng đang rò tiền lẻ cố định ở phần lưu trữ bí mật và image cũ**: Với 286 request trong 12 ngày đầu tháng 12, Cloud Run Services và Firebase Hosting tốn **0 đ**. Khoản tốn tiền thật hiện nằm ở **Secret Manager (~20 secret → tối thiểu 0,84 USD/tháng ≈ 21.800 đ, cao hơn nếu còn version cũ chưa `destroy`)** và **Artifact Registry (~1,65 GB vượt mốc miễn phí 0,5 GiB → ~0,12 USD/tháng ≈ 3.100 đ, tăng dần mỗi lần build)**.
2. **Bẫy ngầm của Cloud Run Jobs**: Google tính tiền Cloud Run Job **tối thiểu 1 phút (60 giây) cho mỗi lần khởi chạy** dù lệnh chạy chỉ mất 2 giây (`https://cloud.google.com/run/pricing`, đọc 2026-12-12). Đó là lý do chỉ 12 ngày đầu tháng các job nền đã ngốn **21.300 giây tính tiền**. Nếu bật đủ các job 5–15 phút/lần bằng Cloud Run Job, riêng tiền Job sẽ vượt trần miễn phí.
3. **Phương án B (`min-instances=1` giữ nguyên cấu hình 1 vCPU, 512 MiB tại Singapore) VƯỢT NGÂN SÁCH**: Vùng `asia-southeast1` (Singapore) thuộc **Tier 2** của Cloud Run. Giữ ấm 1 instance 1 vCPU + 512 MiB suốt 730 giờ tốn riêng **13,80 USD/tháng (~358.800 đ/tháng)** tiền idle CPU + idle RAM, chưa kể các mục khác → vượt trần 300.000 đ.
4. **Chuyển DB sang Neon Free / Cloud SQL / CockroachDB / Xata không giải quyết tốt bài toán**:
   - **Neon Free** buộc ngủ sau **5 phút** (`cannot disable`) và chỉ cấp **100 CU-giờ/tháng** (= 400 giờ chạy ở mức 0,25 CU < 730 giờ/tháng): nếu ping giữ ấm sẽ hết sạch quota vào ngày thứ 17 của tháng; nếu không ping thì sau mỗi 5 phút vắng khách, truy cập đầu tiên bị trễ kép (Cloud Run + Neon thức dậy).
   - **Cloud SQL `db-f1-micro`** tại Singapore tốn **~16,25 – 19,14 USD/tháng (~422.500 – 497.600 đ)** → vượt trần.
   - **CockroachDB** đã bỏ gói miễn phí vĩnh viễn cho tổ chức mới từ 15/09/2026 (chỉ còn 400 USD dùng thử 30 ngày, sau đó từ ~41,6+ USD/tháng) và không tương thích chuẩn ORM PostgreSQL của Django. **Xata** vừa sáp nhập vào ClickHouse và đã rút bảng giá công khai từ 09/12/2026.
5. **Khuyến nghị chọn Phương án F1 (Kết hợp A + E + Gộp lệnh định kỳ vào API nội bộ + Dọn GCP)**: Giữ **Supabase Free** + **Cloud Run `min-instances=0`** + dùng chính lịch 10–15 phút của Cloud Scheduler gọi endpoint nội bộ trên `cangca-api` (vừa chạy huỷ đơn hết hạn TTL mà không tốn 60 giây tối thiểu của Cloud Run Job, vừa giữ ấm `cangca-api`, vừa thực thi SQL thật để Supabase không bao giờ bị pause 7 ngày) + **Cache CDN Firebase Hosting** cho danh mục & bài viết công khai (khách lướt Shop trong ~15–50 ms kể cả khi container lạnh) + **dọn Secret Manager & Artifact Registry**. Tổng chi phí chỉ **~0,40 – 1,20 USD/tháng (~10.400 – 31.200 đ/tháng)**, **không đụng dữ liệu cá nhân khách**.

---

## 2. Bảng đối chiếu biểu giá & hạn mức chính thức (xác minh ngày 2026-12-12)

Mọi con số dưới đây được đọc trực tiếp từ trang giá/tài liệu chính thức của nhà cung cấp vào ngày **2026-12-12**:

| Dịch vụ | Mức miễn phí hiện hành | Đơn giá vượt mức (vùng đang dùng / tương đương) | Nguồn chính thức & Ngày đọc |
|---|---|---|---|
| **Supabase Free** | **0 USD/tháng**: tối đa 2 active projects/org, **500 MB DB/project**, Shared CPU • 500 MB RAM, 5 GB egress + 5 GB cached egress, 1 GB file storage. **Không có backup tự động**. **Tự pause sau 7 ngày ít/không có truy vấn DB** (khôi phục tay trong hạn 1 năm). | Không thu vượt mức (đầy 500 MB sẽ chặn ghi / phải nâng gói). | `https://supabase.com/pricing` và `https://supabase.com/docs/guides/platform/free-project-pausing` (đọc 2026-12-12) |
| **Supabase Pro** | Gói trả phí từ **25 USD/tháng** (đã gồm 10 USD compute credit vừa đủ 1 máy **Micro: 1 GB RAM, Shared CPU**), 8 GB disk/project, 250 GB egress, **daily backup lưu 7 ngày**, **không bao giờ tự pause**. | Project phụ từ 10 USD/tháng; ổ đĩa thêm 0,125 USD/GB; egress thêm 0,09 USD/GB. | `https://supabase.com/pricing` (đọc 2026-12-12) |
| **Cloud Run Services** (Request-based, `asia-southeast1` — **Tier 2**) | Miễn phí/billing account/tháng tính theo tín dụng giá Tier 1 (`us-central1`): **180.000 vCPU-giây** (= 4,32 USD → tương đương **~128.571 vCPU-giây active** tại Singapore), **360.000 GiB-giây** (= 0,90 USD → tương đương **~257.142 GiB-giây active** tại Singapore), **2.000.000 request**. Instance idle khi `min-instances=0` **không tính tiền**. | Tại `asia-southeast1` (Tier 2): Active CPU **0,0000336 USD/vCPU-s**; Active RAM **0,0000035 USD/GiB-s**; **Idle CPU (`min-instances`) 0,0000035 USD/vCPU-s**; **Idle RAM (`min-instances`) 0,0000035 USD/GiB-s**; Request **0,40 USD/1 triệu**. *(Vùng `asia-southeast3` Bangkok thuộc Tier 1: Active CPU 0,000024, Idle CPU/RAM 0,0000025).* | `https://cloud.google.com/run/pricing` và `https://cloud.google.com/free/docs/free-cloud-features` (đọc 2026-12-12) |
| **Cloud Run Jobs** (`asia-southeast1` — **Tier 2**) | Miễn phí/billing account/tháng theo giá Tier 1: **240.000 vCPU-giây** (= 4,32 USD → **200.000 vCPU-giây** tại Singapore), **450.000 GiB-giây** (= 0,90 USD → **375.000 GiB-giây** tại Singapore). | Tại `asia-southeast1`: CPU **0,0000216 USD/vCPU-s**, RAM **0,0000024 USD/GiB-s**. **Tính tối thiểu 1 phút (60 giây) cho mỗi instance khởi chạy**. | `https://cloud.google.com/run/pricing` (đọc 2026-12-12) |
| **Secret Manager** | **6 active secret versions/tháng** (gồm cả trạng thái `Enabled` và `Disabled`; bản `Destroyed` miễn phí) + **10.000 lượt truy cập/tháng** trên toàn billing account. | **0,06 USD / active version / tháng** (`0,000082192 USD/giờ`); **0,03 USD / 10.000 lượt truy cập**. | `https://cloud.google.com/secret-manager/pricing` (đọc 2026-12-12) |
| **Artifact Registry** | **0,5 GiB-tháng** đầu tiên trên toàn billing account. Truyền tải vào Cloud Run cùng vùng miễn phí. | **~0,10 USD / GiB-tháng** (`0,000136986 USD/GiB-giờ`). | `https://cloud.google.com/artifact-registry/pricing` (đọc 2026-12-12) |
| **Cloud Scheduler** | **3 job miễn phí/tháng** trên toàn billing account. **Job đang tạm dừng (`PAUSED`) vẫn bị tính là 1 job**. Không tính phí theo số lần kích chạy. | **0,10 USD / job / 31 ngày** (~0,003 USD/ngày). | `https://cloud.google.com/scheduler/pricing` (đọc 2026-12-12) |
| **Cloud Storage** (`asia-southeast1`) | Mức miễn phí 5 GB Standard **chỉ áp dụng cho 3 vùng Mỹ** (`us-west1`, `us-central1`, `us-east1`), **không áp dụng cho `asia-southeast1`**. | Tại `asia-southeast1`: Standard **0,020 USD/GiB-tháng**, Nearline **0,010 USD/GiB-tháng**, Coldline **0,005 USD/GiB-tháng**, Archive **0,0015 USD/GiB-tháng** (+ phí thao tác Class A/B và egress Internet). | `https://cloud.google.com/storage/pricing` (đọc 2026-12-12) |
| **Firebase Hosting** (Blaze plan) | Giữ nguyên hạn mức miễn phí của Spark: **10 GB lưu trữ** và **360 MB/ngày (~10,8 GB/tháng) băng thông tải ra**, miễn phí SSL & nhiều site/project. | Lưu trữ vượt mức: **0,026 USD/GB**; Băng thông vượt mức: **0,15 USD/GB**. | `https://firebase.google.com/pricing` (đọc 2026-12-12) |
| **Cloud Build** | **2.500 build-minutes miễn phí/tháng** trên toàn billing account (máy `e2-standard-2` default pool). | `e2-standard-2`: **0,006 USD/phút** (`e2-medium`: 0,003 USD/phút). | `https://cloud.google.com/build/pricing` (đọc 2026-12-12) |
| **Neon Postgres** (AWS `aws-ap-southeast-1`) | **Free (0 USD)**: 100 projects, **100 CU-giờ/project/tháng** (= 400 giờ ở mức nhỏ nhất 0,25 CU / 1 GB RAM), **1 GB lưu trữ/project** (tối đa 20 GB/account), 5 GB egress, **bắt buộc scale-to-zero sau 5 phút nghỉ** (không tắt được), khôi phục lịch sử 6 giờ. | **Launch** (không phí tối thiểu tháng, hoá đơn < 0,50 USD không thu): **0,106 USD/CU-giờ** + **0,35 USD/GB-tháng**, 500 GB egress, cho phép tắt scale-to-zero. | `https://neon.com/pricing`, `https://neon.com/docs/introduction/plans` và `https://neon.com/docs/introduction/regions` (đọc 2026-12-12) |
| **Cloud SQL Postgres** (`asia-southeast1`) | Không có Always Free. | `db-f1-micro` (shared CPU, 0,6 GiB RAM, Zonal, không SLA): **10,731 USD/tháng** (`0,0126 USD/giờ`); SSD Zonal/HA: **~0,187 – 0,476 USD/GiB-tháng**; Public IPv4 đang gắn ~**3,65 USD/tháng** (IPv4 khi máy tắt/idle: **0,011 – 0,0154 USD/giờ** ≈ 8,03 – 11,24 USD/tháng). | `https://cloud.google.com/sql/docs/postgres/pricing` và `https://cloud.google.com/sql/pricing` (đọc 2026-12-12) |
| **Aiven for PostgreSQL** | **Free (0 USD)**: 1 VM, 1 CPU, 1 GB RAM, 1 GB lưu trữ; **tự tắt (power off) khi không có hoạt động liên tục**, **không được chọn vùng/cloud**, không connection pooling. | **Developer (5 USD/tháng)**: 1 CPU, 1 GB RAM, 8 GB lưu trữ, **không tự tắt**, 1 bản backup thảm hoạ, nhưng **vẫn không được chọn vùng/cloud**. **Hobbyist (từ 12 USD/tháng)**: 1 CPU, 1 GB RAM, 8 GB, chọn được vùng Singapore (`sgp`). | `https://aiven.io/pricing` và `https://aiven.io/docs/platform/concepts/free-plan` (đọc 2026-12-12) |
| **CockroachDB Cloud** (Continuum) | Từ **15/09/2026**, **không còn gói miễn phí vĩnh viễn** cho tổ chức mới; chỉ có **400 USD tín dụng dùng thử 30 ngày**. | Bản Standard: từ **0,057 – 0,092 USD/vCPU-giờ** (~41,61 – 67,16 USD/vCPU-tháng) + lưu trữ + backup. | `https://www.cockroachlabs.com/pricing/` (đọc 2026-12-12) |
| **Xata** | **Chưa xác minh / Không còn bảng giá công khai**: Ngày 09/12/2026 Xata thông báo sáp nhập ClickHouse và huỷ hiệu lực bảng giá cũ. | Phải liên hệ đội kinh doanh (`sales@xata.io`). | `https://xata.io/pricing.md` (cập nhật 2026-12-09, đọc 2026-12-12) |
| **DigitalOcean Droplets** / **Railway** (tham chiếu F2) | Railway Free: 5 USD credit 30 ngày đầu, sau đó ngủ khi vắng khách (0,5 GB disk). DigitalOcean không có Always Free VM. | **DigitalOcean Basic Droplet** (chọn vùng Singapore): **4,00 USD/tháng** (1 vCPU, 512 MB RAM) hoặc **6,00 USD/tháng** (1 vCPU, 1 GB RAM, 25 GB SSD). **Railway Hobby**: tối thiểu **5,00 USD/tháng** (kèm 5 USD credit; RAM thức 20 USD/GB-tháng, CPU active 40 USD/vCPU-tháng, tối đa 5 GB disk). | `https://www.digitalocean.com/pricing/droplets` và `https://railway.com/pricing` (đọc 2026-12-12) |

---

## 3. Phân tích & Bảng so sánh các phương án

### 3.1. Bảng tổng hợp so sánh các phương án (Tỷ giá giả định: 1 USD = 26.000 VND)

*(Chi phí ước tính dưới đây đã tính **tổng cộng cả DB + Firebase Hosting + toàn bộ Google Cloud** sau khi dọn version thừa của Secret Manager & Artifact Registry về mức nền ~0,40 – 0,90 USD/tháng).*

| Phương án | Tổng chi phí/tháng (USD & VND) | Đạt trần ≤ 300.000 đ? | Tránh DB tự pause? | Độ trễ khởi động lạnh (Cold start) | Công sức chuyển | Rủi ro mất dữ liệu | Đụng dữ liệu cá nhân khách? |
|---|---|---|---|---|---|---|---|
| **A. Supabase Free + Cloud Run `min-instances=0` + Scheduler gọi API chạm DB mỗi 10–15 phút** | **0,40 – 1,00 USD** (~**10.400 – 26.000 đ**) | **Đạt** (dư > 90% ngân sách) | **Có** (có SQL thật mỗi 10–15 phút, không bao giờ chạm ngưỡng 7 ngày) | Đa số ấm (~50–150 ms); đôi lúc Google thu hồi container thì khách đầu chờ **~2–5 giây** | **Rất thấp** (~1–2 giờ) | Thấp nếu duy trì `pg_dump` hằng đêm lên GCS (Supabase Free không tự backup; trần 500 MB) | **Không** (giữ nguyên project `fissh1`) |
| **B. Như A nhưng `min-instances=1` cho `cangca-api` live (1 vCPU, 512 MiB tại Singapore)** | **14,20 – 14,80 USD** (~**369.200 – 384.800 đ**) | **KHÔNG ĐẠT** (riêng idle 1 instance đã 13,80 USD ≈ 358.800 đ) | **Có** (nhờ kèm ping DB; riêng `min-instances=1` không tự chống pause DB) | **0 ms** trên `cangca-api` (luôn ấm ~40–120 ms) | **Rất thấp** (~30 phút) | Như A (cần `pg_dump` hằng đêm, trần 500 MB) | **Không** |
| **B-nhỏ *(biến thể)*. Như B nhưng hạ `cangca-api` xuống `0,5 vCPU`, 512 MiB** | **9,60 – 10,20 USD** (~**249.600 – 265.200 đ**) | **Sát trần** (dễ lố khi thêm secret/traffic) | **Có** (nhờ kèm ping DB) | **0 ms** khởi động lạnh, nhưng xử lý ảnh WebP / xuất nhập Excel chậm hơn 2 lần | **Thấp** (~1 giờ + đo tải) | Như A | **Không** |
| **C1. Chuyển DB sang Neon Free (AWS Singapore, scale-to-zero sau 5 phút)** | **0,40 – 0,90 USD** (~**10.400 – 23.400 đ**) | **Đạt** | **Không phù hợp**: nếu ping 10–15 phút sẽ cháy hết 100 CU-giờ vào ngày thứ 17; không ping thì ngủ mỗi 5 phút | **Chậm (3–7 giây)** sau mỗi 5 phút vắng khách (Cloud Run 2–5s + Neon thức dậy 0,5–2s) | **Trung bình** (~1 ngày + bật `conn_health_checks`) | Trung bình: cửa sổ khôi phục chỉ 6 giờ, 1 snapshot tay; hết 100 CU-giờ là treo DB tới cuối tháng | **CÓ** (chuyển sang nhà cung cấp mới ở nước ngoài — cần Duy duyệt) |
| **C2. Chuyển DB sang Cloud SQL `db-f1-micro` (Singapore)** | **16,65 – 20,00 USD** (~**432.900 – 520.000 đ**) | **KHÔNG ĐẠT** | **Có** (chạy 24/7) | API vẫn theo Cloud Run; DB luôn thức (nhưng RAM DB chỉ 0,6 GiB dễ nghẽn) | **Trung bình** (~1 ngày) | Thấp (có automated backup tính phí riêng) | **CÓ** (chuyển hạ tầng lưu trữ dữ liệu khách — cần Duy duyệt) |
| **C3. Chuyển DB sang Aiven Postgres (`$5` Developer hoặc `$12` Hobbyist)** | Developer: **5,40 – 5,90 USD** (~**140.400 – 153.400 đ**) · Hobbyist: **12,40 – 12,90 USD** (~**322.400 – 335.400 đ**) | Developer **Đạt**, Hobbyist **Vượt trần** | **Có** (gói trả phí không tự tắt; gói Free 0 USD vẫn tự tắt) | Gói $5 **không cho chọn vùng Singapore** → nếu rơi vào Mỹ/Âu mỗi câu SQL chậm thêm 150–250 ms (~1s/trang)! | **Trung bình** (~1 ngày) | Trung bình ở gói $5 (chỉ có 1 bản backup thảm hoạ, không PITR) | **CÓ** (bên thứ ba mới ở nước ngoài — cần Duy duyệt) |
| **C4. CockroachDB hoặc Xata** | CockroachDB: **> 42 USD** (~**> 1.092.000 đ**) sau 30 ngày thử · Xata: **đã rút bảng giá** | **KHÔNG KHẢ THI** | — | — | **Rất cao** (CockroachDB lệch engine ORM & khoá dòng `FOR UPDATE`) | Cao nếu lệch hành vi khoá giao dịch FEFO | **CÓ** |
| **D. Nâng cấp Supabase Pro (25 USD/tháng, đối chiếu)** | **25,40 – 25,90 USD** (~**660.400 – 673.400 đ**) | **KHÔNG ĐẠT** (gấp ~2,2 lần ngân sách) | **Có** (cam kết không bao giờ pause) | DB 0 ms; API vẫn cần ping hoặc CDN nếu `min-instances=0` | **Bằng 0** (bấm nâng gói trên Dashboard) | **Rất thấp** (có daily backup 7 ngày + 8 GB ổ đĩa) | **Không** (vẫn trên project `fissh1`) |
| **E. Chỉ Cache danh mục & bài viết trên CDN Firebase Hosting (không kèm ping DB)** | **0,40 – 0,90 USD** (~**10.400 – 23.400 đ**) | **Đạt** | **KHÔNG** (CDN gánh hết lượt đọc làm DB càng vắng truy vấn → tuần vắng đơn càng dễ bị Supabase pause 7 ngày!) | **Lướt Shop: ~15–50 ms** (từ CDN, không chờ container); **Đặt đơn**: vẫn chờ 2–5s nếu container ngủ | **Thấp** (~2–4 giờ sửa `firebase.json` + header `Cache-Control`) | Như A | **Không** (chỉ cache dữ liệu công khai `AllowAny`, không PII, không giá vốn) |
| **F1 *(KHUYẾN NGHỊ)*. Kết hợp A + E + Gộp lệnh định kỳ vào API nội bộ + Dọn GCP + Backup nén lên GCS** | **0,40 – 1,20 USD** (~**10.400 – 31.200 đ**) *(0,40 USD nếu gộp secret; ~0,95 USD nếu giữ nguyên 20 secret)* | **ĐẠT XUẤT SẮC** (chỉ tốn 3,5% – 10% ngân sách) | **Có 100%** (truy vấn SQL thật mỗi 10–15 phút trên `fissh1`) | **Lướt Shop: ~15–50 ms** từ CDN; **Đặt đơn / ERP: ~50–150 ms** nhờ container được giữ ấm mỗi 10–15 phút | **Thấp** (~3–4 giờ code + cấu hình, không chuyển DB) | **Thấp** (có `pg_dump` nén `.sql.gz` hằng đêm lưu trên GCS + giữ nguyên dữ liệu gốc) | **Không** (0 chuyển dịch dữ liệu khách) |
| **F2 *(Dự phòng khi DB > 500 MB)*. Đưa API + Adapter + Postgres lên 1 VPS Singapore (DigitalOcean 6 USD/tháng), giữ Firebase Hosting** | **6,10 – 6,50 USD** (~**158.600 – 169.000 đ**) | **Đạt** (~55% ngân sách) | **Có** (máy ảo chạy 24/7, ổ SSD 25 GB) | **0 ms** (cả API, Adapter và Postgres luôn chạy trong RAM trên cùng 1 máy tại Singapore) | **Cao** (~1–2 ngày dựng Docker Compose, Caddy SSL, cron, tự vá OS) | Trung bình (1 máy đơn lẻ — bắt buộc đẩy `pg_dump` hằng đêm ra ngoài sang GCS) | **CÓ** (chuyển DB khách sang DigitalOcean — cần thử staging + Duy duyệt) |

---

### 3.2. Ba phát hiện kỹ thuật quan trọng từ mã nguồn Cá Về ảnh hưởng trực tiếp tới lựa chọn

1. **Cả `postgres` (production) và `cangca_staging` đang nằm chung trên 1 project Supabase `fissh1`** (`doc/ops/moi-truong.md:33`):
   - *Mặt lợi*: Supabase xét tạm dừng (pause) ở cấp **Project** (`fissh1`). Mọi truy vấn SQL định kỳ vào `fissh1` giữ cho toàn bộ project không bị pause.
   - *Mặt cần canh chừng*: Cả hai môi trường đang **chia chung hạn mức 500 MB** của gói Free. Ngoài ra, `backend/config/settings.py:215-221` đang dùng `DatabaseCache` (bảng `django_cache` trong Postgres, `MAX_ENTRIES: 100000`) để đếm throttle. Hiện tại, mỗi lượt khách đọc `/api/public/site-info/` hay `/api/public/content/*` đi qua `PublicContentThrottle` đều phát sinh **ghi/cập nhật dòng trong bảng `django_cache`**! Khi bật **Cache CDN Firebase Hosting (Phương án E/F1)**, ~95% lượt đọc công khai được trả ngay tại CDN, không chạm vào Django và không làm phình bảng `django_cache` hay WAL của Postgres.
   - *Đường nới dung lượng 0 đồng*: Supabase Free cho phép **2 active projects/organization** (`https://supabase.com/pricing`). Nếu `fissh1` tăng gần 350–400 MB, có thể tách riêng `cangca_staging` (chỉ chứa dữ liệu giả) sang project Free thứ 2 để nhường trọn 500 MB của `fissh1` cho `postgres` thật mà không đụng dữ liệu khách.

2. **Tại sao `ShopCatalogView` hiện chưa được CDN lẫn trình duyệt lưu đệm**:
   - Trong `backend/apps/catalog/items/shop_api.py:59-102`, hai API công khai được gọi nhiều nhất là `/api/shop/catalog/` và `/api/shop/catalog/<item_code>/` **chưa gắn header `Cache-Control`**.
   - Trong `frontend/firebase.json:18`, Shop đang gọi chéo miền (`connect-src`) thẳng tới `cangca-api-*.run.app` thay vì đi qua `rewrites` của Firebase Hosting, nên bỏ lỡ hoàn toàn mạng CDN toàn cầu miễn phí sẵn có của Firebase Hosting (`https://firebase.google.com/docs/hosting/manage-cache`, đọc 2026-12-12).
   - Lưu đệm `/api/shop/catalog/` trong 1–5 phút (`max-age=60, s-maxage=180..300`) **hoàn toàn không vi phạm nghiệp vụ giữ chỗ FEFO** (BR-BH-05/06): API công khai chỉ trả `stock_level` 3 mức (*Còn hàng / Sắp hết / Hết*), còn lúc khách bấm **Đặt hàng** (`POST /api/shop/orders/`) request không qua cache mà khoá dòng lô trực tiếp trong giao dịch Postgres.

3. **Rủi ro `conn_max_age=600` nếu chuyển sang DB có scale-to-zero (như Neon)**:
   - `backend/config/settings.py:111` đang đặt `dj_database_url.parse(_db_url, conn_max_age=600)` nhưng chưa đặt `conn_health_checks=True`. Với Supabase (Postgres chạy liên tục), giữ kết nối 10 phút giúp giảm độ trễ bắt tay SSL mỗi request. Nhưng với DB ngủ sau 5 phút như Neon, máy chủ DB ngắt kết nối ngầm khiến worker Gunicorn cầm socket chết và dễ ném lỗi 500 ở request đầu tiên nếu không bật `conn_health_checks=True`. Giữ Supabase tránh luôn rủi ro này.

---

## 4. Các khoản đang tốn trong Google Cloud & Lệnh/chính sách dọn an toàn

> ⚠️ **TUÂN THỦ LUẬT WORKER**: Toàn bộ lệnh `gcloud` và file chính sách dưới đây **CHỈ VIẾT RA ĐỂ ANH DUY / ĐIỀU PHỐI VIÊN XEM XÉT VÀ CHẠY**, tuyệt đối chưa thực thi trên hạ tầng thật trong lượt nghiên cứu này.

### 4.1. Secret Manager (~20 secret — khoản tốn tiền mặt lớn nhất hiện nay)
- **Đánh giá chi phí**:
  - Mức miễn phí: **6 active secret versions/tháng** trên toàn billing account; vượt mốc tính **0,06 USD/version/tháng** (`https://cloud.google.com/secret-manager/pricing`, đọc 2026-12-12).
  - Nếu 20 secret hiện mỗi cái chỉ có 1 version đang bật: `(20 - 6) × 0,06 = 0,84 USD/tháng (~21.800 đ)`.
  - **Cạm bẫy thường gặp**: Mỗi lần cập nhật giá trị secret (ví dụ đổi URL DB, xoay token, cập nhật cấu hình SePay), Google tạo thêm `version 2, 3...` và giữ nguyên `version 1` ở trạng thái `Enabled` (hoặc `Disabled`). **Cả `Enabled` lẫn `Disabled` đều bị tính 0,06 USD/tháng!** Nếu trung bình mỗi secret có 2–3 version cũ chưa `destroy`, hoá đơn Secret Manager tăng gấp đôi/gấp ba lên **2,04 – 3,24 USD/tháng (~53.000 – 84.000 đ/tháng)**.
- **Cắt gì mà vẫn giữ được rollback?**
  1. **Mức 1 (Khuyến nghị làm ngay — rủi ro bằng 0)**:
     - Kiểm tra xem các revision Cloud Run hiện tại + revision rollback ngay trước đó đang tham chiếu `:latest` hay ghim số version cụ thể (`:1`, `:2`). Theo `doc/ops/moi-truong.md:137`, dự án gắn secret theo mẫu `:latest`.
     - **Xoá hẳn (`destroy`) mọi version cũ không còn dùng**, mỗi secret chỉ giữ đúng **1 active version mới nhất**; đồng thời xoá các secret mồ côi thời Cloud SQL cũ (`cangca-loc-db` đã xoá ngày 27/09/2026) nếu không còn service hay job nào tham chiếu.
     - Đưa mọi cấu hình **không phải bí mật** (ví dụ URL công khai, tên hiển thị, cờ bật/tắt) sang biến môi trường thường của Cloud Run (`--update-env-vars`, hoàn toàn **0 USD**).
  2. **Mức 2 (Tuỳ chọn nếu muốn ép Secret Manager về đúng 0 USD/tháng)**:
     - Gộp các secret lẻ theo từng môi trường thành 2 secret JSON (1 cho staging, 1 cho production — cộng thêm 1–2 secret dùng riêng cho adapter = tổng ≤ 6 active versions → **0 USD/tháng**). Tuy nhiên việc này đòi hỏi sửa nhẹ đoạn đọc env ở `settings.py` và `adapter/app/main.py`; trong khi giữ ~16–20 secret (mỗi secret đúng 1 active version) chỉ tốn **~0,60 – 0,84 USD/tháng (~15.600 – 21.800 đ/tháng)** mà tách quyền Service Account rõ ràng hơn. **Khuyến nghị chỉ làm Mức 1**.
- **Lệnh kiểm tra & dọn an toàn (chỉ viết ra, không chạy)**:
  ```bash
  PROJECT=keolai-63ec1
  REGION=asia-southeast1

  # 1. Kiểm tra chính xác các secret và số version nào đang được gắn thật trên mọi Service & Job
  for SVC in $(gcloud run services list --project="$PROJECT" --region="$REGION" --format="value(metadata.name)"); do
    echo "=== Service: $SVC ==="
    gcloud run services describe "$SVC" --project="$PROJECT" --region="$REGION" \
      --format="yaml(spec.template.spec.containers[0].env)"
  done

  for JOB in $(gcloud run jobs list --project="$PROJECT" --region="$REGION" --format="value(metadata.name)"); do
    echo "=== Job: $JOB ==="
    gcloud run jobs describe "$JOB" --project="$PROJECT" --region="$REGION" \
      --format="yaml(spec.template.template.spec.containers[0].env)"
  done

  # 2. Đếm tổng số active versions (Enabled + Disabled) trên toàn project để thấy ngay số đang bị tính tiền
  for SEC in $(gcloud secrets list --project="$PROJECT" --format="value(name)"); do
    ACTIVE_VERS=$(gcloud secrets versions list "$SEC" --project="$PROJECT" \
      --filter="state:ENABLED OR state:DISABLED" --format="value(name)" | tr '\n' ' ')
    echo "$SEC -> active versions: $ACTIVE_VERS"
  done

  # 3. Sau khi xác nhận service chỉ dùng bản mới nhất (latest) và không có revision rollback ghim version cũ:
  # Huỷ (destroy) từng version cũ cụ thể (KHÔNG chạy vòng lặp mù; chỉ định rõ SECRET và VERSION_OLD)
  # gcloud secrets versions destroy <VERSION_OLD> --secret=<SECRET_NAME> --project="$PROJECT"
  ```

---

### 4.2. Artifact Registry (~1,65 GB, image `v1..v31` — đưa về dưới 0,5 GiB miễn phí = 0 USD)
- **Đánh giá chi phí & Rủi ro rollback cực quan trọng**:
  - Miễn phí **0,5 GiB/tháng**; phần vượt (~1,15 GiB) đang tốn ~**0,12 USD/tháng (~3.100 đ)** và phình dần theo mỗi lô deploy (`https://cloud.google.com/artifact-registry/pricing`, đọc 2026-12-12).
  - **CẢNH BÁO GIỮ ROLLBACK TỪ NHẬT KÝ DEPLOY (`doc/ops/moi-truong.md:272-280`)**:
    - Staging hiện đã lên tới `api:v31` (rollback staging: `v30`, `v29`).
    - Trong khi **Production** lần gần nhất lên ngày 15/11 đang ở **`api:v28`** (rollback production: **`api:v25`**), và các Cloud Run Job production (`cangca-ttl`, `cangca-batch-status`) từng ghi chú còn ở **`api:v25`**!
    - Nếu chỉ đặt chính sách *"Giữ 5 bản mới nhất (`v27..v31`) và xoá bản cũ hơn 30 ngày"*, Artifact Registry sẽ **xoá mất `api:v25`** (và sau khi staging lên `v33` sẽ **xoá luôn `api:v28` đang chạy trên production**)! Khi đó nếu Cloud Run thu hồi container hoặc chạy Job sẽ lỗi không kéo được image và mất đường rollback production!
  - **Giải pháp chuẩn**: Trước khi bật xoá tự động, gắn thêm tag bảo vệ có tiền tố `prod-` (ví dụ `prod-current`, `prod-rollback`) vào đúng image đang chạy trên `cangca-api`, `cangca-adapter` và các Cloud Run Job production; sau đó dùng Cleanup Policy của Artifact Registry với **3 quy tắc kết hợp**: (1) Luôn giữ mọi image có tiền tố tag `prod-`; (2) Luôn giữ 4 phiên bản gần nhất của từng package (`api`, `adapter`) cho staging + rollback staging; (3) Xoá các bản untagged sau 7 ngày và các bản tagged cũ ngoài danh sách giữ sau 14 ngày. Tổng dung lượng giữ lại (khoảng 5–6 bản chia sẻ chung base layer `python:3.12-slim`) sẽ chỉ còn **~0,30 – 0,45 GiB** → **0 USD/tháng**!
- **File chính sách `ar-cleanup-policy.json` và lệnh áp dụng (theo chuẩn `https://cloud.google.com/artifact-registry/docs/repositories/cleanup-policy`, đọc 2026-12-12 — chỉ viết ra, không chạy)**:
  ```json
  [
    {
      "name": "keep-production-pinned",
      "action": { "type": "Keep" },
      "condition": {
        "tagState": "tagged",
        "tagPrefixes": ["prod-"]
      }
    },
    {
      "name": "keep-recent-staging-versions",
      "action": { "type": "Keep" },
      "mostRecentVersions": {
        "keepCount": 4
      }
    },
    {
      "name": "delete-untagged-after-7d",
      "action": { "type": "Delete" },
      "condition": {
        "tagState": "untagged",
        "olderThan": "7d"
      }
    },
    {
      "name": "delete-old-tagged-after-14d",
      "action": { "type": "Delete" },
      "condition": {
        "tagState": "tagged",
        "olderThan": "14d"
      }
    }
  ]
  ```
  ```bash
  PROJECT=keolai-63ec1
  LOCATION=asia-southeast1
  REPO=<TEN_ARTIFACT_REPO>   # kiểm tên repo bằng: gcloud artifacts repositories list --project=$PROJECT

  # Bước 1: Kiểm tra mọi image digest/tag đang gắn trên toàn bộ Services & Jobs trước khi dọn
  gcloud run services list --project="$PROJECT" --region="$LOCATION" \
    --format="table(metadata.name,spec.template.spec.containers[0].image)"
  gcloud run jobs list --project="$PROJECT" --region="$LOCATION" \
    --format="table(metadata.name,spec.template.template.spec.containers[0].image)"

  # Bước 2: Gắn thêm tag prod-current và prod-rollback cho bản đang chạy prod & bản rollback prod
  # (Ví dụ theo moi-truong.md là api:v28, api:v25 và adapter hiện hành — kiểm lại từ Bước 1 trước khi gắn)
  gcloud artifacts docker tags add \
    "$LOCATION-docker.pkg.dev/$PROJECT/$REPO/api:v28" \
    "$LOCATION-docker.pkg.dev/$PROJECT/$REPO/api:prod-current"
  gcloud artifacts docker tags add \
    "$LOCATION-docker.pkg.dev/$PROJECT/$REPO/api:v25" \
    "$LOCATION-docker.pkg.dev/$PROJECT/$REPO/api:prod-rollback"

  # Bước 3: Luôn chạy thử ở chế độ --dry-run trước (không xoá thật, kiểm trên Audit Log sau ~1 ngày)
  gcloud artifacts repositories set-cleanup-policies "$REPO" \
    --project="$PROJECT" \
    --location="$LOCATION" \
    --policy=ar-cleanup-policy.json \
    --dry-run

  # Bước 4: Sau khi kiểm Audit Log thấy giữ đúng prod-current, prod-rollback và 4 bản mới nhất (v28..v31),
  # mới áp dụng xoá thật bằng cờ --no-dry-run:
  gcloud artifacts repositories set-cleanup-policies "$REPO" \
    --project="$PROJECT" \
    --location="$LOCATION" \
    --policy=ar-cleanup-policy.json \
    --no-dry-run
  ```

---

### 4.3. Cloud Scheduler (3 job) & Tối ưu giây tính tiền Cloud Run Jobs
- **Đánh giá chi phí**:
  - Project hiện có đúng **3 job** (`cangca-batch-status-trigger` 00:05, `cangca-ttl-trigger` mỗi 15 phút, `cangca-db-backup-nightly` 02:00) → vừa khít **3 job miễn phí/billing account/tháng** (`https://cloud.google.com/scheduler/pricing`, đọc 2026-12-12).
  - Lưu ý: Tạm dừng (`pause`) một job trên Cloud Scheduler **không làm giảm số lượng job tính tiền** vì Google đếm cả job đang `PAUSED`.
- **Chỗ cần tối ưu thật sự**:
  - **Không tạo thêm job thứ 4** để giữ ấm API/DB (tránh vượt ngưỡng 3 job miễn phí).
  - Đổi đích gọi của `cangca-ttl-trigger` (mỗi 10 hoặc 15 phút) từ **Cloud Run Job `cangca-ttl`** (bị tính tròn tối thiểu **60 giây/lần chạy** → ~172.800 vCPU-giây/tháng) sang **gọi HTTP POST vào endpoint nội bộ trên Cloud Run Service `cangca-api`** (chỉ tính tiền theo mili-giây thực chạy ~0,2 giây/lần → ~600–900 vCPU-giây/tháng, giảm gần **200 lần** tài nguyên tính tiền, đồng thời giữ ấm `cangca-api` và giữ thức DB `fissh1`!).
  - Với 2 job chạy 1 lần/ngày (`cangca-batch-status-trigger` 00:05 và `cangca-db-backup-nightly` 02:00): mỗi tháng chỉ chạy 30 lần × ~60 giây = **1.800 vCPU-giây/tháng** (< 1% hạn mức miễn phí 200.000 vCPU-giây của Cloud Run Jobs tại Singapore), hoàn toàn giữ nguyên dưới dạng Cloud Run Job rất an toàn.

---

### 4.4. Các bucket Cloud Storage (`cangca-item-images-keolai*` và `cangca-db-backups-keolai`)
- **Đánh giá chi phí & Luật nghiệp vụ**:
  - Vùng `asia-southeast1` không có 5 GB miễn phí như vùng Mỹ, tính **0,020 USD/GiB-tháng** Standard (`https://cloud.google.com/storage/pricing`, đọc 2026-12-12). Với vài trăm MB ảnh + bản sao lưu nén, chi phí lưu trữ chỉ **~0,01 – 0,03 USD/tháng (< 1.000 đ)**.
  - **CẤM xoá nhầm ảnh mặt hàng (`BR-DM-14`)**: Không đặt Lifecycle tự xoá file theo tuổi trên bucket ảnh production `cangca-item-images-keolai` (vì sẽ làm gãy ảnh món/bài viết cũ đang bán). Trên 2 bucket ảnh chỉ nên đặt quy tắc dọn các phiên tải lên đa phần bị đứt gãy giữa chừng (`AbortIncompleteMultipartUpload` sau 7 ngày) và giữ header `Cache-Control: public, max-age=31536000, immutable` (code upload đã hỗ trợ theo `doc/ops/moi-truong.md:188`) để trình duyệt không tải lại ảnh tốn băng thông egress.
  - **Với bucket sao lưu `gs://cangca-db-backups-keolai`**:
    - Phải giữ nguyên thư mục lịch sử `export/` (chứa bản xuất gốc lúc chuyển DB ngày 27/09/2026 — `doc/ops/moi-truong.md:217`).
    - Các bản sao lưu hằng đêm ghi vào tiền tố `nightly/` (nén `.sql.gz`): gắn Lifecycle chuyển các bản trong `nightly/` sang **Archive storage** (`0,0015 USD/GiB-tháng`, rẻ hơn 13 lần) sau 30 ngày và xoá bản ngày lẻ sau 365 ngày (hoặc giữ bản ngày mùng 1 hằng tháng ở tiền tố `monthly/` để đáp ứng nghĩa vụ lưu trữ hợp đồng 1–3 năm và chứng từ kế toán 10 năm tại mục 4 `doc/ops/go-live-phap-ly.md:38`).
- **File chính sách `backup-lifecycle.json` và lệnh áp dụng cho bucket backup (chỉ viết ra, không chạy)**:
  ```json
  {
    "rule": [
      {
        "action": { "type": "AbortIncompleteMultipartUpload" },
        "condition": { "age": 7 }
      },
      {
        "action": { "type": "SetStorageClass", "storageClass": "ARCHIVE" },
        "condition": {
          "age": 30,
          "matchesPrefix": ["nightly/"]
        }
      },
      {
        "action": { "type": "Delete" },
        "condition": {
          "age": 365,
          "matchesPrefix": ["nightly/"]
        }
      }
    ]
  }
  ```
  ```bash
  # Kiểm tra cấu hình lifecycle hiện có trước khi cập nhật
  gcloud storage buckets describe gs://cangca-db-backups-keolai \
    --project=keolai-63ec1 --format="json(lifecycle_config)"

  # Áp dụng lifecycle chỉ tác động tiền tố nightly/, bảo toàn tuyệt đối thư mục export/ và monthly/
  gcloud storage buckets update gs://cangca-db-backups-keolai \
    --project=keolai-63ec1 \
    --lifecycle-file=backup-lifecycle.json
  ```

---

## 5. Khuyến nghị phương án triển khai, Thứ tự thực hiện & Kế hoạch Rollback

### 5.1. Phương án khuyến nghị: **Phương án F1** (= A + E + Gộp lệnh định kỳ vào API nội bộ + Dọn GCP + Chuẩn hoá backup nén)

**5 lý do chọn Phương án F1 làm phương án chính thức:**
1. **Chi phí cực thấp và ổn định**: Tổng cộng cả Supabase + Firebase + Google Cloud chỉ tốn **~0,40 – 1,20 USD/tháng (~10.400 – 31.200 đ/tháng)**, thấp hơn **gần 10 lần** trần 300.000 đ/tháng của anh Duy, để lại biên an toàn rất rộng ngay cả khi lưu lượng khách tăng gấp 20–50 lần hiện tại.
2. **Triệt tiêu nguy cơ tự tạm dừng (pause) của Supabase Free**: Truy vấn SQL thật chạy tự động mỗi 10–15 phút trên `fissh1` (96–144 lần/ngày), không bao giờ rơi vào ngưỡng 7 ngày không hoạt động, kể cả những tuần vựa nghỉ biển không nhập lô mới.
3. **Web mở nhanh tức thì cho khách mua cá**: Nhờ Firebase Hosting CDN lưu đệm danh mục món, bài Góc bếp, trang chính sách và danh mục đơn vị hành chính (`s-maxage=180..600s` + `stale-while-revalidate`), khách vào Shop nhận trang và danh sách hàng từ nút biên CDN trong **~15–50 ms** (nhanh hơn cả `min-instances=1` gọi thẳng về Singapore!), trong khi container `cangca-api` cũng luôn được giữ ấm mỗi 10–15 phút cho bước bấm **Đặt hàng**.
4. **Không chạm vào dữ liệu cá nhân khách, không đổi DB, không phát sinh nghĩa vụ pháp lý mới**: Giữ nguyên Postgres trên `fissh1`, không phải di chuyển dữ liệu tên/SĐT/địa chỉ khách sang bên thứ ba mới (bất biến 9 `AGENTS.md`), không làm xáo trộn test đua FEFO/voucher trên PostgreSQL 16.
5. **Thay đổi nhỏ, dễ kiểm chứng, dễ quay lại trong vài phút**: Toàn bộ thay đổi chỉ nằm ở cấu hình hạ tầng dọn dẹp, 1 endpoint nội bộ mỏng gọi hàm service có sẵn, vài dòng header `Cache-Control` cho GET công khai và `rewrites` trong `firebase.json`.

---

### 5.2. Các bước thực hiện theo thứ tự (luôn qua Staging trước, Duy duyệt mới lên Production)

1. **Bước 1 — Xác nhận thông số nền & Dọn GCP không ảnh hưởng runtime (chờ Duy duyệt lệnh)**:
   - Kiểm tra gói, vùng và dung lượng hiện tại của Supabase `fissh1` (xem câu hỏi 🔴 mục 6).
   - Kiểm tra và đảm bảo job `cangca-db-backup-nightly` chạy `pg_dump` nén `.sql.gz` thành công vào `gs://cangca-db-backups-keolai/nightly/` (và mỗi ngày mùng 1 chép 1 bản vào `monthly/`), áp `backup-lifecycle.json`.
   - Rà 20 secret trên Secret Manager, `destroy` các version cũ không còn gắn với service/job nào.
   - Gắn tag `prod-current` / `prod-rollback` trên Artifact Registry, chạy `set-cleanup-policies --dry-run` 1 ngày, kiểm Audit Log rồi bật `--no-dry-run`.
2. **Bước 2 — Mở endpoint nội bộ chạy việc định kỳ & gắn `Cache-Control` công khai (lô code nhỏ BE + FE trên Staging)**:
   - **Backend**:
     - Tạo endpoint nội bộ `POST /api/internal/jobs/periodic-tick/` bảo vệ bằng `INTERNAL_SERVICE_TOKEN` (cơ chế giống hệt `/api/internal/payments/sepay-ipn/` — không khoá hoặc sai khoá trả `401/403`, không ghi dữ liệu khách ra log). Endpoint này gọi `cancel_expired_orders` (idempotent sẵn có) và trả `{"ok": true}` sau khi chạm Postgres.
     - Trên `ShopCatalogView` và `ShopItemDetailView` (`backend/apps/catalog/items/shop_api.py`): gắn `Cache-Control: public, max-age=60, s-maxage=180, stale-while-revalidate=600` cho phản hồi `200` (và đảm bảo không sinh cookie phiên). Trên `AdministrativeUnitListView`: gắn `Cache-Control: public, max-age=3600, s-maxage=86400`.
   - **Frontend (`frontend/firebase.staging.json` và `frontend/firebase.json`)**:
     - Thêm `rewrites` cho `/api/shop/catalog/**`, `/api/public/**` và `/api/shop/administrative-units/**` trỏ về Cloud Run `cangca-api-staging` (ở staging) và `cangca-api` (ở production), `region: "asia-southeast1"`.
     - Chỉ các GET công khai này dùng đường dẫn tương đối `/api/...` qua cùng domain Firebase Hosting để hưởng CDN; mọi API có xác thực hoặc ghi đơn (`POST /api/shop/orders/`, `lookup`, `checkout`, `vouchers/check`, `address-search` và toàn bộ ERP) giữ nguyên không cache.
3. **Bước 3 — Kiểm chứng trên Staging**:
   - Deploy lên `cangca-api-staging` và `cangca-loc-staging.web.app`.
   - Kiểm bằng `curl -sI` hai lần liên tiếp vào `https://cangca-loc-staging.web.app/api/shop/catalog/`: lần 2 phải thấy `x-cache: HIT` từ Fastly/Firebase CDN, phản hồi < 50 ms, không có `Set-Cookie`, không lộ `sellable_qty`/giá vốn (bất biến 1).
   - Chạy bộ e2e Playwright Shop + đặt đơn thử để chắc chắn luồng tạo đơn, kiểm mã giảm giá và thanh toán sandbox hoạt động nguyên vẹn.
   - Kích thử endpoint `POST /api/internal/jobs/periodic-tick/` trên staging (có khoá đúng → 200 + đơn quá TTL tự huỷ; sai khoá → 401).
4. **Bước 4 — Lên Production (chỉ sau khi QA tổng đạt và anh Duy duyệt)**:
   - Deploy cùng bản image lên `cangca-api` và deploy `cangca-loc.web.app`.
   - Chuyển đích của Cloud Scheduler `cangca-ttl-trigger` (chạy `*/10 * * * *` hoặc `*/15 * * * *`) sang gọi HTTP POST `https://cangca-api-675411800433.asia-southeast1.run.app/api/internal/jobs/periodic-tick/` kèm header `X-Internal-Token` (hoặc giữ song song 24 giờ đầu rồi tắt Cloud Run Job `cangca-ttl`).

---

### 5.3. Cách quay lại (Rollback) nếu có bất kỳ trục trặc nào

| Hạng mục thay đổi | Dấu hiệu lỗi cần quay lại | Thao tác quay lại an toàn & Thời gian khôi phục |
|---|---|---|
| **Cache CDN Firebase Hosting (`rewrites`)** | Giá hoặc trạng thái món cập nhật chậm hơn mong muốn, hoặc lỗi đường dẫn trên Shop | Build lại Shop với `NEXT_PUBLIC_API_BASE` trỏ thẳng URL `cangca-api-*.run.app` như cũ + `firebase deploy --only hosting` (hoặc bấm **Rollback** 1 cú nhấp về bản release trước ngay trên Firebase Hosting Console — tự xoá sạch CDN cache ngay lập tức). **Thời gian: < 2 phút**. |
| **Lịch gọi định kỳ vào API (`cangca-ttl-trigger`)** | Endpoint nội bộ trả lỗi 4xx/5xx trên log Cloud Scheduler | Giữ nguyên định nghĩa Cloud Run Job `cangca-ttl` cũ không xoá; chỉ cần đổi lại target của `cangca-ttl-trigger` về Cloud Run Job `cangca-ttl` như cũ. **Thời gian: < 2 phút**. |
| **Backend revision mới** | Smoke test không đạt sau deploy | Chuyển 100% traffic của Cloud Run về revision trước đó (không có migration DB nào trong phương án F1 nên tương thích ngược tuyệt đối). **Thời gian: < 1 phút**. |
| **Dọn Artifact Registry / Secret Manager** | Thiếu image cũ hoặc khoá cũ khi rollback | Đã phòng ngừa trước bằng tag `prod-current` / `prod-rollback` và bước `--dry-run` 24 giờ, cũng như chỉ `destroy` các secret version không gắn với bất kỳ revision active/rollback nào. |

---

### 5.4. Quy trình dự phòng nếu sau này bắt buộc phải chuyển DB (khi `fissh1` vượt 500 MB — Phương án F2 hoặc nhà cung cấp mới)

> 🔒 **RÀNG BUỘC BẤT BIẾN 9 (`AGENTS.md`) & PHÁP LÝ (`doc/ops/go-live-phap-ly.md:41`)**:
> Database `postgres` trên production chứa **dữ liệu cá nhân của khách hàng** (`Customer`, `SalesOrder.phone`, `SalesOrder.delivery_address`, `DeliveryNote`, giao dịch thanh toán). Việc sao chép hoặc chuyển DB production sang bất kỳ nhà cung cấp bên thứ ba mới nào (như DigitalOcean, Neon, Aiven, Railway…) là hành vi **chuyển giao dữ liệu cá nhân cho bên xử lý mới ở nước ngoài**, **TUYỆT ĐỐI KHÔNG LÀM KHI CHƯA ĐƯỢC ANH DUY DUYỆT BẰNG VĂN BẢN/TIN NHẮN CHỐT**.

Nếu trong tương lai riêng DB `postgres` vượt hạn mức 500 MB (sau khi đã tách `cangca_staging` sang project Free thứ 2) và cần chuyển sang nhà cung cấp mới (ví dụ Phương án F2 — DigitalOcean Singapore 6 USD/tháng):

1. **Giai đoạn 1 — Thử nghiệm 100% trên Staging với dữ liệu giả (không cần đụng dữ liệu thật)**:
   - Tạo DB thử tại vùng Singapore, nạp schema bằng `manage.py migrate` và chỉ nạp **dữ liệu giả/mẫu của staging** (tuyệt đối không xuất dữ liệu `postgres` thật sang máy thử).
   - Trỏ `cangca-api-staging` sang DB thử trong ít nhất **7 ngày**, chạy toàn bộ kiểm thử backend tuần tự (> 4.180 test), kiểm thử đua giao dịch FEFO/voucher và bộ e2e Playwright Shop + ERP, đo độ trễ p95 và diễn tập khôi phục từ bản `pg_dump`.
2. **Giai đoạn 2 — Cổng pháp lý & Xin anh Duy duyệt trước khi chạm Production**:
   - Rà soát và cập nhật **Chính sách quyền riêng tư** (nếu chính sách có nêu tên/quốc gia đơn vị lưu trữ hạ tầng) và **Hồ sơ đánh giá tác động chuyển dữ liệu cá nhân ra nước ngoài** theo Điều 20 Luật Bảo vệ dữ liệu cá nhân 2025 và Nghị định 356/2025/NĐ-CP (`doc/ops/go-live-phap-ly.md:41`).
   - Trình anh Duy duyệt: tên nhà cung cấp, vùng máy chủ, chi phí hàng tháng, thời gian bảo trì chuyển đổi (dự kiến 10–15 phút đêm khuya).
3. **Giai đoạn 3 — Chuyển đổi có chốt chặn & Giữ nguyên DB cũ để Rollback**:
   - Bật chế độ tạm khoá nhận đơn mới trong cửa sổ bảo trì ngắn → chạy `pg_dump --format=custom` trực tiếp giữa máy chủ trong cloud (không tải dữ liệu khách về máy cá nhân, không commit/ghi log) → `pg_restore` sang DB mới → đối soát khớp 100% số dòng và tổng tiền các bảng chứng từ (`SalesOrder`, `SalesInvoice`, `PaymentTransaction`, `Refund`, `Batch`, `StockLedgerEntry`, `AuditLog`) → đổi secret `cangca-supabase-database-url` sang chuỗi kết nối mới → mở lại nhận đơn.
   - **Quy tắc Rollback DB**: **Không xoá project Supabase `fissh1` cũ trong tối thiểu 30 ngày** (chỉ tạm dừng ghi). Nếu phát sinh lỗi ở DB mới ngay sau khi cắt chuyển, chỉ cần xuất các đơn phát sinh mới (nếu có) và trỏ lại secret `DATABASE_URL` về `fissh1`.

---

## 6. Câu hỏi 🔴 chờ anh Duy chốt

Để đội dự án có thể bắt tay triển khai ngay lô tối ưu chi phí an toàn nhất, em nhờ anh Duy xác nhận giúp **5 câu hỏi 🔴** sau:

1. **🔴 Câu 1 — Gói cước, vùng và dung lượng hiện tại của Supabase `fissh1`**:
   Trên Supabase Dashboard (`project: nxfesdkckiqlplvxpyny`), `fissh1` hiện đang ở gói **Free (0 USD)** hay **Pro (25 USD)**, đặt ở vùng nào (có phải `ap-southeast-1` Singapore không), dung lượng `Database size` hiện chiếm bao nhiêu MB / 500 MB, và tổ chức (Organization) của anh trên Supabase hiện đang có **1 hay 2** project đang hoạt động?
2. **🔴 Câu 2 — Các project khác dùng chung Google Cloud Billing Account**:
   Tài khoản thanh toán (Billing Account) gắn với project `keolai-63ec1` có đang gắn chung với project GCP/Firebase nào khác của anh Duy không? *(Vì hạn mức miễn phí 3 job Cloud Scheduler, 6 version Secret Manager, 0,5 GiB Artifact Registry và Cloud Run đều tính gộp trên toàn Billing Account).*
3. **🔴 Câu 3 — Mức dọn 20 secret & Trạng thái thật của job sao lưu `cangca-db-backup-nightly`**:
   - Với Secret Manager: anh Duy đồng ý phương án **chỉ `destroy` các version cũ thừa và secret mồ côi** (giữ tách bạch ~16–20 secret theo môi trường, tốn ~15.600 – 21.800 đ/tháng, không phải sửa code đọc secret), hay muốn gộp thành 2 secret JSON theo môi trường để đưa về 0 đ?
   - Job `cangca-db-backup-nightly` (02:00) hiện đã ghi file sao lưu thành công hằng đêm vào `gs://cangca-db-backups-keolai` chưa (do trong `doc/ops/moi-truong.md:218` vẫn còn dòng ghi chú cũ *"Job pg_dump hằng đêm: còn nợ"*)?
4. **🔴 Câu 4 — Độ trễ hiển thị trạng thái tồn 3 mức ngoài danh mục khi bật Cache CDN (Phương án F1)**:
   Khi bật lưu đệm CDN trên Firebase Hosting cho `/api/shop/catalog/`, nhãn *Còn hàng / Sắp hết / Hết hàng* ngoài trang danh sách món có thể cập nhật chậm tối đa bằng thời gian cache CDN (nhưng lúc bấm **Đặt hàng** vẫn kiểm khoá FEFO thời gian thực, không bao giờ bán âm kho). Anh Duy chốt thời gian cache CDN cho danh mục là **60 giây**, **180 giây (khuyến nghị)** hay **300 giây**?
5. **🔴 Câu 5 — Duyệt lộ trình thực hiện Phương án F1**:
   Anh Duy có đồng ý chọn **Phương án F1** (giữ Supabase Free + Cloud Run `min-instances=0` + gộp lịch gọi 10–15 phút vào endpoint nội bộ `cangca-api` để vừa dọn đơn hết TTL vừa giữ ấm API/chống pause DB + bật Cache CDN Firebase Hosting + dọn Artifact Registry & Secret Manager) để đưa vào lô kỹ thuật làm trên **staging trước** không?
