"use client";

// Khối "Cần chú ý" của Tổng quan (ED-08-AC3 / D1; CS-15-AC6; OS-2-AC3): các dòng việc quá hạn từ /api/dashboard/attention/ (mỗi dòng bấm sang
// màn xử lý; riêng `underpaid_held` liệt kê tối đa 10 đơn thiếu tiền quá giờ bên dưới, bấm mở chi tiết đơn), dòng đề xuất AI (có cổng, xem AiProposalsRow),
// rồi các lô cận hạn từ dashboard/summary.
// Lỗi RIÊNG của khối này (CS-15-AC6): báo "Chưa tải được" + Thử lại, phần còn lại của màn vẫn hiện. 403 = người này không có việc
// nào để báo (vd chỉ có quyền xem tổng quan) nên coi như trống, không phải lỗi. Chỉ mã đơn và tiền, không có tên/SĐT khách (bất biến 9).
// Giữ data-attention="<khoá>" trên từng dòng (e2e bám vào).

import Link from "next/link";
import { useAuth } from "@/features/auth/components/AuthProvider";
import { ApiError } from "@/shared/lib/http";
import { kg } from "@/shared/lib/format";
import { useResource } from "@/shared/lib/useResource";
import { Icon } from "@/shared/ui/Icon";
import { getDashboardAttention } from "../api";
import type { ExpiryAlert } from "../types";
import { attentionRows, expiryLine, underpaidHeldRows } from "../view";
import { AiProposalsRow } from "./AiProposalsRow";
import s from "../overview.module.css";

// Lô 17a (A2): `alerts[].id` là pk lô → dòng cận hạn mở thẳng trang chi tiết lô. Thiếu `id` (BE cũ) thì về danh sách lọc "Cận hạn".
const NEAR_EXPIRY_HREF = "/inventory/?status=NEAR_EXPIRY";
const alertHref = (a: ExpiryAlert) => (typeof a.id === "number" ? `/inventory/detail/?id=${a.id}` : NEAR_EXPIRY_HREF);

function ExpiryRows({ alerts }: { alerts: ExpiryAlert[] }) {
  return (
    <>
      {alerts.map((a) => {
        const crit = a.days_left <= 1;
        return (
          <li key={a.batch_id} data-attention="near_expiry_batch">
            <Link href={alertHref(a)} className={`${s.row}${crit ? ` ${s.rowCrit}` : ""}`}>
              <Icon name={crit ? "error" : "schedule"} className={s.rowIc} />
              <span className={s.code}>{a.batch_id}</span>
              <span className={s.rowMain}>{a.item}</span>
              <span className={s.rowMeta}>
                {expiryLine(a.days_left)} · Tồn {kg(a.qty)}
              </span>
              <Icon name="arrow_forward" className={s.rowGo} />
            </Link>
          </li>
        );
      })}
    </>
  );
}

export function AttentionBlock({ alerts, asOf }: { alerts: ExpiryAlert[]; asOf?: string | null }) {
  const { me } = useAuth();
  const res = useResource(me ? `dashboard-attention:${me.id}` : null, getDashboardAttention);
  const forbidden = res.error instanceof ApiError && res.error.status === 403;
  const failed = res.data === undefined && !!res.error && !res.loading && !forbidden;
  const loading = res.data === undefined && !res.error;
  const rows = res.data ? attentionRows(res.data) : [];
  const heldOrders = res.data ? underpaidHeldRows(res.data, asOf) : [];

  return (
    <>
      {loading && (
        <p className={s.busy} role="status">
          Đang kiểm tra đầu việc…
        </p>
      )}
      {failed && (
        <div className={s.inlineErr} role="alert">
          <Icon name="error" />
          <span>Chưa tải được thông tin việc cần chú ý.</span>
          <button type="button" className="btn" onClick={() => void res.reload()}>
            Thử lại
          </button>
        </div>
      )}
      <ul className={s.list}>
        {rows.map((r) => (
          <li key={r.key} data-attention={r.key}>
            <Link href={r.href} className={`${s.row}${r.crit ? ` ${s.rowCrit}` : ""}`}>
              <Icon name={r.crit ? "error" : "schedule"} className={s.rowIc} />
              <span className={s.rowMain}>
                <b>{r.count}</b> {r.label}
              </span>
              <Icon name="arrow_forward" className={s.rowGo} />
            </Link>
            {r.key === "underpaid_held" && heldOrders.length > 0 && (
              <ul className={s.subList}>
                {heldOrders.map((item) => (
                  <li key={item.orderId} data-underpaid-held-item={item.orderCode}>
                    <Link href={item.href} className={s.subRow}>
                      <span className={s.subText}>
                        <span className={s.code}>{item.orderCode}</span>
                        {" · "}
                        <span>{item.missingText}</span>
                        {" · "}
                        <span className={item.urgent ? s.over : s.rowMeta}>{item.overdueText}</span>
                      </span>
                      <Icon name="arrow_forward" className={s.rowGo} />
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </li>
        ))}
        <AiProposalsRow />
        <ExpiryRows alerts={alerts} />
      </ul>
      {res.data !== undefined && rows.length === 0 && (
        <p className={s.calm}>
          <Icon name="check_circle" />
          Không có việc gọi hoặc tem bị quá hạn.
        </p>
      )}
      {alerts.length === 0 && (
        <p className={s.calm}>
          <Icon name="check_circle" />
          Không có lô cận hạn.
        </p>
      )}
    </>
  );
}
