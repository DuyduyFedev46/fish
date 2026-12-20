"use client";

// Hộp xác nhận "Huỷ kỳ khuyến mãi sắp chạy" (CR-5-AC13; 02b §3.6.2):
// Chỉ dành cho kỳ `scheduled`. Bản ghi không bị xoá mà chuyển sang trạng thái "Đã huỷ" (bất biến 3).

import { dateOnly, vnd } from "@/shared/lib/format";
import { SummaryBlock } from "@/shared/ui/form/SummaryBlock";
import { ConfirmModal } from "@/shared/ui/overlay/ConfirmModal";
import type { CatalogItem } from "../../types";
import { cancelPromotion } from "../api";
import { PROMOTION_MSG as PM } from "../messages";
import type { ItemPromotion } from "../types";
import ps from "../promotions.module.css";

type Props = {
  item: CatalogItem;
  promotion: ItemPromotion;
  onClose: () => void;
  onDone: (updated: ItemPromotion) => void;
};

export function CancelPromotionDialog({ item, promotion, onClose, onDone }: Props) {
  return (
    <ConfirmModal
      title={PM.cancelDialogTitle}
      confirmLabel={PM.cancelConfirm}
      backLabel={PM.back}
      busyLabel={PM.busy}
      danger
      noun={PM.promotionNoun}
      run={() => cancelPromotion(promotion.id)}
      onDone={onDone}
      onClose={onClose}
    >
      <div className={ps.dialogStack}>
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
        <p className={ps.consequence}>{PM.cancelDialogConsequence}</p>
      </div>
    </ConfirmModal>
  );
}
