"use client";

// Trang đơn hàng `/shop/orders/?code=&result=` — cũng là trang tra cứu (SHOP-4-01…4-05). Trạng thái máy chủ (`state`) luôn thắng
// `result` trên URL (features/checkout/orderState.ts). Trang công khai: KHÔNG hiện tên, SĐT, địa chỉ người nhận. SĐT khách gõ
// chỉ nằm trong state của form và bị bỏ ngay khi tra xong; URL chỉ có mã đơn; mã tra đơn ở sessionStorage.

import { useRouter, useSearchParams } from "next/navigation";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { ApiError, USE_MOCK, getCatalog, lookupOrder, startCheckoutSession } from "@/lib/api";
import { formatTime } from "@/lib/format";
import { pickHotline } from "@/lib/phone";
import type { OrderLookupResult } from "@/lib/types";
import { getSiteInfo } from "@/features/site/api";
import type { SiteInfoResponse } from "@/features/site/types";
import ShopFrame from "@/components/ShopFrame";
import { useCart } from "@/components/CartContext";
import Banner from "@/components/ui/Banner";
import Button from "@/components/ui/Button";
import Dialog from "@/components/ui/Dialog";
import Skeleton from "@/components/ui/Skeleton";
import { contactTarget } from "@/components/shopLinks";
import { goToMockGateway, redirectToGateway } from "../gateway";
import { OPEN_FAILED_MESSAGE } from "../afterCreate";
import { clearLegacyContact, readLookupToken, removeLookupToken, saveLookupToken } from "../lookupToken";
import { normalizeVnPhone } from "../formRules";
import {
  effectiveState,
  isPaymentScreen,
  parsePaymentResult,
  screenFor,
  type OrderScreenKey,
} from "../orderState";
import { REPAY_POLL_MS, orderInstallPromptContext, repayWarning, requiresRepayConfirm } from "../gatewayReturn";
import { mergeOrderIntoCart } from "../reorder";
import AppReturnHint from "./AppReturnHint";
import ExpiredView from "./ExpiredView";
import LookupForm, { type LookupStatus } from "./LookupForm";
import OrderView from "./OrderView";
import PaymentShortView from "./PaymentShortView";
import PaymentView from "./PaymentView";
import PendingView from "./PendingView";
import s from "./OrderScreen.module.css";

const BANNER_KEY = "shop_paid_banner_dismissed";
// Mốc bắt đầu chờ tiền (D3): ưu tiên mốc máy chủ (`payment_pending_since`, lô 3b). Chỉ khi máy chủ chưa trả mốc thì dự phòng
// bằng mốc ghi trong phiên theo mã đơn, để tải lại trang không đếm lại từ 0.
const PENDING_KEY = "shop_pending_since_v1";

/** Mốc máy chủ đổi sang đồng hồ máy khách (bù lệch giờ bằng `server_now`); null nếu thiếu hoặc sai. */
function serverPendingStart(order: OrderLookupResult): number | null {
  const since = order.payment_pending_since ? Date.parse(order.payment_pending_since) : NaN;
  const serverNow = Date.parse(order.server_now);
  if (!Number.isFinite(since) || !Number.isFinite(serverNow)) return null;
  const waited = Math.max(0, serverNow - since);
  return Date.now() - waited;
}

function pendingStart(order: OrderLookupResult, fallbackOpenedAt?: string | null): number {
  const fromServer = serverPendingStart(order);
  if (fromServer !== null) return fromServer;
  const code = order.order_code;
  const fallbackMs = fallbackOpenedAt ? Date.parse(fallbackOpenedAt) : NaN;
  const defaultAt = Number.isFinite(fallbackMs) && fallbackMs <= Date.now() ? fallbackMs : Date.now();
  try {
    const raw = window.sessionStorage.getItem(PENDING_KEY);
    const v = raw ? (JSON.parse(raw) as { code?: string; at?: number }) : null;
    if (v && v.code === code && typeof v.at === "number" && v.at <= Date.now()) return v.at;
    window.sessionStorage.setItem(PENDING_KEY, JSON.stringify({ code, at: defaultAt }));
    return defaultAt;
  } catch {
    return defaultAt;
  }
}

function readDismissed(code: string): boolean {
  try {
    return window.sessionStorage.getItem(BANNER_KEY) === code;
  } catch {
    return false;
  }
}

function OrderSkeleton() {
  return (
    <div className={s.skeleton} aria-busy="true">
      <span className="visually-hidden" role="status">
        Đang tải đơn hàng
      </span>
      <Skeleton height={28} width="60%" radius="md" />
      <Skeleton height={140} radius="lg" />
      <Skeleton height={120} radius="lg" />
    </div>
  );
}

/** Chỗ giữ cho Suspense của trang. */
export function OrderFallback() {
  return (
    <ShopFrame header="sub" title="Tra cứu đơn hàng" footer="full" bottomNav installPrompt="off">
      <OrderSkeleton />
    </ShopFrame>
  );
}

export default function OrderScreen() {
  const params = useSearchParams();
  const router = useRouter();
  const cart = useCart();
  const code = (params.get("code") ?? "").trim().toUpperCase();
  const result = parsePaymentResult(params.get("result"));

  const [order, setOrder] = useState<OrderLookupResult | null>(null);
  const [phase, setPhase] = useState<"form" | "loading" | "loaded" | "error">(code ? "loading" : "form");
  const [lookupStatus, setLookupStatus] = useState<LookupStatus>("idle");
  const [formCode, setFormCode] = useState(code);
  const [formPhone, setFormPhone] = useState("");
  const [submitting, setSubmitting] = useState(false);
  const [info, setInfo] = useState<SiteInfoResponse | null>(null);

  const [expiredLocal, setExpiredLocal] = useState(false);
  const [now, setNow] = useState(() => Date.now());
  const pendingSince = useRef<number | null>(null);
  const loadedCode = useRef<string | null>(null);

  const [paying, setPaying] = useState(false);
  const [payError, setPayError] = useState<string | null>(params.get("pay") === "failed" ? OPEN_FAILED_MESSAGE : null);
  const [repayConfirmOpen, setRepayConfirmOpen] = useState(false);
  const [checkingPayment, setCheckingPayment] = useState(false);
  const redirectedToGateway = useRef(false);
  // Mốc mở cổng cục bộ trong bộ nhớ trang (shop-install-app S7): dự phòng cho `order.payment_pending_since` khi khách
  // quay về app mà `refresh()` chưa kịp xong hoặc lỗi mạng. Không lưu localStorage/sessionStorage, không đưa lên URL.
  const gatewayOpenedAt = useRef<string | null>(null);
  const [localGatewayOpenedAt, setLocalGatewayOpenedAt] = useState<string | null>(null);
  const codeEpoch = useRef(0);
  const inFlightReturnCount = useRef(0);
  const returnRefreshInFlight = useRef(false);
  const [returnRefreshing, setReturnRefreshing] = useState(false);
  const returnRefreshFailedRef = useRef(false);
  const [returnRefreshFailed, setReturnRefreshFailed] = useState(false);
  const [reordering, setReordering] = useState(false);
  const [leave, setLeave] = useState<"back" | "brand" | null>(null);
  const [expiredDialog, setExpiredDialog] = useState(true);
  const [dismissed, setDismissed] = useState(false);

  const resetGatewayTracking = useCallback(() => {
    codeEpoch.current += 1;
    inFlightReturnCount.current = 0;
    gatewayOpenedAt.current = null;
    setLocalGatewayOpenedAt(null);
    redirectedToGateway.current = false;
    setPaying(false);
    returnRefreshInFlight.current = false;
    setReturnRefreshing(false);
    returnRefreshFailedRef.current = false;
    setReturnRefreshFailed(false);
  }, []);

  useEffect(() => {
    let active = true;
    getSiteInfo()
      .then((v) => active && setInfo(v))
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  const hotline = useMemo(() => pickHotline(info?.seller?.phone, info?.confirmation_policy?.hotline), [info]);
  const confirmHours = useMemo(() => {
    if (!info?.confirm_call_notice) return null;
    const p = info.confirmation_policy;
    return (p?.enabled && p.working_hours) || info.confirm_call_hours || null;
  }, [info]);

  const accept = useCallback((res: OrderLookupResult) => {
    saveLookupToken(res.order_code, res.lookup_token);
    loadedCode.current = res.order_code;
    setOrder(res);
    setPhase("loaded");
  }, []);

  // Có mã đơn trên URL: tự tra bằng mã tra đơn đã lưu trong phiên. Không có mã tra đơn (hoặc hết hạn) thì hỏi SĐT, điền sẵn mã.
  useEffect(() => {
    clearLegacyContact();
    setFormCode(code);
    if (!code) {
      resetGatewayTracking();
      loadedCode.current = null;
      setOrder(null);
      setRepayConfirmOpen(false);
      setPhase("form");
      return;
    }
    if (loadedCode.current === code) return; // vừa tra bằng form, đã có đơn
    resetGatewayTracking();
    loadedCode.current = null;
    setOrder(null);
    setExpiredLocal(false);
    setExpiredDialog(true);
    setRepayConfirmOpen(false);
    pendingSince.current = null;
    const token = readLookupToken(code);
    if (!token) {
      setPhase("form");
      return;
    }
    let active = true;
    setPhase("loading");
    lookupOrder({ order_code: code, token })
      .then((res) => {
        if (!active) return;
        if (res) accept(res);
        else {
          removeLookupToken(code);
          setLookupStatus("not_found");
          setPhase("form");
        }
      })
      .catch((err) => {
        if (!active) return;
        if (err instanceof ApiError && err.status === 401) {
          removeLookupToken(code);
          setPhase("form");
        } else if (err instanceof ApiError && err.status === 429) {
          setLookupStatus("throttled");
          setPhase("form");
        } else {
          setPhase("error");
        }
      });
    return () => {
      active = false;
    };
  }, [code, accept, resetGatewayTracking]);

  useEffect(() => {
    setDismissed(code ? readDismissed(code) : false);
  }, [code]);

  const state = order ? (expiredLocal ? effectiveState(order.state, 0) : order.state) : null;
  const waitStarted = order && state === "awaiting_payment" && result === "success";
  if (waitStarted && pendingSince.current === null && order) pendingSince.current = pendingStart(order);

  const decision = order && state
    ? screenFor(
        {
          state,
          late_payment: order.late_payment,
          cancel_notice: order.cancel_notice,
          payment_pending_minutes: order.payment_pending_minutes,
        },
        result,
        { now, pendingSince: pendingSince.current }
      )
    : null;
  const screen: OrderScreenKey | null = decision?.screen ?? null;
  const fallbackOpenedAt = localGatewayOpenedAt ?? gatewayOpenedAt.current;
  const warning =
    order && state && screen
      ? repayWarning({ state, payment_pending_since: order.payment_pending_since }, screen, fallbackOpenedAt)
      : null;
  const hasRepayWarning = warning !== null;
  const canShowRepayDialog = screen === "payment" && state === "awaiting_payment" && order !== null;
  const mustConfirmRepay =
    order !== null &&
    state !== null &&
    requiresRepayConfirm({
      state,
      screen,
      paymentPendingSince: order.payment_pending_since,
      localOpenedAt: fallbackOpenedAt,
      refreshInFlight: returnRefreshing || returnRefreshInFlight.current,
      refreshFailed: returnRefreshFailed || returnRefreshFailedRef.current,
    });

  useEffect(() => {
    if (!canShowRepayDialog) setRepayConfirmOpen(false);
  }, [canShowRepayDialog]);

  // Đồng hồ giây chỉ chạy ở màn chờ tiền (để "Đã chờ" và ngưỡng 5 phút cập nhật).
  const pending = screen === "pending" || screen === "pending_slow";
  useEffect(() => {
    if (!pending) return;
    const id = window.setInterval(() => setNow(Date.now()), 1000);
    return () => window.clearInterval(id);
  }, [pending]);

  const refresh = useCallback(async (opts?: { fromReturn?: boolean }) => {
    const targetCode = code;
    const token = targetCode ? readLookupToken(targetCode) : null;
    if (!targetCode || !token) return;
    const trackReturn = Boolean(opts?.fromReturn);
    const epoch = codeEpoch.current;
    if (trackReturn) {
      inFlightReturnCount.current += 1;
      returnRefreshInFlight.current = true;
      setReturnRefreshing(true);
    }
    try {
      const res = await lookupOrder({ order_code: targetCode, token });
      if (epoch !== codeEpoch.current || loadedCode.current !== targetCode) return;
      returnRefreshFailedRef.current = false;
      setReturnRefreshFailed(false);
      if (res) accept(res);
    } catch {
      // Hỏi lại định kỳ lỗi: giữ màn, thử lại lần sau, không báo đỏ.
      if (trackReturn && epoch === codeEpoch.current && loadedCode.current === targetCode) {
        returnRefreshFailedRef.current = true;
        setReturnRefreshFailed(true);
      }
    } finally {
      if (trackReturn && epoch === codeEpoch.current) {
        inFlightReturnCount.current = Math.max(0, inFlightReturnCount.current - 1);
        if (inFlightReturnCount.current === 0) {
          returnRefreshInFlight.current = false;
          setReturnRefreshing(false);
        }
      }
    }
  }, [code, accept]);

  const checkPaymentNow = useCallback(async () => {
    if (checkingPayment) return;
    setCheckingPayment(true);
    try {
      await refresh();
    } finally {
      setCheckingPayment(false);
    }
  }, [checkingPayment, refresh]);

  // S7 Lớp 1: quay lại trang (chuyển sang visible hoặc khôi phục từ bfcache) thì tự kiểm lại trạng thái đơn và mở khoá nút nếu đang kẹt.
  useEffect(() => {
    function handleReturn(forceUnlock: boolean) {
      if (forceUnlock || redirectedToGateway.current) {
        redirectedToGateway.current = false;
        setPaying(false);
      }
      if (gatewayOpenedAt.current) {
        setLocalGatewayOpenedAt(gatewayOpenedAt.current);
      }
      if (loadedCode.current && loadedCode.current === code) {
        void refresh({ fromReturn: true });
      }
    }
    function onVisibilityChange() {
      if (document.visibilityState !== "visible") return;
      handleReturn(false);
    }
    function onPageShow(event: PageTransitionEvent) {
      if (!event.persisted) return;
      handleReturn(true);
    }
    document.addEventListener("visibilitychange", onVisibilityChange);
    window.addEventListener("pageshow", onPageShow);
    return () => {
      document.removeEventListener("visibilitychange", onVisibilityChange);
      window.removeEventListener("pageshow", onPageShow);
    };
  }, [code, refresh]);

  // S7 Lớp 2: màn D1 đã từng mở cổng thanh toán thì tự hỏi lại máy chủ mỗi 10 giây khi trang đang hiện.
  useEffect(() => {
    if (!hasRepayWarning) return;
    const id = window.setInterval(() => {
      if (document.visibilityState === "visible") void refresh();
    }, REPAY_POLL_MS);
    return () => window.clearInterval(id);
  }, [hasRepayWarning, refresh]);

  // Hỏi lại máy chủ theo nhịp của màn (D3 5 giây rồi 30 giây, D4 hộp thoại 5 giây).
  const pollMs = decision?.pollMs ?? null;
  useEffect(() => {
    if (!pollMs) return;
    const id = window.setInterval(() => void refresh(), pollMs);
    return () => window.clearInterval(id);
  }, [pollMs, refresh]);

  async function runLookup(opts: { code: string; phone: string }) {
    const c = opts.code.trim().toUpperCase();
    const p = opts.phone.trim();
    if (!c || !p) {
      setLookupStatus("missing");
      return;
    }
    setSubmitting(true);
    setLookupStatus("idle");
    try {
      const res = await lookupOrder({ order_code: c, phone: normalizeVnPhone(p) });
      if (!res) {
        setLookupStatus("not_found");
        return;
      }
      setFormPhone(""); // bỏ SĐT ngay khi tra xong
      if (loadedCode.current !== res.order_code) {
        resetGatewayTracking();
        setRepayConfirmOpen(false);
      }
      setExpiredLocal(false);
      setExpiredDialog(true);
      pendingSince.current = null;
      accept(res);
      if (c !== code) router.replace(`/shop/orders/?code=${encodeURIComponent(res.order_code)}`);
    } catch (err) {
      if (err instanceof ApiError && err.status === 429) setLookupStatus("throttled");
      else if (err instanceof ApiError && (err.status === 400 || err.status === 404)) setLookupStatus("not_found");
      else setLookupStatus("network");
    } finally {
      setSubmitting(false);
    }
  }

  async function pay() {
    if (!order || paying) return;
    setPaying(true);
    setPayError(null);
    try {
      const session = await startCheckoutSession(order.order_code);
      gatewayOpenedAt.current = new Date().toISOString();
      redirectedToGateway.current = true;
      if (USE_MOCK) goToMockGateway(order.order_code, Number(order.total_amount));
      else redirectToGateway(session);
      // Trình duyệt sắp điều hướng đi: giữ trạng thái "đang chuyển".
    } catch (err) {
      setPayError(
        err instanceof ApiError && err.status === 429
          ? "Bạn thao tác hơi nhanh. Đợi 1 phút rồi thử lại."
          : OPEN_FAILED_MESSAGE
      );
      setPaying(false);
      void refresh(); // đơn có thể đã hết giờ hoặc đã trả: máy chủ thắng
    }
  }

  async function reorder() {
    if (!order || reordering) return;
    setReordering(true);
    let items = null;
    try {
      items = (await getCatalog({ fresh: true })).items;
    } catch {
      items = null;
    }
    const lines = order.lines;
    cart.updateEntries((prev) => mergeOrderIntoCart(prev, lines, items));
    router.push("/shop/cart/");
  }

  function dismissBanner() {
    setDismissed(true);
    try {
      window.sessionStorage.setItem(BANNER_KEY, code);
    } catch {
      // bỏ qua
    }
  }

  const lookupProps = {
    code: formCode,
    phone: formPhone,
    onCodeChange: setFormCode,
    onPhoneChange: setFormPhone,
    onSubmit: () => void runLookup({ code: formCode, phone: formPhone }),
    loading: submitting,
    status: lookupStatus,
    hotline,
  };

  // ---- Khung theo màn ----
  const paymentFlow = screen !== null && isPaymentScreen(screen);
  const guardLeave = screen === "payment" || screen === "payment_retry";
  let frame: {
    header: "sub" | "checkout";
    title: string;
    footer: "full" | "compact";
    bottomNav: boolean;
    backHref?: string;
  } = { header: "sub", title: "Tra cứu đơn hàng", footer: "full", bottomNav: true };
  if (paymentFlow || pending) {
    frame = { header: "checkout", title: "Thanh toán", footer: "compact", bottomNav: false, backHref: "/shop/cart/" };
  } else if (order && screen) {
    frame = { header: "sub", title: `Đơn hàng ${order.order_code}`, footer: "full", bottomNav: true, backHref: "/shop/" };
  }

  let body;
  if (phase === "loading") {
    body = <OrderSkeleton />;
  } else if (phase === "error") {
    body = (
      <div className={s.narrow}>
        <Banner
          tone="crit"
          live="assertive"
          action={
            <Button size="sm" variant="secondary" onClick={() => window.location.reload()}>
              Thử lại
            </Button>
          }
        >
          Chưa tải được đơn. Thử lại.
        </Banner>
      </div>
    );
  } else if (phase === "form" || !order || !decision) {
    body = (
      <div className={s.narrow}>
        <h1 className={s.title}>Tra cứu đơn hàng</h1>
        <AppReturnHint phase="form" result={result} />
        <LookupForm {...lookupProps} />
        <section className={s.help} aria-labelledby="lookup-help">
          <h2 id="lookup-help" className={s.helpTitle}>
            Cần giúp?
          </h2>
          <Button variant="outline" href={contactTarget(hotline)}>
            {hotline ? `Gọi ${hotline}` : "Liên hệ chúng tôi"}
          </Button>
        </section>
      </div>
    );
  } else if (screen === "payment" || screen === "payment_retry" || screen === "expired_dialog") {
    body = (
      <div className={s.payPage}>
        <PaymentView
          order={order}
          mode={screen === "payment" ? "payment" : screen === "payment_retry" ? "retry" : "expired"}
          paying={paying}
          payError={payError}
          repayOpenedAt={warning?.openedAt ?? null}
          checkingPayment={checkingPayment}
          onCheckPayment={() => void checkPaymentNow()}
          appReturnHint={<AppReturnHint phase="loaded" result={result} />}
          onPay={() => {
            const needsConfirm =
              mustConfirmRepay ||
              requiresRepayConfirm({
                state: state ?? "",
                screen,
                paymentPendingSince: order.payment_pending_since,
                localOpenedAt: localGatewayOpenedAt ?? gatewayOpenedAt.current,
                refreshInFlight: returnRefreshing || returnRefreshInFlight.current,
                refreshFailed: returnRefreshFailed || returnRefreshFailedRef.current,
              });
            if (needsConfirm) setRepayConfirmOpen(true);
            else void pay();
          }}
          onExpire={() => {
            setExpiredLocal(true);
            void refresh();
          }}
          onReorder={() => void reorder()}
          reordering={reordering}
        />
      </div>
    );
  } else if (screen === "pending" || screen === "pending_slow") {
    body = (
      <>
        <AppReturnHint phase="loaded" result={result} layout="pending" />
        <PendingView
          orderCode={order.order_code}
          total={order.total_amount}
          waitedMs={pendingSince.current ? Math.max(0, now - pendingSince.current) : 0}
          slow={screen === "pending_slow"}
          hotline={hotline}
        />
      </>
    );
  } else if (screen === "expired_page") {
    body = (
      <>
        <AppReturnHint phase="loaded" result={result} layout="expired" />
        <ExpiredView
          orderCode={order.order_code}
          holdMinutes={order.hold_minutes}
          hotline={hotline}
          reordering={reordering}
          onReorder={() => void reorder()}
        />
      </>
    );
  } else if (screen === "payment_short") {
    body = (
      <>
        <AppReturnHint phase="loaded" result={result} layout="order" />
        <PaymentShortView order={order} hotline={hotline} lookup={lookupProps} />
      </>
    );
  } else {
    body = (
      <>
        <AppReturnHint phase="loaded" result={result} layout="order" />
        <OrderView
          order={order}
          decision={decision}
          hotline={hotline}
          confirmHours={confirmHours}
          returnReportHours={info?.policies?.return_report_hours ?? null}
          bannerDismissed={dismissed}
          onDismissBanner={dismissBanner}
          reordering={reordering}
          onReorder={() => void reorder()}
          lookup={lookupProps}
        />
      </>
    );
  }

  const holdUntil = order?.booked_expires_at ? formatTime(order.booked_expires_at) : null;
  const installPrompt = orderInstallPromptContext(screen, phase);

  return (
    <ShopFrame
      header={frame.header}
      title={frame.title}
      footer={frame.footer}
      bottomNav={frame.bottomNav}
      backHref={frame.backHref}
      installPrompt={installPrompt}
      onBack={guardLeave ? () => setLeave("back") : undefined}
      onBrandClick={
        guardLeave
          ? (e) => {
              e.preventDefault();
              setLeave("brand");
            }
          : undefined
      }
    >
      {body}

      {/* S7 Lớp 2: hỏi chắc trước khi mở cổng thanh toán lần nữa cho đơn đã từng mở cổng hoặc chưa kiểm xong khi quay về. */}
      <Dialog
        open={repayConfirmOpen && canShowRepayDialog}
        onClose={() => setRepayConfirmOpen(false)}
        title={order ? `Bạn chưa chuyển khoản cho đơn ${order.order_code}?` : "Bạn chưa chuyển khoản?"}
        description="Nếu bạn đã chuyển khoản, đừng mở cổng thanh toán lần nữa để tránh chuyển tiền hai lần."
        kind="alert"
        icon={{ name: "warning", tone: "warn" }}
        closeLabel="Đóng xác nhận thanh toán lại"
        busy={paying}
        actions={
          <>
            <Button
              size="lg"
              fullWidth
              data-autofocus
              disabled={paying}
              onClick={() => {
                if (!order) return;
                setRepayConfirmOpen(false);
                pendingSince.current = pendingStart(order, localGatewayOpenedAt ?? gatewayOpenedAt.current);
                setNow(Date.now());
                router.replace(`/shop/orders/?code=${encodeURIComponent(order.order_code)}&result=success`);
              }}
            >
              Tôi đã chuyển, chờ kiểm tra
            </Button>
            <Button
              size="lg"
              fullWidth
              variant="secondary"
              loading={paying}
              loadingText="Đang chuyển…"
              onClick={() => {
                setRepayConfirmOpen(false);
                void pay();
              }}
            >
              Tôi chưa chuyển, thanh toán
            </Button>
          </>
        }
      />

      {/* D6: rời trang thanh toán. Esc hoặc lớp phủ = ở lại. */}
      <Dialog
        open={leave !== null && guardLeave}
        onClose={() => setLeave(null)}
        title="Rời trang thanh toán?"
        description={
          order
            ? `Đơn ${order.order_code} vẫn được giữ${holdUntil ? ` tới hết ${holdUntil}` : ""}. Bạn có thể quay lại thanh toán từ Tra cứu đơn.`
            : undefined
        }
        kind="alert"
        icon={{ name: "info", tone: "info" }}
        closeLabel="Đóng, ở lại thanh toán"
        actions={
          <>
            <Button size="lg" fullWidth data-autofocus onClick={() => setLeave(null)}>
              Ở lại thanh toán
            </Button>
            <Button
              size="lg"
              fullWidth
              variant="secondary"
              onClick={() => {
                const to = leave === "brand" ? "/" : "/shop/cart/";
                setLeave(null);
                router.push(to);
              }}
            >
              Rời trang
            </Button>
          </>
        }
      />

      {/* D4: hết giờ giữ hàng khi đang xem. Không đóng bằng lớp phủ. */}
      <Dialog
        open={screen === "expired_dialog" && expiredDialog && order !== null}
        onClose={() => setExpiredDialog(false)}
        dismissible={false}
        title="Hết thời gian giữ hàng"
        description={
          order
            ? `Đơn ${order.order_code} đã tự huỷ sau ${order.hold_minutes} phút chưa thanh toán. Hàng đã trả lại kho, bạn chưa bị trừ tiền.`
            : undefined
        }
        footnote={
          <>
            Đã chuyển khoản rồi? Liên hệ {hotline ? <a href={contactTarget(hotline)}>{hotline}</a> : "Cá Về"}, Cá Về sẽ kiểm tra và gọi lại cho bạn.
          </>
        }
        kind="alert"
        icon={{ name: "hourglass", tone: "crit" }}
        closeLabel="Đóng thông báo hết giờ giữ hàng"
        actions={
          <>
            <Button size="lg" fullWidth data-autofocus loading={reordering} onClick={() => void reorder()}>
              Đặt lại đơn này
            </Button>
            <Button size="lg" fullWidth variant="secondary" href="/">
              Về trang chủ
            </Button>
          </>
        }
      />
    </ShopFrame>
  );
}
