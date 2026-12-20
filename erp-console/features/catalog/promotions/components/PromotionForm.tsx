"use client";

// Hộp "Đặt giá khuyến mãi" / "Sửa kỳ khuyến mãi" (CR-5, CR-6; 02b §3.6, §6.2):
// - Tạo mới: Giá khuyến mãi * · Từ ngày * · Tới ngày * (bắt buộc có ngày kết thúc, L2). Gọi `POST /preview/` có debounce
//   khi gõ để hiện mức giảm ("Giảm 50.000 đ, −25%"), câu nhắc giảm > 50% (CR-5-AC10, không chặn lưu), cảnh báo dưới giá vốn
//   CHỈ KHI phản hồi máy chủ có khoá `below_cost_warning === true` (CR-6-AC1..AC4), và báo trước Shop có gạch giá cũ không.
// - Sửa kỳ `running`: khoá `start_date`, chỉ cho hạ `sale_price` hoặc gia hạn `end_date` (CR-5-AC11, AC12).
// - Sửa kỳ `scheduled`: sửa tự do giá và ngày (CR-5-AC13). PATCH chỉ gửi trường đã đổi.

import { useEffect, useId, useMemo, useState } from "react";
import { todayInVietnam, vnd } from "@/shared/lib/format";
import { Field } from "@/shared/ui/form/Field";
import { FormAlert } from "@/shared/ui/form/FormAlert";
import { SummaryBlock, type SummaryRow } from "@/shared/ui/form/SummaryBlock";
import { primaryLabel, useSubmit } from "@/shared/ui/form/useSubmit";
import { Icon } from "@/shared/ui/Icon";
import { Modal } from "@/shared/ui/overlay/Modal";
import { CURRENCY_UNIT, priceInfo } from "../../catalogModel";
import type { CatalogItem } from "../../types";
import { createPromotion, previewPromotion, updatePromotion } from "../api";
import { PROMOTION_MSG as PM } from "../messages";
import {
  draftOfPromotion,
  emptyPromotionDraft,
  localEditSummaryOf,
  parseSalePrice,
  promotionDiscountSummary,
  promotionInputOf,
  promotionPatchOf,
  promotionWarningsOf,
  validatePromotionCreate,
  validatePromotionUpdate,
  type PromotionDraft,
  type PromotionErrors,
} from "../promotionModel";
import type { ItemPromotion, ItemPromotionPreview } from "../types";
import ps from "../promotions.module.css";

const PREVIEW_DEBOUNCE_MS = 280;

type Props = {
  item: CatalogItem;
  /** Không truyền = tạo mới; có = sửa kỳ `running` hoặc `scheduled`. */
  promotion?: ItemPromotion;
  onClose: () => void;
  onSaved: (saved: ItemPromotion, mode: "create" | "edit") => void;
};

export function PromotionForm({ item, promotion, onClose, onSaved }: Props) {
  const formId = useId();
  const today = useMemo(() => todayInVietnam(), []);
  const editing = promotion !== undefined;
  const isRunningEdit = promotion?.status === "running";

  const [draft, setDraft] = useState<PromotionDraft>(() =>
    promotion ? draftOfPromotion(promotion) : emptyPromotionDraft(today),
  );
  const [errs, setErrs] = useState<PromotionErrors>({});
  const [noChangeError, setNoChangeError] = useState<string | null>(null);
  const [preview, setPreview] = useState<ItemPromotionPreview | null>(null);
  const [previewLoading, setPreviewLoading] = useState(false);

  // Chỉ gọi `POST /preview/` khi tạo mới và các trường đã đủ dạng hợp lệ.
  useEffect(() => {
    if (editing) return;
    const price = parseSalePrice(draft.salePrice);
    const validDates =
      /^\d{4}-\d{2}-\d{2}$/.test(draft.startDate) &&
      /^\d{4}-\d{2}-\d{2}$/.test(draft.endDate) &&
      draft.startDate >= today &&
      draft.endDate >= draft.startDate;
    if (price.kind !== "ok" || !validDates) {
      setPreview(null);
      setPreviewLoading(false);
      return;
    }

    const ctrl = new AbortController();
    setPreviewLoading(true);
    const timer = setTimeout(() => {
      previewPromotion(
        {
          item: item.id,
          sale_price: price.digits,
          start_date: draft.startDate,
          end_date: draft.endDate,
        },
        ctrl.signal,
      )
        .then((res) => {
          if (!ctrl.signal.aborted) {
            setPreview(res);
            setPreviewLoading(false);
          }
        })
        .catch(() => {
          if (!ctrl.signal.aborted) {
            setPreview(null);
            setPreviewLoading(false);
          }
        });
    }, PREVIEW_DEBOUNCE_MS);

    return () => {
      clearTimeout(timer);
      ctrl.abort();
    };
  }, [editing, item.id, draft.salePrice, draft.startDate, draft.endDate, today]);

  const sub = useSubmit(
    async () => {
      if (promotion) {
        const patch = promotionPatchOf(promotion, draft);
        return updatePromotion(promotion.id, patch);
      }
      return createPromotion(promotionInputOf(item.id, draft));
    },
    {
      onSuccess: (saved) => onSaved(saved, editing ? "edit" : "create"),
    },
  );

  function setField<K extends keyof PromotionDraft>(key: K) {
    return (value: PromotionDraft[K]) => {
      setDraft((d) => ({ ...d, [key]: value }));
      if (errs[key]) setErrs((e) => ({ ...e, [key]: undefined }));
      if (noChangeError) setNoChangeError(null);
    };
  }

  const submit = () => {
    const found = promotion
      ? validatePromotionUpdate(promotion, draft, today)
      : validatePromotionCreate(draft, today);
    setErrs(found);
    if (Object.keys(found).length > 0) return;

    if (promotion) {
      const patch = promotionPatchOf(promotion, draft);
      if (Object.keys(patch).length === 0) {
        setNoChangeError(PM.noChanges);
        return;
      }
    }
    setNoChangeError(null);
    void sub.submit();
  };

  const activePreview = useMemo(() => {
    if (promotion) return localEditSummaryOf(promotion, draft);
    return preview;
  }, [promotion, draft, preview]);

  const warnings = useMemo(() => promotionWarningsOf(activePreview), [activePreview]);
  const discountText = useMemo(() => (activePreview ? promotionDiscountSummary(activePreview) : null), [activePreview]);
  const currentListPrice = priceInfo(item);

  const summaryRows: SummaryRow[] = [{ label: PM.summaryItem, value: item.name }];
  if (activePreview?.list_price) {
    summaryRows.push({ label: PM.summaryListPrice, value: vnd(activePreview.list_price), num: true });
  } else if (currentListPrice) {
    summaryRows.push({ label: PM.summaryListPrice, value: currentListPrice, num: true });
  }
  if (discountText) {
    summaryRows.push({ label: PM.summaryDiscount, value: discountText, num: true, strong: true });
  }
  if (activePreview) {
    summaryRows.push({
      label: PM.summaryShopDisplay,
      value: activePreview.compare_at_price
        ? PM.compareAtShown(vnd(activePreview.compare_at_price))
        : PM.compareAtHidden,
    });
  }
  if (isRunningEdit) {
    summaryRows.push({ label: PM.summaryEditRule, value: PM.runningEditRule });
  }

  const hasRenderedFieldError = Boolean(
    sub.fieldErrors.sale_price || sub.fieldErrors.start_date || sub.fieldErrors.end_date,
  );
  const topError =
    noChangeError ??
    sub.fieldErrors.item ??
    sub.fieldErrors.non_field_errors ??
    (!hasRenderedFieldError ? sub.error : null);

  const title = !promotion
    ? PM.formTitleCreate
    : isRunningEdit
      ? PM.formTitleEditRunning
      : PM.formTitleEditScheduled;
  const submitLabel = editing ? PM.submitSave : PM.submitCreate;

  return (
    <Modal
      title={title}
      onClose={onClose}
      busy={sub.submitting}
      footer={
        <>
          <button type="button" className="btn" onClick={onClose} disabled={sub.submitting}>
            {PM.cancel}
          </button>
          <button
            type="submit"
            form={formId}
            className="btn primary"
            disabled={sub.submitting}
            aria-busy={sub.submitting || undefined}
            data-testid="promotion-submit"
          >
            {sub.submitting ? (
              <>
                <Icon name="progress_activity" className="spin" />
                <span>{PM.busy}</span>
              </>
            ) : (
              primaryLabel(submitLabel, sub.failed)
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
        {topError && <FormAlert kind="error">{topError}</FormAlert>}
        {warnings.overHalf && <FormAlert kind="warn">{warnings.overHalf}</FormAlert>}
        {warnings.belowCost && <FormAlert kind="warn">{warnings.belowCost}</FormAlert>}

        <SummaryBlock label={PM.summaryLabel} rows={summaryRows} />

        {!editing && previewLoading && (
          <p className={ps.previewStatus} role="status" aria-live="polite">
            {PM.previewLoading}
          </p>
        )}

        <Field
          label={PM.fieldSalePrice}
          type="money"
          unit={CURRENCY_UNIT}
          required
          name="sale_price"
          value={draft.salePrice}
          onChange={setField("salePrice")}
          error={errs.salePrice ?? sub.fieldErrors.sale_price}
          autoFocus
        />

        <div className={ps.formRow}>
          <Field
            label={PM.fieldStartDate}
            type="date"
            required
            name="start_date"
            value={draft.startDate}
            onChange={setField("startDate")}
            disabled={isRunningEdit}
            error={errs.startDate ?? sub.fieldErrors.start_date}
          />
          <Field
            label={PM.fieldEndDate}
            type="date"
            required
            name="end_date"
            value={draft.endDate}
            onChange={setField("endDate")}
            error={errs.endDate ?? sub.fieldErrors.end_date}
          />
        </div>
      </form>
    </Modal>
  );
}
