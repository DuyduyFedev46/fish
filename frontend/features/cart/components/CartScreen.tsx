"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { getCatalog } from "@/lib/api";
import { getSiteInfo } from "@/features/site/api";
import { formatPriceVnd } from "@/lib/format";
import { formatQty, qtyToApiString } from "@/lib/quantity";
import type { CatalogItem } from "@/lib/types";
import ShopFrame from "@/components/ShopFrame";
import { useHotline } from "@/components/useHotline";
import ProductCard from "@/components/catalog/ProductCard";
import CartLine, { CartLineSkeleton } from "@/components/cart/CartLine";
import CartSummary from "@/components/cart/CartSummary";
import CheckoutSteps from "@/components/cart/CheckoutSteps";
import VoucherField from "@/components/cart/VoucherField";
import Icon from "@/components/ui/Icon";
import { BottomSheet } from "@/components/ui/Sheet";
import RemoveItemDialog from "@/components/cart/RemoveItemDialog";
import Banner from "@/components/ui/Banner";
import Button from "@/components/ui/Button";
import EmptyState from "@/components/ui/EmptyState";
import { focusSoon } from "@/components/ui/focusSoon";
import { useToast } from "@/components/ui/Toast";
import { useCart } from "@/components/CartContext";
import { itemHref, toCardItem } from "@/features/catalog/cardItem";
import { isComingSoon } from "@/features/catalog/catalogView";
import { groupIconOf } from "@/features/catalog/groupIcon";
import { qtyFixesToPersist, reconcileCart } from "../reconcile";
import { DELIVERY_ETA_TEXT } from "../deliveryEta";
import { useVoucher } from "../useVoucher";
import { capNoteOf, describeTermsFull, minOrderOf } from "../voucherView";
import s from "./CartScreen.module.css";

const NOTICE_ID = "cart-out-notice";

/** Giỏ hàng `/shop/cart/` (B1–B4): so giá và tồn với catalog, báo đổi giá, món hết, số lượng lẻ cũ. */
export default function CartScreen() {
  const router = useRouter();
  const toast = useToast();
  const cart = useCart();
  const { hotline } = useHotline();
  const [catalog, setCatalog] = useState<CatalogItem[] | null>(null);
  const [loadState, setLoadState] = useState<"loading" | "ready" | "error">("loading");
  const [retrying, setRetrying] = useState(false);
  const [adjustedNotice, setAdjustedNotice] = useState(false);
  const [holdMinutes, setHoldMinutes] = useState<number | null>(null);
  const [siteMinQtyKg, setSiteMinQtyKg] = useState<string | null>(null);
  const [pending, setPending] = useState<string | null>(null);
  const [live, setLive] = useState("");
  const headingRef = useRef<HTMLHeadingElement>(null);
  const focusNext = useRef<string | null | undefined>(undefined);
  const [voucherSheet, setVoucherSheet] = useState(false);

  const load = useCallback((fresh: boolean) => {
    return getCatalog({ fresh })
      .then((c) => {
        setCatalog(c.items);
        setLoadState("ready");
      })
      .catch(() => setLoadState("error"));
  }, []);

  useEffect(() => {
    load(true);
  }, [load]);

  // Số phút giữ hàng đọc từ cấu hình máy chủ, không viết cứng (DK4).
  useEffect(() => {
    let active = true;
    getSiteInfo()
      .then((info) => {
        const m = info?.policies?.hold_minutes;
        if (active && typeof m === "number" && m > 0) setHoldMinutes(m);
        const minKg = info?.policies?.min_qty_kg;
        if (active && typeof minKg === "string" && Number(minKg) > 0) setSiteMinQtyKg(minKg);
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  const result = useMemo(
    () => reconcileCart(cart.lines, loadState === "ready" ? catalog : null),
    [cart.lines, catalog, loadState]
  );

  // Số lượng lẻ từ Shop cũ: làm tròn lên mức hợp lệ, ghi lại và báo (AC6). Không tự xoá món.
  // GUI-12: chỉ ghi khi đã có catalog thật; đang tải hoặc lỗi mạng thì giữ nguyên giỏ đã lưu.
  useEffect(() => {
    if (!cart.ready) return;
    const fixes = qtyFixesToPersist(result, loadState === "ready");
    if (!fixes) return;
    const fixed = new Map(fixes);
    cart.updateEntries((prev) => prev.map((e) => ({ ...e, qty: fixed.get(e.item_code) ?? e.qty })));
    setAdjustedNotice(true);
  }, [cart.ready, result, cart, loadState]);

  // Sau khi bỏ một dòng: tiêu điểm về tên dòng kế tiếp, hết dòng thì về tiêu đề.
  useEffect(() => {
    if (focusNext.current === undefined) return;
    const code = focusNext.current;
    focusNext.current = undefined;
    const target = code ? document.querySelector<HTMLElement>(`[data-line-name="${CSS.escape(code)}"]`) : null;
    focusSoon(target ?? headingRef.current);
  }, [cart.lines]);

  const removeLine = useCallback(
    (code: string, name: string) => {
      const idx = cart.lines.findIndex((l) => l.item_code === code);
      const next = cart.lines[idx + 1] ?? cart.lines[idx - 1];
      focusNext.current = next ? next.item_code : null;
      cart.removeItem(code);
      setLive(`Đã bỏ ${name} khỏi giỏ`);
    },
    [cart]
  );

  // Mã giảm giá (3b): kiểm với các dòng còn hàng và đang mở bán; số giảm và tổng lấy từ máy chủ.
  const voucherItems = useMemo(
    () =>
      result.lines
        .filter((l) => l.status !== "out" && l.status !== "coming-soon")
        .map((l) => ({ item_code: l.entry.item_code, qty: qtyToApiString(l.qty) })),
    [result.lines]
  );
  const voucher = useVoucher(voucherItems, cart.ready && loadState !== "loading");

  const byCode = useMemo(() => new Map((catalog ?? []).map((i) => [i.item_code, i])), [catalog]);
  const quote = voucher.quote;
  const subtotal = quote ? quote.subtotal : String(result.subtotal);
  const total = quote ? quote.total_after : String(result.subtotal);
  const itemCount = result.lines.length;
  const available = itemCount - result.outCount;
  const pendingLine = pending ? result.lines.find((l) => l.entry.item_code === pending) : undefined;
  const minKgLabel = useMemo(() => {
    const fromCatalog = catalog?.find((i) => i.unit === "kg")?.min_qty;
    const fromLines = result.lines.find((l) => l.entry.unit === "kg")?.rule.minQty;
    const raw = Number(fromCatalog ?? siteMinQtyKg ?? fromLines ?? 0.5);
    return formatQty(Number.isFinite(raw) && raw > 0 ? raw : 0.5);
  }, [catalog, siteMinQtyKg, result.lines]);

  function focusVoucherRemove() {
    const buttons = Array.from(document.querySelectorAll<HTMLElement>("[data-voucher-remove]"));
    focusSoon(buttons.find((b) => b.offsetParent !== null) ?? null);
  }

  async function applyVoucher(code: string) {
    const res = await voucher.apply(code);
    if (!res) return;
    setVoucherSheet(false);
    toast.show({ message: `Đã áp mã ${res.code ?? code}`, tone: "success" });
    setLive(`Đã áp mã ${res.code ?? code}. Giảm ${formatPriceVnd(res.discount_amount)}.`);
    window.setTimeout(focusVoucherRemove, 260);
  }

  function removeVoucher() {
    const was = voucher.code;
    voucher.remove();
    setLive(`Đã bỏ mã ${was ?? ""}`.trim());
  }

  function closeVoucherSheet() {
    setVoucherSheet(false);
    voucher.clearError();
  }

  function proceed() {
    if (result.outCount > 0) {
      const first = result.lines.find((l) => l.status === "out" || l.status === "coming-soon");
      if (first) {
        focusSoon(document.querySelector<HTMLElement>(`[data-line-remove="${CSS.escape(first.entry.item_code)}"]`));
      }
      return;
    }
    // Ghi giá và đơn vị mới vào giỏ rồi sang bước nhận hàng.
    const synced = new Map(result.lines.map((l) => [l.entry.item_code, { price: l.unitPrice, unit: l.entry.unit }]));
    cart.updateEntries((prev) =>
      prev.map((e) => {
        const next = synced.get(e.item_code);
        return next ? { ...e, price: next.price, unit: next.unit } : e;
      })
    );
    router.push("/shop/checkout/");
  }

  // Gợi ý khi giỏ trống: một món kg còn hàng và một combo/hũ đang bán còn hàng.
  const suggestions = useMemo(() => {
    const items = (catalog ?? []).filter((i) => !isComingSoon(i) && i.stock_level !== "out");
    const simple = items.find((i) => i.item_type === "SIMPLE");
    const combo = items.find((i) => i.item_type === "BUNDLE");
    return [simple, combo].filter((x): x is CatalogItem => !!x);
  }, [catalog]);

  const ready = cart.ready;
  const voucherFailure = voucher.error ?? (voucher.dropped ? { kind: voucher.dropped.kind, result: voucher.dropped.result } : null);
  const minOrderAmount = minOrderOf(voucherFailure?.result);
  const voucherFieldProps = {
    appliedCode: voucher.code ?? undefined,
    checking: voucher.checking,
    // Sheet đang mở thì lỗi chỉ hiện trong sheet (B7), không lặp ở dòng bên dưới.
    error: voucherSheet ? undefined : voucherFailure?.kind,
    minOrderAmount,
    promoAmount: voucherFailure?.result?.auto_discount_amount ?? null,
    onApply: applyVoucher,
    onRemove: removeVoucher,
    onEdit: () => {
      voucher.clearError();
      voucher.clearDropped();
    },
    onRetry: () => void voucher.retry(),
  };
  const voucherFields = (
    <>
      <VoucherField
        variant="trigger-row"
        {...voucherFieldProps}
        onOpenSheet={() => {
          voucher.clearError();
          voucher.clearDropped();
          setVoucherSheet(true);
        }}
      />
      <VoucherField variant="inline" {...voucherFieldProps} />
    </>
  );
  const voucherTerms = quote?.terms ?? null;
  const voucherCapNote = capNoteOf(quote);
  const voucherNote =
    voucherCapNote || voucherTerms ? (
      <div className={s.voucherNoteGroup}>
        {voucherCapNote ? (
          <p className={s.voucherCapNote} data-testid="voucher-cap-note">
            {voucherCapNote}
          </p>
        ) : null}
        {voucherTerms ? <p className={s.voucherTerms}>{describeTermsFull(voucherTerms)}</p> : null}
      </div>
    ) : undefined;
  let main;
  if (!ready || (loadState === "loading" && cart.lines.length > 0)) {
    main = (
      <div aria-busy="true">
        <span className="visually-hidden" role="status">Đang tải giỏ hàng</span>
        <ul className={s.list}>
          <CartLineSkeleton count={Math.max(cart.lines.length, 2)} />
        </ul>
      </div>
    );
  } else if (cart.lines.length === 0) {
    main = (
      <div className={s.empty}>
        <EmptyState
          icon="cart"
          title="Giỏ hàng đang trống"
          description={`Mua tối thiểu ${minKgLabel} kg mỗi món, giá tính theo kg`}
          primaryAction={{ label: "Xem hàng đang có", href: "/shop/" }}
          framed={false}
        />
        {suggestions.length > 0 ? (
          <section className={s.suggest} aria-labelledby="cart-suggest">
            <h2 id="cart-suggest" className={s.suggestTitle}>Gợi ý cho bạn</h2>
            <div className={s.suggestGrid}>
              {suggestions.map((it) => (
                <ProductCard
                  key={it.item_code}
                  item={toCardItem(it)}
                  variant="grid"
                  href={itemHref(it.item_code)}
                  hotline={hotline}
                  quantityInCart={0}
                  onAdd={(qty) => {
                    if (it.price === null) return;
                    cart.addItem({ item_code: it.item_code, name: it.name, unit: it.unit, price: it.price }, qty);
                    toast.show({ message: `Đã thêm ${formatQty(qty)} ${it.unit} ${it.name} vào giỏ` });
                  }}
                />
              ))}
            </div>
          </section>
        ) : null}
      </div>
    );
  } else {
    main = (
      <div className={s.layout}>
        <div className={s.listCol}>
          {loadState === "error" ? (
            <div className={s.banner}>
              <Banner
                tone="warn"
                live="polite"
                action={
                  <Button
                    variant="secondary"
                    size="sm"
                    loading={retrying}
                    onClick={async () => {
                      setRetrying(true);
                      await load(true);
                      setRetrying(false);
                    }}
                  >
                    Thử lại
                  </Button>
                }
              >
                Chưa cập nhật được giá. Thử lại
              </Banner>
            </div>
          ) : null}
          {result.priceChangedCount > 0 || result.outCount > 0 ? (
            <div className={s.banner}>
              <Banner tone="warn" title="Giỏ hàng có thay đổi từ lần trước" />
            </div>
          ) : null}
          {adjustedNotice ? (
            <div className={s.banner}>
              <Banner tone="info" live="polite">
                Số lượng đã chỉnh theo mức bán
              </Banner>
            </div>
          ) : null}
          <ul className={s.list} aria-label="Các món trong giỏ">
            {result.lines.map((l) => {
              const it = byCode.get(l.entry.item_code);
              return (
                <CartLine
                  key={l.entry.item_code}
                  line={{
                    itemCode: l.entry.item_code,
                    name: l.entry.name,
                    unit: l.entry.unit,
                    qty: l.qty,
                    unitPrice: l.unitPrice,
                    previousUnitPrice: l.previousUnitPrice,
                    compareAtUnitPrice: l.compareAtUnitPrice,
                    image: it?.image,
                    group: groupIconOf(
                      it?.group.slug ?? "",
                      it?.item_type ?? (l.entry.unit !== "kg" ? "BUNDLE" : "SIMPLE")
                    ),
                    minQty: l.rule.minQty,
                    qtyStep: l.rule.step,
                  }}
                  status={l.status}
                  href={itemHref(l.entry.item_code)}
                  hotline={hotline}
                  onChangeQty={(q) => {
                    cart.setQty(l.entry.item_code, q);
                    setLive(`Đã cập nhật ${l.entry.name}: ${formatQty(q)} ${l.entry.unit}`);
                  }}
                  onRequestRemove={() => setPending(l.entry.item_code)}
                  onRemoveNow={() => removeLine(l.entry.item_code, l.entry.name)}
                />
              );
            })}
          </ul>
          <p className={s.rule}>Mua tối thiểu {minKgLabel} kg mỗi món.</p>
          <p className={s.eta} data-testid="delivery-eta">
            <Icon name="truck" size={16} />
            <span>{DELIVERY_ETA_TEXT}</span>
          </p>
          <div className={s.deskNote}>
            {holdMinutes ? <p>Hàng được giữ {holdMinutes} phút sau khi đặt. Khi còn nằm trong giỏ, hàng chưa được giữ.</p> : null}
            <Link href="/shop/">Mua thêm hàng khác</Link>
          </div>
        </div>
        <div className={s.summaryCol}>
          <CartSummary
            context="cart"
            itemCount={itemCount}
            availableCount={available}
            subtotal={subtotal}
            total={total}
            discount={quote && voucher.code ? { code: voucher.code, amount: quote.discount_amount } : undefined}
            voucher={{ field: voucherFields, note: voucherNote }}
            notice={
              result.outCount > 0
                ? {
                    id: NOTICE_ID,
                    text:
                      result.comingSoonCount === 0
                        ? "Bỏ món đã hết để đặt hàng."
                        : result.comingSoonCount === result.outCount
                          ? "Bỏ món chưa nhận đặt để đặt hàng."
                          : "Bỏ món đã hết hoặc chưa nhận đặt để đặt hàng.",
                  }
                : undefined
            }
            cta={{
              label: "Tiếp tục: nhập thông tin nhận hàng",
              labelDesktop: "Tiếp tục",
              onClick: proceed,
            }}
          />
        </div>
      </div>
    );
  }

  return (
    <ShopFrame header="sub" title={cart.ready ? `Giỏ hàng (${cart.lines.length})` : "Giỏ hàng"} showCart={false} desktopHeader="compact" footer="compact" bottomNav={false} backHref="/shop/">
      <div className={s.page}>
        <div className={s.head}>
          <h1 ref={headingRef} tabIndex={-1} className={s.title}>
            Giỏ hàng{cart.lines.length > 0 ? <span className={s.count}> ({cart.lines.length})</span> : null}
          </h1>
          <CheckoutSteps current={1} />
        </div>
        {main}
      </div>
      <div className="visually-hidden" role="status" aria-live="polite">
        {live}
      </div>
      <BottomSheet open={voucherSheet} onClose={closeVoucherSheet} title="Mã giảm giá" initialFocus="first-action" closeLabel="Đóng ô nhập mã">
        <VoucherField
          variant="sheet"
          {...voucherFieldProps}
          error={voucher.error?.kind}
          minOrderAmount={minOrderOf(voucher.error?.result)}
        />
      </BottomSheet>
      <RemoveItemDialog
        item={
          pendingLine
            ? { name: pendingLine.entry.name, unit: pendingLine.entry.unit, minQty: pendingLine.rule.minQty }
            : null
        }
        onKeep={() => setPending(null)}
        onRemove={() => {
          if (pendingLine) removeLine(pendingLine.entry.item_code, pendingLine.entry.name);
          setPending(null);
        }}
      />
    </ShopFrame>
  );
}
