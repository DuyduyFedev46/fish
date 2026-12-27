"use client";

import Button from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import { cx } from "@/components/ui/cx";
import { useToast } from "@/components/ui/Toast";
import { contactTarget } from "@/components/shopLinks";
import { formatPriceVnd, formatTimeDayVn } from "@/lib/format";
import type { OrderLookupResult } from "@/lib/types";
import LookupForm, { type LookupFormProps } from "./LookupForm";
import OrderLines from "./OrderLines";
import OrderStatusBadge from "./OrderStatusBadge";
import s from "./PaymentShortView.module.css";

export interface PaymentShortViewProps {
  order: OrderLookupResult;
  hotline?: string;
  lookup: Omit<LookupFormProps, "idPrefix">;
}

function hasMoneyValue(value: string | undefined): value is string {
  return typeof value === "string" && value.trim() !== "" && Number.isFinite(Number(value));
}

/**
 * Trang đơn state `payment_short` (OS-2, BR-BH-03 sửa, 02b §4.6 & §6.4 C):
 * Đơn BOOKED đã có tiền về nhưng còn thiếu và quá giờ giữ hàng — vẫn giữ hàng cho khách.
 * Không đồng hồ đếm ngược, không mã QR/cổng thanh toán, không dữ liệu cá nhân người nhận.
 */
export default function PaymentShortView({ order, hotline, lookup }: PaymentShortViewProps) {
  const toast = useToast();
  const call = contactTarget(hotline);
  const discount =
    order.discount.source && order.discount.code
      ? { code: order.discount.code, amount: order.discount.amount }
      : undefined;
  const hasPaidTotal = hasMoneyValue(order.paid_total);
  const hasMissing = hasMoneyValue(order.missing);

  async function copyCode() {
    try {
      await navigator.clipboard.writeText(order.order_code);
      toast.show({ message: "Đã sao chép" });
    } catch {
      toast.show({ message: "Chưa sao chép được, bạn chép mã đơn bằng tay nhé" });
    }
  }

  return (
    <div className={s.page}>
      <section className={s.hero} aria-labelledby="payment-short-title">
        <span className={s.iconBox} aria-hidden="true">
          <Icon name="warning" size={28} />
        </span>
        <OrderStatusBadge state={order.state} label={order.status_label} />
        <h1 id="payment-short-title" className={s.title}>
          Cá Về đã nhận một phần tiền
        </h1>
        <p className={s.description}>
          {hasMissing ? (
            <>
              Đơn còn thiếu <strong className="num">{formatPriceVnd(order.missing)}</strong>.{" "}
            </>
          ) : null}
          Hàng vẫn được giữ cho bạn. Cá Về sẽ gọi để hướng dẫn chuyển bù hoặc hoàn lại phần đã chuyển.
          {hotline ? (
            <>
              {" "}
              Cần gấp, gọi <a href={call}>{hotline}</a>.
            </>
          ) : null}
        </p>
      </section>

      <section className={s.block} aria-labelledby="payment-short-summary-title">
        <div className={s.metaHead}>
          <div className={s.metaLeft}>
            <h2 id="payment-short-summary-title" className={s.blockTitle}>
              Đơn hàng <span className={cx(s.codePill, "num")}>{order.order_code}</span>
            </h2>
            {order.placed_at ? <p className={s.placed}>Đặt lúc {formatTimeDayVn(order.placed_at)}</p> : null}
          </div>
          <Button variant="ghost" size="sm" iconStart={<Icon name="copy" size={16} />} onClick={copyCode}>
            Sao chép mã đơn
          </Button>
        </div>
        <dl className={s.facts}>
          <div>
            <dt>Tổng tiền đơn</dt>
            <dd className="num">{formatPriceVnd(order.total_amount)}</dd>
          </div>
          {hasPaidTotal ? (
            <div>
              <dt>Đã nhận</dt>
              <dd className="num">{formatPriceVnd(order.paid_total)}</dd>
            </div>
          ) : null}
          {hasMissing ? (
            <div className={s.missingRow}>
              <dt>Còn thiếu</dt>
              <dd className={cx(s.missingAmount, "num")}>{formatPriceVnd(order.missing)}</dd>
            </div>
          ) : null}
        </dl>
      </section>

      <OrderLines
        title="Món trong đơn"
        variant="order"
        lines={order.lines}
        total={order.total_amount}
        totalLabel="Tổng tiền đơn"
        discount={discount}
        headingId="order-lines-title"
      />

      <div className={s.actions}>
        <Button size="lg" fullWidth href={call} iconStart={<Icon name="phone" size={18} />}>
          {hotline ? `Gọi ${hotline}` : "Liên hệ chúng tôi"}
        </Button>
        <Button size="lg" fullWidth variant="secondary" href="/shop/">
          Tiếp tục mua
        </Button>
      </div>

      <section className={s.block} aria-labelledby="order-other-title">
        <h2 id="order-other-title" className={s.blockTitle}>
          Tra đơn khác
        </h2>
        <LookupForm idPrefix="other" {...lookup} />
      </section>
    </div>
  );
}
