"use client";

// Dải trạng thái nhận đơn Shop ở Tổng quan (OS-1, BR-BH-37, 02b §6.1 & §6.2):
// - Gọi riêng GET /api/sales/shop-ordering/; lỗi hoặc đang tải lần đầu thì ẩn dải, không làm hỏng màn Tổng quan.
// - Đang nhận đơn: người có quyền (`can_toggle`) thấy dòng nhỏ "Shop đang nhận đơn" + nút phụ "Tạm ngưng nhận đơn"; vai khác không hiện gì.
// - Đang tạm ngưng: mọi vai vào Tổng quan thấy dải cảnh báo (`role="status"`) kèm giờ Việt Nam và lý do; người có quyền có thêm nút "Mở lại nhận đơn".
// - Lý do tạm ngưng chọn từ danh sách cố định (không ô chữ tự do — OS-1-AC6, bất biến 9).

import { useId, useState } from "react";
import { useAuth } from "@/features/auth/components/AuthProvider";
import { ApiError } from "@/shared/lib/http";
import { useResource } from "@/shared/lib/useResource";
import { FormAlert } from "@/shared/ui/form/FormAlert";
import { primaryLabel, useSubmit } from "@/shared/ui/form/useSubmit";
import { Icon } from "@/shared/ui/Icon";
import { Modal } from "@/shared/ui/overlay/Modal";
import { useToast } from "@/shared/ui/overlay/Toast";
import { getShopOrderingStatus, pauseShopOrdering, resumeShopOrdering, shopOrderingKey } from "../api";
import type { ShopOrderingReason, ShopOrderingStatus } from "../types";
import { DEFAULT_SHOP_PAUSE_REASONS, shopOrderingBannerText } from "../view";
import s from "../overview.module.css";

const FORBIDDEN_TOGGLE_MSG = "Bạn không có quyền tạm ngưng nhận đơn.";
const ALREADY_IN_STATE_MSG = "Shop đã ở trạng thái này rồi.";

function PauseShopModal({
  reasons,
  onClose,
  onDone,
  onForbidden,
}: {
  reasons: readonly ShopOrderingReason[];
  onClose: () => void;
  onDone: (result: ShopOrderingStatus) => void;
  onForbidden: () => void;
}) {
  const formId = useId();
  const [reasonCode, setReasonCode] = useState("");
  const sub = useSubmit(
    async (): Promise<ShopOrderingStatus | null> => {
      try {
        return await pauseShopOrdering(reasonCode);
      } catch (err) {
        if (err instanceof ApiError && err.status === 403) {
          onForbidden();
          return null;
        }
        throw err;
      }
    },
    {
      onSuccess: (res) => {
        if (res) onDone(res);
      },
    },
  );

  return (
    <Modal
      title="Tạm ngưng nhận đơn Shop?"
      onClose={onClose}
      busy={sub.submitting}
      size="sm"
      footer={
        <>
          <button type="button" className="btn" onClick={onClose} disabled={sub.submitting}>
            Thôi
          </button>
          <button
            type="submit"
            form={formId}
            className="btn danger solid"
            disabled={sub.submitting || !reasonCode}
            aria-busy={sub.submitting || undefined}
          >
            {sub.submitting ? (
              <>
                <Icon name="progress_activity" className="spin" />
                <span>Đang tạm ngưng…</span>
              </>
            ) : (
              primaryLabel("Tạm ngưng", sub.failed)
            )}
          </button>
        </>
      }
    >
      <form
        id={formId}
        noValidate
        className={s.modalForm}
        onSubmit={(e) => {
          e.preventDefault();
          if (!sub.submitting && reasonCode) void sub.submit();
        }}
      >
        {sub.error && <FormAlert>{sub.error}</FormAlert>}
        <p className={s.modalHint}>Khách vẫn xem được hàng nhưng chưa đặt được đơn mới. Đơn đã đặt vẫn chạy như thường.</p>
        <fieldset className={s.reasonSet} aria-required="true">
          <legend className={s.reasonLegend}>
            Lý do tạm ngưng
            <span className={s.req} aria-hidden="true">
              {" "}
              *
            </span>
          </legend>
          {reasons.map((r, idx) => (
            <label key={r.code} className="check-row">
              <input
                type="radio"
                name="reason_code"
                value={r.code}
                checked={reasonCode === r.code}
                disabled={sub.submitting}
                onChange={() => setReasonCode(r.code)}
                data-autofocus={idx === 0 ? "" : undefined}
              />
              <span>{r.label}</span>
            </label>
          ))}
        </fieldset>
      </form>
    </Modal>
  );
}

function ResumeShopModal({
  onClose,
  onDone,
  onForbidden,
}: {
  onClose: () => void;
  onDone: (result: ShopOrderingStatus) => void;
  onForbidden: () => void;
}) {
  const sub = useSubmit(
    async (): Promise<ShopOrderingStatus | null> => {
      try {
        return await resumeShopOrdering();
      } catch (err) {
        if (err instanceof ApiError && err.status === 403) {
          onForbidden();
          return null;
        }
        throw err;
      }
    },
    {
      onSuccess: (res) => {
        if (res) onDone(res);
      },
    },
  );

  return (
    <Modal
      title="Mở lại nhận đơn?"
      onClose={onClose}
      busy={sub.submitting}
      size="sm"
      footer={
        <>
          <button type="button" className="btn" onClick={onClose} disabled={sub.submitting}>
            Thôi
          </button>
          <button
            type="button"
            className="btn primary"
            onClick={() => void sub.submit()}
            disabled={sub.submitting}
            aria-busy={sub.submitting || undefined}
            data-autofocus=""
          >
            {sub.submitting ? (
              <>
                <Icon name="progress_activity" className="spin" />
                <span>Đang mở lại…</span>
              </>
            ) : (
              primaryLabel("Mở lại", sub.failed)
            )}
          </button>
        </>
      }
    >
      <div className={s.modalForm}>
        {sub.error && <FormAlert>{sub.error}</FormAlert>}
        <p className={s.modalHint}>Khách đặt được ngay.</p>
      </div>
    </Modal>
  );
}

export function ShopOrderingBanner() {
  const { me } = useAuth();
  const toast = useToast();
  const res = useResource(me ? shopOrderingKey(me.id) : null, getShopOrderingStatus);
  const [modal, setModal] = useState<"pause" | "resume" | null>(null);

  if (!res.data || (res.error != null && res.data === undefined)) return null;
  const data = res.data;
  const reasons = data.reasons?.length ? data.reasons : DEFAULT_SHOP_PAUSE_REASONS;

  const handleDone = (next: ShopOrderingStatus, successMessage: string) => {
    setModal(null);
    if (next.changed === false) {
      toast.warn(ALREADY_IN_STATE_MSG);
    } else {
      toast.success(successMessage);
    }
    void res.reload();
  };

  const handleForbidden = () => {
    setModal(null);
    toast.error(FORBIDDEN_TOGGLE_MSG);
    void res.reload();
  };

  if (!data.is_paused && !data.can_toggle) {
    return null;
  }

  return (
    <>
      {data.is_paused ? (
        <div className={s.orderingPaused} role="status" data-testid="shop-ordering-banner" data-paused="true">
          <div className={s.orderingInfo}>
            <Icon name="warning" className={s.orderingWarnIc} />
            <span className={s.orderingPausedText}>{shopOrderingBannerText(data)}</span>
          </div>
          {data.can_toggle && (
            <button type="button" className="btn primary" onClick={() => setModal("resume")}>
              Mở lại nhận đơn
            </button>
          )}
        </div>
      ) : (
        <div className={s.orderingIdle} data-testid="shop-ordering-banner" data-paused="false">
          <div className={s.orderingInfo}>
            <Icon name="check_circle" className={s.orderingOkIc} />
            <span>Shop đang nhận đơn</span>
          </div>
          <button type="button" className="btn" onClick={() => setModal("pause")}>
            Tạm ngưng nhận đơn
          </button>
        </div>
      )}

      {modal === "pause" && (
        <PauseShopModal
          reasons={reasons}
          onClose={() => setModal(null)}
          onForbidden={handleForbidden}
          onDone={(next) => handleDone(next, "Đã tạm ngưng nhận đơn Shop.")}
        />
      )}
      {modal === "resume" && (
        <ResumeShopModal
          onClose={() => setModal(null)}
          onForbidden={handleForbidden}
          onDone={(next) => handleDone(next, "Đã mở lại nhận đơn Shop.")}
        />
      )}
    </>
  );
}
