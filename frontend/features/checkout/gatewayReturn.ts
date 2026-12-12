/**
 * Luật thuần cho trang đơn sau khi khách đi qua cổng thanh toán trong app đã cài (shop-install-app S7, 02b §6.2–6.3, 02a §3.5 & §4).
 * Chỉ import kiểu để `node scripts/test-gateway-return.mjs` chạy trực tiếp không cần bundle.
 */
import type { OrderScreenKey, PaymentResult } from "./orderState";

/** Nhịp hỏi lại máy chủ ở màn D1 khi đơn đã từng mở cổng thanh toán (10 giây, 02b §6.2). */
export const REPAY_POLL_MS = 10_000;

export type RepayWarning = { openedAt: string } | null;

/** Màn D1 ("payment", không có result trên URL) mà máy chủ đã ghi mốc mở cổng -> khách có thể đã trả. */
export function repayWarning(
  order: { state: string; payment_pending_since?: string | null },
  screen: string | null
): RepayWarning {
  if (screen !== "payment" || order.state !== "awaiting_payment") return null;
  const t = order.payment_pending_since ? Date.parse(order.payment_pending_since) : NaN;
  return Number.isFinite(t) ? { openedAt: order.payment_pending_since as string } : null;
}

export type AppReturnHintInput = {
  result: PaymentResult;
  standalone: boolean;
  hasLaunchedAsApp: boolean;
  isIOS: boolean;
};

/** Hiện nhắc quay lại app khi cả ba điều kiện thoả: URL có `result`, không ở trong app `standalone`, và máy đã từng mở app hoặc là iOS (02b §6.2). */
export function shouldShowAppReturnHint(input: AppReturnHintInput): boolean {
  return input.result !== null && !input.standalone && (input.hasLaunchedAsApp || input.isIOS);
}

export type AppReturnCopy = {
  title?: string;
  body: string;
};

/** Câu chữ tiếng Việt cho khối nhắc quay lại app theo giai đoạn trang đơn (C-15, C-16, C-17 ở 02a §4). */
export function appReturnCopy(phase: "form" | "loaded", result: PaymentResult): AppReturnCopy | null {
  if (result === null) return null;
  if (phase === "loaded") {
    return {
      body: "Bạn có thể quay lại app Cá Về trên màn hình chính để theo dõi đơn này.",
    };
  }
  if (result === "success") {
    return {
      title: "Nhập số điện thoại để xem trạng thái đơn",
      body: "Trình duyệt này tách riêng với app nên cần xác nhận lại số điện thoại đặt hàng. Bạn không cần thanh toán lại. Bạn có thể quay lại app Cá Về trên màn hình chính để xem đơn ngay.",
    };
  }
  return {
    title: "Nhập số điện thoại để mở lại đơn",
    body: "Trình duyệt này tách riêng với app nên cần xác nhận lại số điện thoại đặt hàng. Bạn có thể quay lại app Cá Về trên màn hình chính để thanh toán tiếp.",
  };
}

export type OrderInstallPromptMode = "order_paid" | "off";

const PAID_ORDER_SCREENS: ReadonlySet<OrderScreenKey> = new Set([
  "order",
  "order_partial_cancel",
  "delivered",
]);

/** Ngữ cảnh gợi ý cài app truyền cho `ShopFrame` từ trang đơn (02b §6.3, S4-AC3, S4-AC6). */
export function orderInstallPromptContext(
  screen: OrderScreenKey | null,
  phase: "form" | "loading" | "loaded" | "error"
): OrderInstallPromptMode {
  if (phase !== "loaded" || screen === null) return "off";
  return PAID_ORDER_SCREENS.has(screen) ? "order_paid" : "off";
}
