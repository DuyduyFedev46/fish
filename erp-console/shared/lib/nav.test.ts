// Menu trái theo UI-RULES §2.1: thứ tự, nhóm, quyền, mục con, mục `soon`. Người xem tự dựng (mock chưa có quyền mới).
import { describe, expect, it } from "vitest";
import {
  ACTIVE_NAV_KEYS,
  canView,
  GUIDE_ICON,
  GUIDE_LABEL,
  GUIDE_URL,
  homeLabel,
  homePath,
  isNavActive,
  menuItems,
  NAV,
  NAV_SECTIONS,
  navMatch,
  PERM,
  visibleNav,
  type ViewKey,
  type Viewer,
} from "@/shared/lib/nav";
import { HOME_CONFIRMATION_QUEUE, ROLE } from "@/shared/lib/roles";

const viewer = (over: Partial<Viewer>): Viewer => ({
  groups: [],
  permissions: [],
  can_view_profit: false,
  home: "dashboard",
  ...over,
});

const OWNER = viewer({
  groups: [ROLE.owner],
  can_view_profit: true,
  permissions: Object.values(PERM),
});
const DELIVERY = viewer({
  groups: [ROLE.deliveryStaff],
  home: "my-deliveries",
  permissions: [PERM.viewSalesOrder, PERM.viewDeliveryNote],
});
const WAREHOUSE = viewer({
  groups: [ROLE.warehouseStaff],
  permissions: [PERM.viewDashboard, PERM.viewBatch, PERM.viewPurchaseReceipt, PERM.viewStockReconciliation, PERM.viewItem],
});

describe("superuser chỉ thuộc delivery_staff (N1)", () => {
  it("thấy menu như Chủ, không bị thu gọn như nhân viên giao", () => {
    const su = viewer({ ...OWNER, groups: [ROLE.deliveryStaff], is_superuser: true });
    // Đúng bằng menu của Chủ, cộng "Việc giao của tôi" vì superuser này thật sự thuộc nhóm NV giao.
    const keys = (me: Viewer) => menuItems(me).map((n) => n.key).sort();
    expect(keys(su)).toEqual([...keys(OWNER), "my-deliveries"].sort());
    expect(menuItems(su).length).toBeGreaterThan(menuItems(DELIVERY).length);
  });
});

describe("bảng NAV", () => {
  it("nhóm theo đúng thứ tự UI-RULES §2.1, không xen kẽ", () => {
    const seen: string[] = [];
    for (const n of NAV.filter((x) => x.menu !== false)) {
      if (seen[seen.length - 1] !== n.section) seen.push(n.section);
    }
    expect(seen).toEqual(NAV_SECTIONS);
  });

  it("key và href không trùng", () => {
    expect(new Set(NAV.map((n) => n.key)).size).toBe(NAV.length);
    expect(new Set(NAV.map((n) => n.href)).size).toBe(NAV.length);
  });

  it("mục con luôn trỏ tới một mục cha có thật và không hiện ở menu", () => {
    for (const n of NAV.filter((x) => x.parent)) {
      expect(NAV.some((p) => p.key === n.parent)).toBe(true);
      expect(n.menu).toBe(false);
    }
  });
});

describe("menuItems", () => {
  it("Chủ: không có mục con, không có mục chưa làm (soon), không có AI của tôi", () => {
    const keys = menuItems(OWNER).map((n) => n.key);
    expect(keys).not.toContain("payments");
    expect(keys).not.toContain("refunds");
    expect(keys).not.toContain("content-categories");
    expect(keys).not.toContain("ai-settings");
    expect(keys).not.toContain("ai-actions");
    for (const n of NAV.filter((x) => x.soon)) expect(keys).not.toContain(n.key);
    expect(keys[0]).toBe("overview");
  });

  it("visibleNav vẫn trả mục con và mục soon để tô sáng/chặn truy cập", () => {
    const keys = visibleNav(OWNER).map((n) => n.key);
    expect(keys).toContain("payments");
    expect(keys).toContain("customers");
  });

  it("NV giao chỉ thấy Việc giao của tôi (ngoại lệ onlyDelivery)", () => {
    expect(menuItems(DELIVERY).map((n) => n.key)).toEqual(["my-deliveries"]);
    expect(canView(DELIVERY, "orders")).toBe(false);
    expect(canView(DELIVERY, "deliveries")).toBe(false);
    expect(canView(DELIVERY, "ai-settings")).toBe(false);
  });

  it("Việc giao của tôi theo nhóm, không theo quyền", () => {
    expect(canView(OWNER, "my-deliveries")).toBe(false);
    expect(canView(viewer({ groups: [ROLE.owner, ROLE.deliveryStaff], permissions: [] }), "my-deliveries")).toBe(true);
  });

  it("NV kho thấy kho, mua hàng, danh mục trên menu gọn; kiểm kê tạm ẩn nhưng vẫn có quyền mở thẳng", () => {
    const keys = menuItems(WAREHOUSE).map((n) => n.key);
    expect(keys).toEqual(["overview", "purchasing", "inventory", "catalog"]);
    expect(canView(WAREHOUSE, "stocktake")).toBe(true);
  });

  it("không đăng nhập hoặc no-role: menu rỗng", () => {
    expect(menuItems(null)).toEqual([]);
    expect(menuItems(viewer({ home: "no-role", permissions: [PERM.viewDashboard] }))).toEqual([]);
  });
});

describe("navMatch", () => {
  it("khớp dài nhất thắng: /orders/payments/ chọn mục con, không chọn Đơn & tiền", () => {
    expect(navMatch("/orders/payments/")?.key).toBe("payments");
    expect(navMatch("/orders/")?.key).toBe("orders");
    expect(navMatch("/ai/settings")?.key).toBe("ai-settings");
  });
  it("đường dẫn lạ -> undefined", () => {
    expect(navMatch("/khong-co/")).toBeUndefined();
  });
});

describe("homePath", () => {
  it("theo me.home và mật khẩu tạm", () => {
    expect(homePath(DELIVERY)).toBe("/my-deliveries/");
    expect(homePath(viewer({ home: "no-role" }))).toBe("/no-role/");
    expect(homePath(viewer({ must_change_password: true, permissions: [PERM.viewDashboard] }))).toBe("/set-password/");
    expect(homePath(OWNER)).toBe("/overview/");
  });
  it("không có Tổng quan: về mục đầu của menu", () => {
    expect(homePath(viewer({ groups: [ROLE.manager], permissions: [PERM.viewItem] }))).toBe("/catalog/");
  });
});

describe("homeLabel", () => {
  it("nhãn nút về trang chính theo đích của homePath", () => {
    expect(homeLabel("/overview/")).toBe("Về Tổng quan");
    expect(homeLabel(homePath(DELIVERY))).toBe("Về Việc giao của tôi");
  });
  it("đích không có trong menu -> Về trang chính", () => {
    expect(homeLabel("/no-role/")).toBe("Về trang chính");
    expect(homeLabel("/set-password/")).toBe("Về trang chính");
  });
});

// Lô 5 CSKH (CS-17, CS-18): hai màn con, không có dòng riêng ở menu, theo quyền thật.
describe("Lô 5 CSKH: Quét mã tem và Kịch bản gọi", () => {
  const CS = viewer({ groups: [ROLE.customerService], home: "confirmation-queue", permissions: [PERM.viewDeliveryNote, PERM.confirmWithCustomer, PERM.viewCallScript] });
  const MANAGER = viewer({ groups: [ROLE.manager], permissions: [PERM.viewDeliveryNote, PERM.printLabel, PERM.confirmWithCustomer, PERM.viewCallScript] });
  const STOREKEEPER = viewer({ groups: [ROLE.warehouseStaff], permissions: [PERM.viewDeliveryNote, PERM.printLabel, PERM.packDeliveryNote] });

  it("Quét mã tem: Chủ, Quản lý, NV kho thấy; CSKH và NV giao không", () => {
    for (const v of [OWNER, MANAGER, STOREKEEPER]) expect(canView(v, "delivery-lookup")).toBe(true);
    for (const v of [CS, DELIVERY]) expect(canView(v, "delivery-lookup")).toBe(false);
  });

  it("Kịch bản gọi: Chủ, Quản lý, CSKH xem được; NV kho và NV giao không", () => {
    for (const v of [OWNER, MANAGER, CS]) expect(canView(v, "call-scripts")).toBe(true);
    for (const v of [STOREKEEPER, DELIVERY]) expect(canView(v, "call-scripts")).toBe(false);
  });

  it("hai màn là mục con: không có dòng ở menu trái, mục cha sáng", () => {
    expect(menuItems(OWNER).some((n) => n.key === "delivery-lookup" || n.key === "call-scripts")).toBe(false);
    expect(navMatch("/deliveries/lookup/")?.key).toBe("delivery-lookup");
    expect(navMatch("/confirmation/scripts/")?.key).toBe("call-scripts");
  });
});

describe("EM-1: menu ERP gọn cho giai đoạn mới mở Shop", () => {
  const HIDDEN_KEYS: ViewKey[] = [
    "suppliers",
    "returns",
    "stocktake",
    "ledger",
    "reports",
    "sales-invoices",
    "purchase-invoices",
    "content",
    "content-categories",
    "audit-logs",
    "ai-policy",
    "ai-report",
    "ai-settings",
    "ai-actions",
  ];

  const OWNER_FULL = viewer({
    groups: [ROLE.owner],
    can_view_profit: true,
    ai_features_enabled: true,
    permissions: Object.values(PERM),
  });
  const MANAGER_FULL = viewer({
    groups: [ROLE.manager],
    ai_features_enabled: true,
    permissions: [
      PERM.viewDashboard,
      PERM.viewSalesOrder,
      PERM.viewRefund,
      PERM.cancelPaidOrder,
      PERM.viewCustomerList,
      PERM.confirmWithCustomer,
      PERM.viewCallScript,
      PERM.viewDeliveryNote,
      PERM.printLabel,
      PERM.packDeliveryNote,
      PERM.assignDelivery,
      PERM.viewPurchaseReceipt,
      PERM.addPurchaseReceipt,
      PERM.changePurchaseReceipt,
      PERM.viewSupplier,
      PERM.viewBatch,
      PERM.publishBatch,
      PERM.viewReturn,
      PERM.viewStockReconciliation,
      PERM.addStockReconciliation,
      PERM.changeStockReconciliation,
      PERM.viewLedger,
      PERM.viewItem,
      PERM.viewItemPrice,
      PERM.changeItemImage,
      PERM.viewSalesInvoice,
      PERM.viewPurchaseInvoice,
      PERM.viewContentEntry,
      PERM.publishContentEntry,
      PERM.addCategory,
      PERM.changeCategory,
      PERM.viewAuditLog,
    ],
  });
  const WAREHOUSE_FULL = viewer({
    groups: [ROLE.warehouseStaff],
    ai_features_enabled: true,
    permissions: [
      PERM.viewDashboard,
      PERM.viewSalesOrder,
      PERM.viewDeliveryNote,
      PERM.packDeliveryNote,
      PERM.printLabel,
      PERM.viewPurchaseReceipt,
      PERM.addPurchaseReceipt,
      PERM.changePurchaseReceipt,
      PERM.viewSupplier,
      PERM.viewBatch,
      PERM.viewReturn,
      PERM.viewStockReconciliation,
      PERM.addStockReconciliation,
      PERM.changeStockReconciliation,
      PERM.viewLedger,
      PERM.viewItem,
      PERM.viewSalesInvoice,
    ],
  });
  const DELIVERY_FULL = viewer({
    groups: [ROLE.deliveryStaff],
    home: "my-deliveries",
    ai_features_enabled: true,
    permissions: [PERM.viewSalesOrder, PERM.viewDeliveryNote, PERM.viewReturn],
  });
  const CUSTOMER_SERVICE_FULL = viewer({
    groups: [ROLE.customerService],
    home: HOME_CONFIRMATION_QUEUE,
    ai_features_enabled: true,
    permissions: [PERM.viewSalesOrder, PERM.viewDeliveryNote, PERM.confirmWithCustomer, PERM.changeRecipient, PERM.viewCallScript],
  });
  const SUPERUSER_FULL = viewer({
    groups: [],
    is_superuser: true,
    can_view_profit: true,
    ai_features_enabled: true,
    permissions: Object.values(PERM),
  });

  it("EM-1-AC1 & AC5: ACTIVE_NAV_KEYS phân hoạch đúng 30 mục NAV; Chủ chỉ thấy cột Giữ và không còn khu Kế toán / Website", () => {
    expect(NAV).toHaveLength(30);
    expect(ACTIVE_NAV_KEYS.size).toBe(16);
    for (const k of ACTIVE_NAV_KEYS) {
      expect(NAV.some((n) => n.key === k)).toBe(true);
      expect(isNavActive(k)).toBe(true);
    }
    expect(HIDDEN_KEYS).toHaveLength(14);
    for (const k of HIDDEN_KEYS) {
      expect(ACTIVE_NAV_KEYS.has(k)).toBe(false);
      expect(isNavActive(k)).toBe(false);
    }

    expect(menuItems(OWNER_FULL).map((n) => n.key)).toEqual([
      "overview",
      "orders",
      "customers",
      "confirmation",
      "deliveries",
      "purchasing",
      "inventory",
      "catalog",
      "vouchers",
      "staff",
      "permissions",
    ]);
    expect(visibleNav(OWNER_FULL).map((n) => n.key)).toEqual([
      "overview",
      "orders",
      "payments",
      "refunds",
      "customers",
      "confirmation",
      "call-scripts",
      "deliveries",
      "delivery-lookup",
      "purchasing",
      "inventory",
      "catalog",
      "vouchers",
      "staff",
      "permissions",
    ]);
    const ownerSections = NAV_SECTIONS.filter((sec) => menuItems(OWNER_FULL).some((i) => i.section === sec));
    expect(ownerSections).toEqual(["", "Bán hàng", "Hàng hoá & kho", "Quản trị"]);
  });

  it("EM-1-AC2 & AC3: từng vai chỉ thấy giao của cột Giữ và quyền vai đó; không mục ẩn nào lọt vào visibleNav/menuItems", () => {
    expect(menuItems(MANAGER_FULL).map((n) => n.key)).toEqual([
      "overview",
      "orders",
      "customers",
      "confirmation",
      "deliveries",
      "purchasing",
      "inventory",
      "catalog",
    ]);
    expect(NAV_SECTIONS.filter((sec) => menuItems(MANAGER_FULL).some((i) => i.section === sec))).toEqual([
      "",
      "Bán hàng",
      "Hàng hoá & kho",
    ]);

    expect(menuItems(WAREHOUSE_FULL).map((n) => n.key)).toEqual([
      "overview",
      "orders",
      "deliveries",
      "purchasing",
      "inventory",
      "catalog",
    ]);
    expect(menuItems(DELIVERY_FULL).map((n) => n.key)).toEqual(["my-deliveries"]);
    expect(visibleNav(DELIVERY_FULL).map((n) => n.key)).toEqual(["my-deliveries"]);
    expect(menuItems(CUSTOMER_SERVICE_FULL).map((n) => n.key)).toEqual(["orders", "confirmation", "deliveries"]);
    expect(visibleNav(CUSTOMER_SERVICE_FULL).map((n) => n.key)).toEqual([
      "orders",
      "confirmation",
      "call-scripts",
      "deliveries",
    ]);
    expect(menuItems(SUPERUSER_FULL).map((n) => n.key)).toEqual(menuItems(OWNER_FULL).map((n) => n.key));

    for (const roleViewer of [
      OWNER_FULL,
      MANAGER_FULL,
      WAREHOUSE_FULL,
      DELIVERY_FULL,
      CUSTOMER_SERVICE_FULL,
      SUPERUSER_FULL,
    ]) {
      const visKeys = visibleNav(roleViewer).map((n) => n.key);
      const expectedIntersection = NAV.filter((n) => n.visible(roleViewer) && ACTIVE_NAV_KEYS.has(n.key)).map((n) => n.key);
      expect(visKeys).toEqual(expectedIntersection);
      for (const k of visKeys) expect(canView(roleViewer, k)).toBe(true);
      for (const hidden of HIDDEN_KEYS) expect(visKeys).not.toContain(hidden);
    }
  });

  it("EM-1-AC4: trang bị ẩn vẫn giữ nguyên trong NAV và canView không đổi (gõ thẳng địa chỉ vẫn mở)", () => {
    for (const hidden of HIDDEN_KEYS) {
      expect(canView(OWNER_FULL, hidden)).toBe(true);
    }
    expect(canView(MANAGER_FULL, "reports")).toBe(false);
    expect(canView(MANAGER_FULL, "content")).toBe(true);
    expect(canView(WAREHOUSE_FULL, "stocktake")).toBe(true);
    expect(canView(WAREHOUSE_FULL, "content")).toBe(false);
  });

  it("EM-1-AC6: vai có trang đầu là mục tạm ẩn vẫn vào đúng trang đầu như cũ, không rơi về /no-role/", () => {
    const onlyContent = viewer({ groups: [ROLE.manager], permissions: [PERM.viewContentEntry] });
    expect(menuItems(onlyContent)).toEqual([]);
    expect(homePath(onlyContent)).toBe("/content/");

    const onlyStocktake = viewer({ groups: [ROLE.warehouseStaff], permissions: [PERM.viewStockReconciliation] });
    expect(menuItems(onlyStocktake)).toEqual([]);
    expect(homePath(onlyStocktake)).toBe("/stocktake/");

    const onlyReports = viewer({ groups: [ROLE.owner], can_view_profit: true, permissions: [] });
    expect(menuItems(onlyReports)).toEqual([]);
    expect(homePath(onlyReports)).toBe("/reports/");

    const hiddenFirstThenVisible = viewer({
      groups: [ROLE.warehouseStaff],
      permissions: [PERM.viewSupplier, PERM.viewItem],
    });
    expect(homePath(hiddenFirstThenVisible)).toBe("/suppliers/");
  });
});

describe("HD-2: hằng số Hướng dẫn sử dụng tách khỏi bảng NAV", () => {
  it("khai báo một nguồn hằng số cho đích /guide/, nhãn và icon", () => {
    expect(GUIDE_URL).toBe("/guide/");
    expect(GUIDE_LABEL).toBe("Hướng dẫn sử dụng");
    expect(GUIDE_ICON).toBe("help");
  });

  it("không thêm vào NAV, ACTIVE_NAV_KEYS, menuItems, visibleNav và không khớp navMatch", () => {
    expect(NAV).toHaveLength(30);
    expect(ACTIVE_NAV_KEYS.size).toBe(16);
    expect(NAV.some((n) => n.href === GUIDE_URL || n.label === GUIDE_LABEL)).toBe(false);
    expect(menuItems(OWNER).some((n) => n.href === GUIDE_URL || n.label === GUIDE_LABEL)).toBe(false);
    expect(visibleNav(OWNER).some((n) => n.href === GUIDE_URL || n.label === GUIDE_LABEL)).toBe(false);
    expect(navMatch("/guide/")).toBeUndefined();
    expect(navMatch("/guide/orders/")).toBeUndefined();
  });
});
