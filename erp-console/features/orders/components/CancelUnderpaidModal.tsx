"use client";

// OS-2 (02b §4.4, §6.3) — hộp thoại "Huỷ và hoàn phần đã trả" cho đơn Giữ chỗ đã nhận một phần tiền:
// - Chọn lý do từ 4 nhãn cố định (§4.4), ghi chú tuỳ chọn (≤ 200 ký tự, BE chặn dãy số dài BR-GH-19).
// - Nêu rõ hậu quả: nhả hàng giữ cho đơn và lập phiếu hoàn {paid_total} chờ chuyển trả.
// - `request_id` (UUID) sinh một lần mỗi lần mở hộp để chống bấm đúp / gửi lại tạo phiếu hoàn trùng.
// - 409 PAYMENT_DUPLICATE_WARNING → báo đối chiếu sao kê ở Hàng chờ thanh toán trước khi huỷ.

import { useRef, useState } from "react";
import { vnd } from "@/shared/lib/format";
import { ApiError } from "@/shared/lib/http";
import { Field } from "@/shared/ui/form/Field";
import { FormAlert } from "@/shared/ui/form/FormAlert";
import { SummaryBlock } from "@/shared/ui/form/SummaryBlock";
import { useSubmit, type SubmitConflict } from "@/shared/ui/form/useSubmit";
import { cancelUnderpaidOrder } from "../api";
import { CANCEL_NOTE_MAX } from "../labels";
import { DUPLICATE_WARNING_CODE } from "../latePayment";
import { ORDERS_MSG as M } from "../messages";
import { UNDERPAID_CANCEL_REASONS } from "../orderDetailModel";
import { newRequestId } from "../refund";
import type { CancelUnderpaidResult, UnderpaidCancelReasonCode } from "../types";
import { ActionModal } from "./ActionModal";

const NOTE_RULE_CODE = "BR-GH-19";

type Props = {
  order: { id: number; code: string; total_amount: string; paid_total: string };
  onClose: () => void;
  onDone: (result: CancelUnderpaidResult) => void;
  onConflict: (conflict: SubmitConflict) => void;
};

export function CancelUnderpaidModal({ order, onClose, onDone, onConflict }: Props) {
  const [reason, setReason] = useState("");
  const [cancelNote, setCancelNote] = useState("");
  const [errs, setErrs] = useState<{ reason?: string; cancelNote?: string }>({});
  const requestId = useRef("");
  if (!requestId.current) requestId.current = newRequestId();

  const sub = useSubmit(
    async (): Promise<CancelUnderpaidResult | null> => {
      try {
        return await cancelUnderpaidOrder(order.id, {
          reason_code: reason as UnderpaidCancelReasonCode,
          cancel_note: cancelNote.trim(),
          request_id: requestId.current,
        });
      } catch (err) {
        if (err instanceof ApiError && err.status === 400 && err.code === NOTE_RULE_CODE) {
          setErrs({ cancelNote: err.message });
          return null;
        }
        if (err instanceof ApiError && err.status === 409 && err.code === DUPLICATE_WARNING_CODE) {
          throw new ApiError(M.cancelUnderpaidDuplicateAlert, 409, err.code);
        }
        throw err;
      }
    },
    { onSuccess: (res) => res && onDone(res) },
  );

  const handleSubmit = () => {
    if (!reason) {
      setErrs({ reason: M.cancelUnderpaidReasonMissing });
      return;
    }
    setErrs({});
    void sub.submit();
  };

  return (
    <ActionModal
      title={M.cancelUnderpaidTitle}
      onClose={onClose}
      submitting={sub.submitting}
      failed={sub.failed}
      error={sub.error}
      conflict={sub.conflict}
      onConflict={onConflict}
      submitLabel={M.cancelUnderpaidSubmit}
      busyLabel={M.cancelUnderpaidBusy}
      danger
      onSubmit={handleSubmit}
    >
      <FormAlert kind="warn">{M.cancelUnderpaidAlert(order.paid_total)}</FormAlert>
      <SummaryBlock
        rows={[
          { label: M.rowOrder, value: order.code, mono: true },
          { label: M.rowOrderTotal, value: vnd(order.total_amount), num: true },
          { label: M.rowPaidTotal, value: vnd(order.paid_total), num: true, strong: true },
        ]}
      />
      <Field
        as="select"
        label={M.cancelUnderpaidReasonLabel}
        required
        name="reason_code"
        value={reason}
        onChange={(v) => {
          setReason(v);
          if (errs.reason) setErrs((prev) => ({ ...prev, reason: undefined }));
        }}
        options={[
          { value: "", label: M.cancelUnderpaidReasonPlaceholder },
          ...UNDERPAID_CANCEL_REASONS.map((r) => ({ value: r.value, label: r.label })),
        ]}
        error={errs.reason ?? sub.fieldErrors.reason_code}
        disabled={sub.submitting}
        autoFocus
      />
      <Field
        as="textarea"
        label={M.cancelUnderpaidNoteLabel}
        name="cancel_note"
        value={cancelNote}
        onChange={(v) => {
          setCancelNote(v);
          if (errs.cancelNote) setErrs((prev) => ({ ...prev, cancelNote: undefined }));
        }}
        maxLength={CANCEL_NOTE_MAX}
        counter
        error={errs.cancelNote ?? sub.fieldErrors.cancel_note}
        disabled={sub.submitting}
      />
    </ActionModal>
  );
}
