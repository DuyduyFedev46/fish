"use client";

// Hộp "Kết thúc sớm khuyến mãi" (CR-5-AC14, AC15; L7; 02b §3.6.2):
// Bắt buộc chọn lý do ("Hết hàng" hoặc "Lý do khác"); chọn "Lý do khác" bắt buộc nhập ghi chú ≤ 200 ký tự,
// chặn dãy từ 9 chữ số liên tiếp (số điện thoại, số tài khoản). Nút chính màu đỏ vì thao tác không hoàn tác được.

import { useId, useState } from "react";
import { dateOnly, vnd } from "@/shared/lib/format";
import { RadioGroup } from "@/shared/ui/form/Choice";
import { Field } from "@/shared/ui/form/Field";
import { FormAlert } from "@/shared/ui/form/FormAlert";
import { SummaryBlock } from "@/shared/ui/form/SummaryBlock";
import { primaryLabel, useSubmit } from "@/shared/ui/form/useSubmit";
import { Icon } from "@/shared/ui/Icon";
import { Modal } from "@/shared/ui/overlay/Modal";
import type { CatalogItem } from "../../types";
import { endPromotion } from "../api";
import { PROMOTION_MSG as PM } from "../messages";
import { validateEndPromotion, type EndPromotionDraft, type EndPromotionErrors } from "../promotionModel";
import type { ItemPromotion, PromotionEndReason } from "../types";
import ps from "../promotions.module.css";

const REASON_OPTIONS: { value: PromotionEndReason; label: string }[] = [
  { value: "out_of_stock", label: PM.reasonOutOfStock },
  { value: "other", label: PM.reasonOther },
];

type Props = {
  item: CatalogItem;
  promotion: ItemPromotion;
  onClose: () => void;
  onDone: (updated: ItemPromotion) => void;
};

export function EndPromotionDialog({ item, promotion, onClose, onDone }: Props) {
  const formId = useId();
  const [draft, setDraft] = useState<EndPromotionDraft>({ endReason: "", endReasonNote: "" });
  const [errs, setErrs] = useState<EndPromotionErrors>({});

  const sub = useSubmit(
    async () =>
      endPromotion(promotion.id, {
        end_reason: draft.endReason as PromotionEndReason,
        end_reason_note: draft.endReasonNote.trim(),
      }),
    { onSuccess: onDone },
  );

  const submit = () => {
    const found = validateEndPromotion(draft);
    setErrs(found);
    if (Object.keys(found).length > 0) return;
    void sub.submit();
  };

  const hasFieldError = Boolean(sub.fieldErrors.end_reason || sub.fieldErrors.end_reason_note);

  return (
    <Modal
      title={PM.endDialogTitle}
      onClose={onClose}
      busy={sub.submitting}
      size="sm"
      footer={
        <>
          <button type="button" className="btn" onClick={onClose} disabled={sub.submitting}>
            {PM.back}
          </button>
          <button
            type="submit"
            form={formId}
            className="btn danger solid"
            disabled={sub.submitting}
            aria-busy={sub.submitting || undefined}
            data-testid="promotion-end-confirm"
          >
            {sub.submitting ? (
              <>
                <Icon name="progress_activity" className="spin" />
                <span>{PM.busy}</span>
              </>
            ) : (
              primaryLabel(PM.endConfirm, sub.failed)
            )}
          </button>
        </>
      }
    >
      <form
        id={formId}
        noValidate
        className={ps.form}
        onSubmit={(e) => {
          e.preventDefault();
          e.stopPropagation();
          if (!sub.submitting) submit();
        }}
      >
        {sub.error && !hasFieldError && <FormAlert kind="error">{sub.error}</FormAlert>}

        <SummaryBlock
          rows={[
            { label: PM.summaryItem, value: item.name },
            { label: PM.fieldSalePrice, value: vnd(promotion.sale_price), num: true },
            {
              label: PM.summaryPeriod,
              value: PM.periodRange(dateOnly(promotion.start_date), dateOnly(promotion.end_date)),
              num: true,
            },
          ]}
        />

        <p className={ps.consequence}>{PM.endDialogConsequence}</p>

        <RadioGroup
          label={PM.fieldEndReason}
          required
          name="end_reason"
          value={draft.endReason}
          onChange={(v) => {
            setDraft((d) => ({ ...d, endReason: v === "out_of_stock" || v === "other" ? v : "" }));
            if (errs.endReason) setErrs((e) => ({ ...e, endReason: undefined }));
          }}
          options={REASON_OPTIONS}
          error={errs.endReason ?? sub.fieldErrors.end_reason}
        />

        <Field
          as="textarea"
          label={PM.fieldEndReasonNote}
          required={draft.endReason === "other"}
          name="end_reason_note"
          value={draft.endReasonNote}
          onChange={(v) => {
            setDraft((d) => ({ ...d, endReasonNote: v }));
            if (errs.endReasonNote) setErrs((e) => ({ ...e, endReasonNote: undefined }));
          }}
          rows={3}
          maxLength={200}
          counter
          error={errs.endReasonNote ?? sub.fieldErrors.end_reason_note}
        />
      </form>
    </Modal>
  );
}
