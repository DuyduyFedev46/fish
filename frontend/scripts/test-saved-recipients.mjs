#!/usr/bin/env node
// Test hàm thuần cho features/checkout/savedRecipients.ts (RC-1-AC1…AC9, memo pháp lý 05-phap-ly.md mục 2).
// Dữ liệu cá nhân trong test 100% giả (bất biến 9).
//   node scripts/test-saved-recipients.mjs

import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";
import ts from "typescript";

const root = resolve(fileURLToPath(import.meta.url), "..", "..");

function transpile(relPath, extraCompilerOptions = {}) {
  return ts.transpileModule(readFileSync(`${root}/${relPath}`, "utf8"), {
    compilerOptions: {
      module: ts.ModuleKind.ESNext,
      target: ts.ScriptTarget.ES2020,
      ...extraCompilerOptions,
    },
  }).outputText;
}

function toDataUrl(jsSource) {
  return `data:text/javascript;base64,${Buffer.from(jsSource).toString("base64")}`;
}

const formRulesUrl = toDataUrl(transpile("features/checkout/formRules.ts"));
const savedRecipientsJs = transpile("features/checkout/savedRecipients.ts").replace(
  /["']\.\/formRules["']/g,
  `"${formRulesUrl}"`
);
const m = await import(toDataUrl(savedRecipientsJs));

let total = 0;
let failed = 0;

function eq(name, got, want) {
  total++;
  const g = JSON.stringify(got);
  const w = JSON.stringify(want);
  if (g !== w) {
    failed++;
    console.log(`SAI  ${name}: được ${g}, cần ${w}`);
  }
}

function createMemoryStorage(initial = {}) {
  const map = new Map(Object.entries(initial));
  return {
    map,
    getItem(k) {
      return map.has(k) ? map.get(k) : null;
    },
    setItem(k, v) {
      map.set(k, String(v));
    },
    removeItem(k) {
      map.delete(k);
    },
  };
}

// ---------------- 1. Hằng số hợp đồng & câu chữ pháp lý ----------------
eq("Khoá localStorage đúng tên tiếng Anh", m.SAVED_RECIPIENTS_STORAGE_KEY, "shop_saved_recipients_v1");
eq("Phiên bản cấu trúc version = 1", m.SAVED_RECIPIENTS_VERSION, 1);
eq("Giới hạn tối đa 3 người nhận", m.MAX_SAVED_RECIPIENTS, 3);
eq("Mặc định ô tick chưa chọn (BR-BH-17)", m.REMEMBER_RECIPIENT_DEFAULT, false);
eq("Có hằng consentVersion dạng chuỗi ngày", typeof m.REMEMBER_CONSENT_VERSION === "string" && m.REMEMBER_CONSENT_VERSION.length >= 10, true);
eq(
  "Câu nhãn ô tick đúng yêu cầu",
  m.REMEMBER_RECIPIENT_COPY.label,
  "Nhớ thông tin người nhận trên máy này cho lần đặt sau"
);
eq(
  "Dòng giải thích pháp lý nằm trong cùng hằng số",
  m.REMEMBER_RECIPIENT_COPY.hint,
  'Họ tên, số điện thoại, địa chỉ chỉ lưu trên trình duyệt này, Cá Về không nhận về. Bạn bỏ tick hoặc bấm "Xoá thông tin đã lưu" bất cứ lúc nào; không tick vẫn đặt hàng bình thường.'
);
eq("Câu banner điền sẵn", m.REMEMBER_RECIPIENT_COPY.prefilledBanner, "Đã điền thông tin lần trước");
eq("Nhãn nút xoá", m.REMEMBER_RECIPIENT_COPY.clearAction, "Xoá thông tin đã lưu");
eq("Câu Toast sau khi xoá", m.REMEMBER_RECIPIENT_COPY.clearedToast, "Đã xoá thông tin đã lưu trên máy này");

// ---------------- 2. Đọc/ghi chuẩn hoá, cập nhật trùng SĐT, giới hạn 3 người ----------------
const store = createMemoryStorage();
eq("Kho rỗng trả mảng rỗng", m.readSavedRecipients(store), []);

const t1 = "2026-12-20T08:00:00.000Z";
const t2 = "2026-12-20T08:10:00.000Z";
const t3 = "2026-12-20T08:20:00.000Z";
const t4 = "2026-12-20T08:30:00.000Z";
const t5 = "2026-12-20T08:40:00.000Z";

// Dữ liệu giả hoàn toàn (bất biến 9)
m.saveRecipient(
  {
    name: "  Lê Thị Mẫu  ",
    phone: "+84 900.000.001",
    scheme: "current",
    provinceCode: "68",
    districtCode: "999", // kiểu current phải tự về chuỗi rỗng
    wardCode: "22945",
    street: "  1   Đường   Thử  ",
  },
  { storage: store, now: t1 }
);

const afterOne = m.readSavedRecipients(store);
eq("Lưu người thứ nhất: chuẩn hoá tên, SĐT, districtCode rỗng ở current, gộp khoảng trắng số nhà", afterOne, [
  {
    name: "Lê Thị Mẫu",
    phone: "0900000001",
    scheme: "current",
    provinceCode: "68",
    districtCode: "",
    wardCode: "22945",
    street: "1 Đường Thử",
    savedAt: t1,
    consentVersion: m.REMEMBER_CONSENT_VERSION,
  },
]);

const rawStored = JSON.parse(store.getItem("shop_saved_recipients_v1"));
eq("Cấu trúc lưu có trường version = 1 và mảng recipients", Object.keys(rawStored).sort(), ["recipients", "version"]);
eq("version trong JSON là 1", rawStored.version, 1);
eq("Chỉ tạo đúng 1 khoá trong localStorage", Array.from(store.map.keys()), ["shop_saved_recipients_v1"]);

// Lưu người thứ 2 (kiểu legacy) và người thứ 3
m.saveRecipient(
  {
    name: "Trần Văn Giả",
    phone: "0900-000-002",
    scheme: "legacy",
    provinceCode: "60",
    districtCode: "593",
    wardCode: "22915",
    street: "2 Đường Mẫu",
  },
  { storage: store, now: t2 }
);
m.saveRecipient(
  {
    name: "Phạm Thị Thử",
    phone: "84900000003",
    scheme: "current",
    provinceCode: "68",
    districtCode: "",
    wardCode: "22945",
    street: "3 Đường Giả",
  },
  { storage: store, now: t3 }
);

eq(
  "Sau 3 người: người mới nhất đứng đầu (003 -> 002 -> 001)",
  m.readSavedRecipients(store).map((r) => r.phone),
  ["0900000003", "0900000002", "0900000001"]
);

// RC-1-AC5: cập nhật lại người 001 (sửa tên + địa chỉ) -> lên đầu, không sinh bản trùng, tổng vẫn 3
m.saveRecipient(
  {
    name: "Lê Thị Mẫu Mới",
    phone: "0900 000 001",
    scheme: "current",
    provinceCode: "68",
    districtCode: "",
    wardCode: "22945",
    street: "1B Đường Thử Mới",
  },
  { storage: store, now: t4 }
);
const afterUpdate = m.readSavedRecipients(store);
eq(
  "Cập nhật SĐT đã có: đưa lên đầu (001 -> 003 -> 002), giữ đúng 3 bản",
  afterUpdate.map((r) => [r.phone, r.name, r.street]),
  [
    ["0900000001", "Lê Thị Mẫu Mới", "1B Đường Thử Mới"],
    ["0900000003", "Phạm Thị Thử", "3 Đường Giả"],
    ["0900000002", "Trần Văn Giả", "2 Đường Mẫu"],
  ]
);

// RC-1-AC5: thêm người thứ 4 -> bỏ người dùng lâu nhất (002)
m.saveRecipient(
  {
    name: "Hoàng Văn Bốn",
    phone: "0900000004",
    scheme: "current",
    provinceCode: "68",
    districtCode: "",
    wardCode: "22945",
    street: "4 Đường Thử",
  },
  { storage: store, now: t5 }
);
eq(
  "Thêm người thứ 4: giữ tối đa 3, bỏ người dùng lâu nhất (002)",
  m.readSavedRecipients(store).map((r) => r.phone),
  ["0900000004", "0900000001", "0900000003"]
);

// ---------------- 3. Khớp SĐT đủ số (RC-1-AC4) ----------------
const listForMatch = m.readSavedRecipients(store);
eq("SĐT rỗng -> không khớp", m.findSavedRecipientByPhone(listForMatch, ""), null);
eq("Mới gõ 4 số đầu -> không gợi ý/không khớp", m.findSavedRecipientByPhone(listForMatch, "0900"), null);
eq("Mới gõ 9 số -> chưa khớp", m.findSavedRecipientByPhone(listForMatch, "090000000"), null);
eq("Dư 11 số -> không khớp", m.findSavedRecipientByPhone(listForMatch, "09000000019"), null);
eq("SĐT đủ 10 số chưa từng lưu -> null", m.findSavedRecipientByPhone(listForMatch, "0900000099"), null);
eq(
  "Gõ đủ 10 số khớp bản thứ 2 -> trả đúng người nhận",
  m.findSavedRecipientByPhone(listForMatch, "0900000001")?.name,
  "Lê Thị Mẫu Mới"
);
eq(
  "Gõ dạng +84 có khoảng trắng đủ số -> chuẩn hoá và khớp đúng",
  m.findSavedRecipientByPhone(listForMatch, "+84 900 000 003")?.name,
  "Phạm Thị Thử"
);

// ---------------- 4. Bỏ tick xoá theo SĐT (RC-1-AC7) & xoá hết (RC-1-AC6) ----------------
m.removeSavedRecipientByPhone("+84 900-000-001", store);
eq(
  "Bỏ tick đặt đơn với SĐT 001: chỉ xoá 001, giữ 004 và 003",
  m.readSavedRecipients(store).map((r) => r.phone),
  ["0900000004", "0900000003"]
);
m.removeSavedRecipientByPhone("0900000099", store);
eq(
  "Xoá SĐT không có trong danh sách: giữ nguyên",
  m.readSavedRecipients(store).map((r) => r.phone),
  ["0900000004", "0900000003"]
);
m.removeSavedRecipientByPhone("0900000004", store);
m.removeSavedRecipientByPhone("0900000003", store);
eq("Xoá bản cuối cùng: xoá hẳn khoá khỏi localStorage", store.map.has("shop_saved_recipients_v1"), false);

m.saveRecipient(
  {
    name: "Lê Thị Mẫu",
    phone: "0900000001",
    scheme: "current",
    provinceCode: "68",
    districtCode: "",
    wardCode: "22945",
    street: "1 Đường Thử",
  },
  { storage: store, now: t1 }
);
m.clearSavedRecipients(store);
eq("clearSavedRecipients xoá ngay khoá khỏi localStorage", store.map.has("shop_saved_recipients_v1"), false);
eq("Sau clearSavedRecipients đọc lại ra rỗng", m.readSavedRecipients(store), []);

// ---------------- 5. Phiên bản đồng ý consentVersion (memo pháp lý mục 2.4) ----------------
const mixedConsentStore = createMemoryStorage({
  shop_saved_recipients_v1: JSON.stringify({
    version: 1,
    recipients: [
      {
        name: "Bản Cũ",
        phone: "0900000011",
        scheme: "current",
        provinceCode: "68",
        districtCode: "",
        wardCode: "22945",
        street: "11 Đường Giả",
        savedAt: t1,
        consentVersion: "2025-01-01",
      },
      {
        name: "Bản Hiện Hành",
        phone: "0900000012",
        scheme: "current",
        provinceCode: "68",
        districtCode: "",
        wardCode: "22945",
        street: "12 Đường Giả",
        savedAt: t2,
        consentVersion: m.REMEMBER_CONSENT_VERSION,
      },
    ],
  }),
});
const keptFromMixed = m.readSavedRecipients(mixedConsentStore);
eq("Bỏ bản lưu có consentVersion cũ, giữ bản đúng consentVersion hiện tại", keptFromMixed.map((r) => r.phone), ["0900000012"]);
eq(
  "Storage được dọn bản consentVersion cũ ngay khi đọc",
  JSON.parse(mixedConsentStore.getItem("shop_saved_recipients_v1")).recipients.map((r) => r.phone),
  ["0900000012"]
);

const allOldConsentStore = createMemoryStorage({
  shop_saved_recipients_v1: JSON.stringify({
    version: 1,
    recipients: [
      {
        name: "Bản Cũ Duy Nhất",
        phone: "0900000011",
        scheme: "current",
        provinceCode: "68",
        districtCode: "",
        wardCode: "22945",
        street: "11 Đường Giả",
        savedAt: t1,
        consentVersion: "2025-01-01",
      },
    ],
  }),
});
eq("Mọi bản đều khác consentVersion -> trả rỗng", m.readSavedRecipients(allOldConsentStore), []);
eq("Mọi bản đều khác consentVersion -> xoá hẳn khoá", allOldConsentStore.map.has("shop_saved_recipients_v1"), false);

// ---------------- 6. Dữ liệu hỏng, sai định dạng, gài thêm trường cấm (RC-1-AC2, AC8) ----------------
const corruptedPayloads = [
  ["chuỗi rỗng", ""],
  ["JSON lỗi cú pháp", "{broken-json"],
  ["mảng trần thiếu version", JSON.stringify([])],
  ["sai version", JSON.stringify({ version: 2, recipients: [] })],
  ["recipients không phải mảng", JSON.stringify({ version: 1, recipients: {} })],
  [
    "vượt quá 3 phần tử",
    JSON.stringify({
      version: 1,
      recipients: [1, 2, 3, 4].map((idx) => ({
        name: `Người ${idx}`,
        phone: `090000000${idx}`,
        scheme: "current",
        provinceCode: "68",
        districtCode: "",
        wardCode: "22945",
        street: `${idx} Đường Thử`,
        savedAt: t1,
        consentVersion: m.REMEMBER_CONSENT_VERSION,
      })),
    }),
  ],
  [
    "SĐT lưu chưa chuẩn hoá hoặc sai",
    JSON.stringify({
      version: 1,
      recipients: [
        {
          name: "Lê Thị Mẫu",
          phone: "12345",
          scheme: "current",
          provinceCode: "68",
          districtCode: "",
          wardCode: "22945",
          street: "1 Đường Thử",
          savedAt: t1,
          consentVersion: m.REMEMBER_CONSENT_VERSION,
        },
      ],
    }),
  ],
  [
    "kiểu legacy nhưng thiếu districtCode",
    JSON.stringify({
      version: 1,
      recipients: [
        {
          name: "Lê Thị Mẫu",
          phone: "0900000001",
          scheme: "legacy",
          provinceCode: "60",
          districtCode: "",
          wardCode: "22915",
          street: "1 Đường Thử",
          savedAt: t1,
          consentVersion: m.REMEMBER_CONSENT_VERSION,
        },
      ],
    }),
  ],
  [
    "lẫn trường cấm (order_code / lat / voucher_code)",
    JSON.stringify({
      version: 1,
      recipients: [
        {
          name: "Lê Thị Mẫu",
          phone: "0900000001",
          scheme: "current",
          provinceCode: "68",
          districtCode: "",
          wardCode: "22945",
          street: "1 Đường Thử",
          savedAt: t1,
          consentVersion: m.REMEMBER_CONSENT_VERSION,
          order_code: "SO261220-ABCDEF",
        },
      ],
    }),
  ],
  [
    "thiếu consentVersion",
    JSON.stringify({
      version: 1,
      recipients: [
        {
          name: "Lê Thị Mẫu",
          phone: "0900000001",
          scheme: "current",
          provinceCode: "68",
          districtCode: "",
          wardCode: "22945",
          street: "1 Đường Thử",
          savedAt: t1,
        },
      ],
    }),
  ],
];

for (const [label, badRaw] of corruptedPayloads) {
  const badStore = createMemoryStorage({ shop_saved_recipients_v1: badRaw });
  eq(`Dữ liệu hỏng (${label}) -> trả rỗng`, m.readSavedRecipients(badStore), []);
  eq(`Dữ liệu hỏng (${label}) -> tự xoá khoá hỏng`, badStore.map.has("shop_saved_recipients_v1"), false);
}

// ---------------- 7. Trình duyệt ẩn danh / chặn localStorage (RC-1-AC8) ----------------
const throwingStorage = {
  getItem() {
    throw new Error("SecurityError: storage blocked");
  },
  setItem() {
    throw new Error("QuotaExceededError");
  },
  removeItem() {
    throw new Error("SecurityError: storage blocked");
  },
};

eq("Storage ném lỗi khi đọc -> không văng lỗi, trả []", m.readSavedRecipients(throwingStorage), []);
eq(
  "Storage ném lỗi khi ghi -> không văng lỗi",
  Array.isArray(
    m.saveRecipient(
      {
        name: "Lê Thị Mẫu",
        phone: "0900000001",
        scheme: "current",
        provinceCode: "68",
        districtCode: "",
        wardCode: "22945",
        street: "1 Đường Thử",
      },
      { storage: throwingStorage, now: t1 }
    )
  ),
  true
);
eq("Storage ném lỗi khi xoá theo SĐT -> không văng lỗi", m.removeSavedRecipientByPhone("0900000001", throwingStorage), []);
let clearThrew = false;
try {
  m.clearSavedRecipients(throwingStorage);
  m.clearSavedRecipients(null);
} catch {
  clearThrew = true;
}
eq("Storage ném lỗi hoặc null khi clearSavedRecipients -> không văng lỗi", clearThrew, false);
eq("Storage là null khi đọc -> trả []", m.readSavedRecipients(null), []);

// ---------------- 8. Kiểm mã tỉnh/quận/phường còn trong danh mục (RC-1-AC8) ----------------
const fakeCatalogCalls = [];
async function fakeLoadUnits(scheme, level, parent) {
  fakeCatalogCalls.push(`${scheme}:${level}:${parent ?? ""}`);
  if (scheme === "current" && level === "province") return { items: [{ code: "68" }] };
  if (scheme === "current" && level === "ward" && parent === "68") return { items: [{ code: "22945" }] };
  if (scheme === "legacy" && level === "province") return { items: [{ code: "60" }] };
  if (scheme === "legacy" && level === "district" && parent === "60") return { items: [{ code: "593" }] };
  if (scheme === "legacy" && level === "ward" && parent === "593") return { items: [{ code: "22915" }] };
  return { items: [] };
}

eq(
  "Mã current còn đủ trong danh mục -> trả selection đầy đủ",
  await m.verifySavedRecipientAddress(
    { scheme: "current", provinceCode: "68", districtCode: "", wardCode: "22945" },
    fakeLoadUnits
  ),
  { scheme: "current", provinceCode: "68", districtCode: "", wardCode: "22945" }
);
eq(
  "Mã legacy còn đủ trong danh mục -> trả selection đầy đủ",
  await m.verifySavedRecipientAddress(
    { scheme: "legacy", provinceCode: "60", districtCode: "593", wardCode: "22915" },
    fakeLoadUnits
  ),
  { scheme: "legacy", provinceCode: "60", districtCode: "593", wardCode: "22915" }
);
eq(
  "Mã phường không còn trong danh mục -> trả null (chỉ điền tên, SĐT, số nhà)",
  await m.verifySavedRecipientAddress(
    { scheme: "current", provinceCode: "68", districtCode: "", wardCode: "99999" },
    fakeLoadUnits
  ),
  null
);
fakeCatalogCalls.length = 0;
eq(
  "Mã quận legacy không còn -> trả null và không gọi tiếp API cấp phường",
  await m.verifySavedRecipientAddress(
    { scheme: "legacy", provinceCode: "60", districtCode: "999", wardCode: "22915" },
    fakeLoadUnits
  ),
  null
);
eq("Không gọi API phường khi quận đã mất", fakeCatalogCalls, ["legacy:province:", "legacy:district:60"]);

fakeCatalogCalls.length = 0;
eq(
  "Mã tỉnh không còn -> trả null và không gọi tiếp API cấp dưới",
  await m.verifySavedRecipientAddress(
    { scheme: "current", provinceCode: "99", districtCode: "", wardCode: "22945" },
    fakeLoadUnits
  ),
  null
);
eq("Không gọi API cấp dưới khi tỉnh đã mất", fakeCatalogCalls, ["current:province:"]);

eq(
  "Tải danh mục lỗi mạng -> trả null êm, không văng lỗi",
  await m.verifySavedRecipientAddress(
    { scheme: "current", provinceCode: "68", districtCode: "", wardCode: "22945" },
    async () => {
      throw new Error("Network error");
    }
  ),
  null
);

// ---------------- 9. Quyết định tự điền khi sửa SĐT (sửa lỗi QA B1) ----------------
const savedPair = [
  {
    name: "Lê Thị Mẫu",
    phone: "0900000001",
    scheme: "current",
    provinceCode: "68",
    districtCode: "",
    wardCode: "22945",
    street: "1 Đường Thử",
    savedAt: t1,
    consentVersion: m.REMEMBER_CONSENT_VERSION,
  },
  {
    name: "Trần Văn Giả",
    phone: "0900000002",
    scheme: "legacy",
    provinceCode: "60",
    districtCode: "593",
    wardCode: "22915",
    street: "2 Đường Mẫu",
    savedAt: t2,
    consentVersion: m.REMEMBER_CONSENT_VERSION,
  },
];

eq(
  "B1: xoá rồi gõ lại đúng SĐT đang áp dụng gần nhất -> trả null (không ghi đè tên/địa chỉ vừa sửa)",
  m.resolvePhoneMatchAutofill(savedPair, "0900000001", "0900000001", false),
  null
);
eq(
  "B1: xoá rồi gõ lại đúng SĐT đang áp dụng dưới dạng +84 -> vẫn trả null",
  m.resolvePhoneMatchAutofill(savedPair, "+84 900 000 001", "0900000001", true),
  null
);
eq(
  "Đổi sang SĐT đã lưu KHÁC khi khách chưa bỏ tick -> điền người mới và bật tick",
  m.resolvePhoneMatchAutofill(savedPair, "0900000002", "0900000001", false),
  { recipient: savedPair[1], shouldCheckRemember: true }
);
eq(
  "B1: đổi sang SĐT đã lưu KHÁC nhưng khách đã tự bỏ tick trong lần mở form -> điền người mới, KHÔNG tự bật lại tick",
  m.resolvePhoneMatchAutofill(savedPair, "0900000002", "0900000001", true),
  { recipient: savedPair[1], shouldCheckRemember: false }
);
eq(
  "Gõ SĐT mới chưa lưu -> trả null",
  m.resolvePhoneMatchAutofill(savedPair, "0900000099", "0900000001", false),
  null
);

// ---------------- 10. Quyết định xoá hoặc giữ form khi gõ SĐT lạ sau điền sẵn (LD-4-AC1, AC2) ----------------
const snapshotFirst = {
  name: savedPair[0].name,
  street: savedPair[0].street,
  selection: {
    scheme: savedPair[0].scheme,
    provinceCode: savedPair[0].provinceCode,
    districtCode: savedPair[0].districtCode,
    wardCode: savedPair[0].wardCode,
  },
};

eq(
  "isSameAddressSelection: hai địa chỉ trùng hết -> true",
  m.isSameAddressSelection(snapshotFirst.selection, {
    scheme: "current",
    provinceCode: "68",
    districtCode: "",
    wardCode: "22945",
  }),
  true
);
eq(
  "isSameAddressSelection: khác mã phường -> false",
  m.isSameAddressSelection(snapshotFirst.selection, {
    ...snapshotFirst.selection,
    wardCode: "99999",
  }),
  false
);
eq(
  "isPrefilledFormUnmodified: chưa có bản chụp điền sẵn (snapshot = null) -> false",
  m.isPrefilledFormUnmodified(null, snapshotFirst, false),
  false
);
eq(
  "isPrefilledFormUnmodified: các ô trùng bản chụp và chưa thao tác sửa -> true",
  m.isPrefilledFormUnmodified(snapshotFirst, { ...snapshotFirst, selection: { ...snapshotFirst.selection } }, false),
  true
);
eq(
  "isPrefilledFormUnmodified: cờ editedSinceAutofill = true -> false kể cả khi chuỗi trùng",
  m.isPrefilledFormUnmodified(snapshotFirst, snapshotFirst, true),
  false
);

eq(
  "LD-4-AC1: form còn nguyên người A + gõ đủ SĐT lạ -> clear_prefilled và bỏ tick ô nhớ",
  m.resolvePhoneChangeDecision({
    recipients: savedPair,
    rawPhone: "0900000099",
    lastAppliedPhone: "0900000001",
    userUncheckedRemember: false,
    userCheckedRememberAfterAutofill: false,
    prefilledSnapshot: snapshotFirst,
    currentForm: { ...snapshotFirst, selection: { ...snapshotFirst.selection } },
    editedSinceAutofill: false,
  }),
  { action: "clear_prefilled", shouldCheckRemember: false }
);
eq(
  "LD-4-AC1: form còn nguyên người A + gõ SĐT lạ dạng +84 -> clear_prefilled",
  m.resolvePhoneChangeDecision({
    recipients: savedPair,
    rawPhone: "+84 900 000 099",
    lastAppliedPhone: "0900000001",
    userUncheckedRemember: false,
    prefilledSnapshot: snapshotFirst,
    currentForm: snapshotFirst,
    editedSinceAutofill: false,
  }),
  { action: "clear_prefilled", shouldCheckRemember: false }
);
eq(
  "LD-4-AC1: form còn nguyên + khách tự tick ô nhớ sau khi điền + gõ SĐT lạ -> clear_prefilled nhưng giữ tick ô nhớ",
  m.resolvePhoneChangeDecision({
    recipients: savedPair,
    rawPhone: "0900000099",
    lastAppliedPhone: "0900000001",
    userUncheckedRemember: false,
    userCheckedRememberAfterAutofill: true,
    prefilledSnapshot: snapshotFirst,
    currentForm: snapshotFirst,
    editedSinceAutofill: false,
  }),
  { action: "clear_prefilled", shouldCheckRemember: true }
);
eq(
  "LD-4: đang gõ dở 9 chữ số (chưa đủ SĐT) -> none, không xoá sớm form điền sẵn",
  m.resolvePhoneChangeDecision({
    recipients: savedPair,
    rawPhone: "090000009",
    lastAppliedPhone: "0900000001",
    userUncheckedRemember: false,
    prefilledSnapshot: snapshotFirst,
    currentForm: snapshotFirst,
    editedSinceAutofill: false,
  }),
  { action: "none" }
);
eq(
  "LD-4 + B1: form còn nguyên, khách xoá số cuối rồi gõ lại đúng SĐT của A -> none (không xoá, không điền đè)",
  m.resolvePhoneChangeDecision({
    recipients: savedPair,
    rawPhone: "+84 900 000 001",
    lastAppliedPhone: "0900000001",
    userUncheckedRemember: false,
    prefilledSnapshot: snapshotFirst,
    currentForm: snapshotFirst,
    editedSinceAutofill: false,
  }),
  { action: "none" }
);
eq(
  "LD-4-AC2: khách đã sửa họ tên sau khi điền sẵn + gõ SĐT lạ -> none (giữ nguyên nội dung đang gõ)",
  m.resolvePhoneChangeDecision({
    recipients: savedPair,
    rawPhone: "0900000099",
    lastAppliedPhone: "0900000001",
    userUncheckedRemember: false,
    prefilledSnapshot: snapshotFirst,
    currentForm: { ...snapshotFirst, name: "Nguyễn Khách Mới" },
    editedSinceAutofill: true,
  }),
  { action: "none" }
);
eq(
  "LD-4-AC2: khách đã sửa số nhà sau khi điền sẵn + gõ SĐT lạ -> none (giữ nguyên)",
  m.resolvePhoneChangeDecision({
    recipients: savedPair,
    rawPhone: "0900000099",
    lastAppliedPhone: "0900000001",
    userUncheckedRemember: false,
    prefilledSnapshot: snapshotFirst,
    currentForm: { ...snapshotFirst, street: "88 Đường Đang Gõ" },
    editedSinceAutofill: false,
  }),
  { action: "none" }
);
eq(
  "LD-4-AC2: khách đã đổi phường/tỉnh sau khi điền sẵn + gõ SĐT lạ -> none (giữ nguyên)",
  m.resolvePhoneChangeDecision({
    recipients: savedPair,
    rawPhone: "0900000099",
    lastAppliedPhone: "0900000001",
    userUncheckedRemember: false,
    prefilledSnapshot: snapshotFirst,
    currentForm: {
      ...snapshotFirst,
      selection: { ...snapshotFirst.selection, wardCode: "22999" },
    },
    editedSinceAutofill: false,
  }),
  { action: "none" }
);
eq(
  "LD-4: form mở trống chưa từng điền sẵn (prefilledSnapshot = null) + gõ SĐT lạ -> none",
  m.resolvePhoneChangeDecision({
    recipients: savedPair,
    rawPhone: "0900000099",
    lastAppliedPhone: null,
    userUncheckedRemember: false,
    prefilledSnapshot: null,
    currentForm: {
      name: "",
      street: "",
      selection: { scheme: "current", provinceCode: "", districtCode: "", wardCode: "" },
    },
    editedSinceAutofill: false,
  }),
  { action: "none" }
);
eq(
  "LD-4-AC2: khách đã sửa ô trên form + gõ SĐT của người đã lưu khác (B) -> autofill B như cũ",
  m.resolvePhoneChangeDecision({
    recipients: savedPair,
    rawPhone: "0900000002",
    lastAppliedPhone: "0900000001",
    userUncheckedRemember: false,
    prefilledSnapshot: snapshotFirst,
    currentForm: { ...snapshotFirst, name: "Nguyễn Khách Mới" },
    editedSinceAutofill: true,
  }),
  { action: "autofill", recipient: savedPair[1], shouldCheckRemember: true }
);
eq(
  "LD-4-AC2 + B1: khách đã bỏ tick ô nhớ + gõ SĐT người đã lưu khác (B) -> autofill B nhưng không tự bật lại tick",
  m.resolvePhoneChangeDecision({
    recipients: savedPair,
    rawPhone: "0900000002",
    lastAppliedPhone: "0900000001",
    userUncheckedRemember: true,
    prefilledSnapshot: snapshotFirst,
    currentForm: snapshotFirst,
    editedSinceAutofill: false,
  }),
  { action: "autofill", recipient: savedPair[1], shouldCheckRemember: false }
);

// ---------------- 11. Thuộc tính aria-describedby của Checkbox dùng chung (LD-5-AC1) ----------------
const React = (await import("react")).default;
const { renderToStaticMarkup } = await import("react-dom/server");
const cxUrl = toDataUrl(transpile("components/ui/cx.ts"));
const emptyCssUrl = toDataUrl("export default {};");
const reactGlobalsUrl = toDataUrl(
  `globalThis.__testReact = (await import(${JSON.stringify(import.meta.resolve("react"))})).default; export {};`
);
await import(reactGlobalsUrl);
const checkboxJs = transpile("components/ui/Checkbox.tsx", {
  jsx: ts.JsxEmit.React,
  jsxFactory: "globalThis.__testReact.createElement",
})
  .replace(/["']\.\/cx["']/g, `"${cxUrl}"`)
  .replace(/["']\.\/Checkbox\.module\.css["']/g, `"${emptyCssUrl}"`);
const Checkbox = (await import(toDataUrl(checkboxJs))).default;

function extractDescribedBy(markup) {
  const match = markup.match(/aria-describedby="([^"]*)"/);
  return match ? match[1] : null;
}

eq(
  "LD-5-AC1: Checkbox thường không truyền describedBy và không có lỗi -> không sinh aria-describedby",
  extractDescribedBy(
    renderToStaticMarkup(
      React.createElement(Checkbox, { id: "f-consent", name: "privacy_consent", checked: false, onChange: () => {} }, "Đồng ý")
    )
  ),
  null
);
eq(
  "LD-5-AC1: Checkbox thường khi có lỗi -> aria-describedby chỉ trỏ id lỗi như cũ",
  extractDescribedBy(
    renderToStaticMarkup(
      React.createElement(
        Checkbox,
        { id: "f-consent", name: "privacy_consent", checked: false, error: "Đánh dấu đồng ý", onChange: () => {} },
        "Đồng ý"
      )
    )
  ),
  "f-consent-error"
);
eq(
  "LD-5-AC1: Ô nhớ truyền describedBy khi không có lỗi -> aria-describedby trỏ thẳng câu gợi ý",
  extractDescribedBy(
    renderToStaticMarkup(
      React.createElement(
        Checkbox,
        {
          id: "f-remember-recipient",
          name: "remember_recipient",
          checked: false,
          describedBy: "f-remember-recipient-hint",
          onChange: () => {},
        },
        "Nhớ"
      )
    )
  ),
  "f-remember-recipient-hint"
);
eq(
  "LD-5-AC1: Checkbox có cả error và describedBy -> ghép id lỗi trước rồi tới id gợi ý",
  extractDescribedBy(
    renderToStaticMarkup(
      React.createElement(
        Checkbox,
        {
          id: "f-remember-recipient",
          name: "remember_recipient",
          checked: false,
          error: "Lỗi giả định",
          describedBy: "f-remember-recipient-hint",
          onChange: () => {},
        },
        "Nhớ"
      )
    )
  ),
  "f-remember-recipient-error f-remember-recipient-hint"
);

console.log(`test-saved-recipients: ${total - failed}/${total} đạt`);
process.exit(failed ? 1 : 0);
