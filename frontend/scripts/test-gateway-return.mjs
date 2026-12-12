#!/usr/bin/env node
// Test thuần cho features/checkout/gatewayReturn.ts (shop-install-app S7, 02b §6.2–6.3, 02a §3.5 & §4).
//   node scripts/test-gateway-return.mjs
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";
import ts from "typescript";

const root = resolve(fileURLToPath(import.meta.url), "..", "..");
const js = ts.transpileModule(readFileSync(`${root}/features/checkout/gatewayReturn.ts`, "utf8"), {
  compilerOptions: { module: ts.ModuleKind.ESNext, target: ts.ScriptTarget.ES2020 },
}).outputText;
const m = await import(`data:text/javascript;base64,${Buffer.from(js).toString("base64")}`);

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

const ISO = "2026-12-12T10:05:00Z";

// REPAY_POLL_MS
eq("nhịp hỏi lại màn D1 đã mở cổng là 10 giây", m.REPAY_POLL_MS, 10000);

// repayWarning (Lớp 2)
eq(
  "D1 còn chờ tiền và đã có payment_pending_since -> hiện cảnh báo",
  m.repayWarning({ state: "awaiting_payment", payment_pending_since: ISO }, "payment"),
  { openedAt: ISO }
);
eq(
  "D1 chưa mở cổng (payment_pending_since null) -> không cảnh báo",
  m.repayWarning({ state: "awaiting_payment", payment_pending_since: null }, "payment"),
  null
);
eq(
  "D1 thiếu trường payment_pending_since -> không cảnh báo",
  m.repayWarning({ state: "awaiting_payment" }, "payment"),
  null
);
eq(
  "D1 mốc giờ hỏng -> không cảnh báo",
  m.repayWarning({ state: "awaiting_payment", payment_pending_since: "invalid-date" }, "payment"),
  null
);
eq(
  "D2 (payment_retry, cổng báo cancel/error) -> không hiện cảnh báo chồng lên banner lỗi",
  m.repayWarning({ state: "awaiting_payment", payment_pending_since: ISO }, "payment_retry"),
  null
);
eq(
  "D3 (pending) -> không cảnh báo D1",
  m.repayWarning({ state: "awaiting_payment", payment_pending_since: ISO }, "pending"),
  null
);
eq(
  "D4 hộp thoại hết giờ -> không cảnh báo D1",
  m.repayWarning({ state: "hold_expired", payment_pending_since: ISO }, "expired_dialog"),
  null
);
eq(
  "đơn đã thanh toán -> không cảnh báo",
  m.repayWarning({ state: "preparing", payment_pending_since: ISO }, "order"),
  null
);
eq(
  "screen null -> không cảnh báo",
  m.repayWarning({ state: "awaiting_payment", payment_pending_since: ISO }, null),
  null
);

// shouldShowAppReturnHint (Lớp 3)
eq(
  "iPhone Safari ngoài app có result=success -> hiện nhắc quay lại app",
  m.shouldShowAppReturnHint({ result: "success", standalone: false, hasLaunchedAsApp: false, isIOS: true }),
  true
);
eq(
  "Android trình duyệt ngoài có cờ đã mở app và result=cancel -> hiện nhắc quay lại app",
  m.shouldShowAppReturnHint({ result: "cancel", standalone: false, hasLaunchedAsApp: true, isIOS: false }),
  true
);
eq(
  "result=error trên iOS ngoài app -> hiện nhắc quay lại app",
  m.shouldShowAppReturnHint({ result: "error", standalone: false, hasLaunchedAsApp: true, isIOS: true }),
  true
);
eq(
  "đang chạy trong app đã cài (standalone=true) -> không hiện nhắc",
  m.shouldShowAppReturnHint({ result: "success", standalone: true, hasLaunchedAsApp: true, isIOS: true }),
  false
);
eq(
  "URL không có result -> không hiện nhắc",
  m.shouldShowAppReturnHint({ result: null, standalone: false, hasLaunchedAsApp: true, isIOS: true }),
  false
);
eq(
  "khách web máy tính/Android chưa từng cài app -> không hiện nhắc",
  m.shouldShowAppReturnHint({ result: "success", standalone: false, hasLaunchedAsApp: false, isIOS: false }),
  false
);

// appReturnCopy (C-15, C-16, C-17)
const c15 = m.appReturnCopy("form", "success");
eq("C-15 tiêu đề khi thiếu mã phiên và result=success", c15?.title, "Nhập số điện thoại để xem trạng thái đơn");
eq(
  "C-15 nội dung có nhắc không thanh toán lại và quay lại app Cá Về",
  Boolean(c15?.body.includes("Bạn không cần thanh toán lại.") && c15?.body.includes("Bạn có thể quay lại app Cá Về trên màn hình chính")),
  true
);

const c16Cancel = m.appReturnCopy("form", "cancel");
const c16Error = m.appReturnCopy("form", "error");
eq("C-16 tiêu đề khi result=cancel", c16Cancel?.title, "Nhập số điện thoại để mở lại đơn");
eq("C-16 result=error dùng cùng câu với result=cancel", c16Error, c16Cancel);
eq(
  "C-16 nội dung có nhắc quay lại app Cá Về để thanh toán tiếp",
  Boolean(c16Cancel?.body.includes("Bạn có thể quay lại app Cá Về trên màn hình chính để thanh toán tiếp.")),
  true
);

const c17 = m.appReturnCopy("loaded", "success");
eq("C-17 khi đã tải đơn: không tiêu đề dài, câu gọn nhắc quay lại app", c17, {
  body: "Bạn có thể quay lại app Cá Về trên màn hình chính để theo dõi đơn này.",
});
eq("C-17 khi result=cancel và đã tải đơn", m.appReturnCopy("loaded", "cancel"), c17);
eq("không có result -> appReturnCopy trả null", m.appReturnCopy("form", null), null);
eq("không có result ở loaded -> appReturnCopy trả null", m.appReturnCopy("loaded", null), null);

// orderInstallPromptContext (02b §6.3)
for (const paidScreen of ["order", "order_partial_cancel", "delivered"]) {
  eq(`màn đơn đã trả (${paidScreen}) ở loaded -> order_paid`, m.orderInstallPromptContext(paidScreen, "loaded"), "order_paid");
}
for (const offScreen of [
  "payment",
  "payment_retry",
  "pending",
  "pending_slow",
  "expired_dialog",
  "expired_page",
  "cancelled",
  "cancelled_late",
  "delivery_failed",
  null,
]) {
  eq(`màn chưa trả / huỷ / lỗi giao (${offScreen}) -> off`, m.orderInstallPromptContext(offScreen, "loaded"), "off");
}
for (const nonLoadedPhase of ["form", "loading", "error"]) {
  eq(`giai đoạn ${nonLoadedPhase} -> luôn off`, m.orderInstallPromptContext("order", nonLoadedPhase), "off");
}

console.log(`test-gateway-return: ${total - failed}/${total} đạt`);
process.exit(failed ? 1 : 0);
