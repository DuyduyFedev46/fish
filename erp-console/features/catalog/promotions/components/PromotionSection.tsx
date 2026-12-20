"use client";

// Khối "Giá khuyến mãi" trên trang chi tiết mặt hàng (CR-5, CR-6; 02b §6.2):
// - Bảng lịch sử các kỳ mới nhất trước: Giá khuyến mãi · Mức giảm · Từ ngày · Tới ngày · Trạng thái · Người tạo · Lý do kết thúc · Thao tác.
// - Nút "Đặt giá khuyến mãi" chỉ hiện khi người xem có `catalog.add_itempromotion`;
//   nút Sửa / Kết thúc khuyến mãi / Huỷ kỳ chỉ hiện khi có `catalog.change_itempromotion` (CR-5-AC20).
// - Khi người xem bị 403 thì ẩn gọn khối (BE vẫn là lớp chặn thật).

import { useMemo, useState } from "react";
import { dateOnly, vnd } from "@/shared/lib/format";
import { ApiError, loadErrorText } from "@/shared/lib/http";
import { Chip } from "@/shared/ui/Chip";
import { Section } from "@/shared/ui/detail/Section";
import { Icon } from "@/shared/ui/Icon";
import { DataTable, type Column } from "@/shared/ui/list/DataTable";
import type { CatalogItem } from "../../types";
import { useItemPromotions, useRunningPromotions } from "../../useCatalogList";
import { PROMOTION_MSG as PM } from "../messages";
import { PROMOTION_STATUS, promotionDiscountCell, promotionEndReasonText } from "../promotionModel";
import type { ItemPromotion } from "../types";
import { CancelPromotionDialog } from "./CancelPromotionDialog";
import { EndPromotionDialog } from "./EndPromotionDialog";
import { PromotionForm } from "./PromotionForm";
import ps from "../promotions.module.css";

type ActiveDialog =
  | { kind: "create" }
  | { kind: "edit"; promotion: ItemPromotion }
  | { kind: "end"; promotion: ItemPromotion }
  | { kind: "cancel"; promotion: ItemPromotion }
  | null;

type Props = {
  item: CatalogItem;
  canAdd: boolean;
  canChange: boolean;
  version: number;
  onChanged: (toastMessage: string) => void;
};

export function PromotionSection({ item, canAdd, canChange, version, onChanged }: Props) {
  const [dialog, setDialog] = useState<ActiveDialog>(null);
  const promotions = useItemPromotions(item.id, true, version);
  const runningCache = useRunningPromotions(true);

  const columns: Column<ItemPromotion>[] = useMemo(() => {
    const base: Column<ItemPromotion>[] = [
      {
        key: "sale_price",
        header: PM.colSalePrice,
        num: true,
        render: (p) => vnd(p.sale_price),
      },
      {
        key: "discount",
        header: PM.colDiscount,
        num: true,
        render: (p) => promotionDiscountCell(p) ?? <span className="muted">{PM.none}</span>,
      },
      {
        key: "start_date",
        header: PM.colStartDate,
        tabular: true,
        render: (p) => dateOnly(p.start_date),
      },
      {
        key: "end_date",
        header: PM.colEndDate,
        tabular: true,
        render: (p) => dateOnly(p.end_date),
      },
      {
        key: "status",
        header: PM.colStatus,
        render: (p) => <Chip table={PROMOTION_STATUS} value={p.status} />,
      },
      {
        key: "created_by",
        header: PM.colCreatedBy,
        hideBelow: 800,
        render: (p) => p.created_by_name || <span className="muted">{PM.none}</span>,
      },
      {
        key: "end_reason",
        header: PM.colEndReason,
        hideBelow: 980,
        render: (p) => promotionEndReasonText(p) ?? <span className="muted">{PM.none}</span>,
      },
    ];

    if (canChange) {
      base.push({
        key: "action",
        header: PM.colAction,
        align: "right",
        render: (p) => {
          const from = dateOnly(p.start_date);
          const to = dateOnly(p.end_date);
          if (p.status === "running") {
            return (
              <span className={ps.rowActions}>
                <button
                  type="button"
                  className={`btn ${ps.cellBtn}`}
                  aria-label={PM.editRowLabel(from, to)}
                  onClick={() => setDialog({ kind: "edit", promotion: p })}
                >
                  {PM.editPromotion}
                </button>
                <button
                  type="button"
                  className={`btn danger ${ps.cellBtn}`}
                  aria-label={PM.endRowLabel(from, to)}
                  onClick={() => setDialog({ kind: "end", promotion: p })}
                >
                  {PM.endPromotion}
                </button>
              </span>
            );
          }
          if (p.status === "scheduled") {
            return (
              <span className={ps.rowActions}>
                <button
                  type="button"
                  className={`btn ${ps.cellBtn}`}
                  aria-label={PM.editRowLabel(from, to)}
                  onClick={() => setDialog({ kind: "edit", promotion: p })}
                >
                  {PM.editPromotion}
                </button>
                <button
                  type="button"
                  className={`btn danger ${ps.cellBtn}`}
                  aria-label={PM.cancelRowLabel(from, to)}
                  onClick={() => setDialog({ kind: "cancel", promotion: p })}
                >
                  {PM.cancelPromotion}
                </button>
              </span>
            );
          }
          return <span className="muted">{PM.none}</span>;
        },
      });
    }
    return base;
  }, [canChange]);

  if (promotions.error instanceof ApiError && promotions.error.status === 403) return null;

  const finishAction = (toastMessage: string) => {
    setDialog(null);
    void runningCache.reload();
    onChanged(toastMessage);
  };

  return (
    <Section
      title={PM.sectionTitle}
      count={promotions.rows !== undefined ? PM.promotionCount(promotions.count) : undefined}
      action={
        canAdd ? (
          <button
            type="button"
            className="btn"
            onClick={() => setDialog({ kind: "create" })}
            data-testid="promotion-add"
          >
            <Icon name="add" />
            <span>{PM.addPromotion}</span>
          </button>
        ) : undefined
      }
      aria-label={PM.sectionTitle}
      flush
    >
      <DataTable
        caption={PM.sectionCaption}
        columns={columns}
        rows={promotions.rows ?? null}
        rowKey={(p) => p.id}
        loading={promotions.loading && promotions.rows === undefined}
        error={
          promotions.rows === undefined && promotions.error != null
            ? `${PM.loadFailed} ${loadErrorText(promotions.error)}`
            : null
        }
        onRetry={() => void promotions.reload()}
        noun={PM.promotionNoun}
        empty={{
          icon: "percent",
          title: PM.emptyTitle,
          hint: canAdd ? PM.emptyHintOwner : PM.emptyHintReadOnly,
          action: canAdd ? (
            <button type="button" className="btn primary" onClick={() => setDialog({ kind: "create" })}>
              {PM.addPromotion}
            </button>
          ) : undefined,
        }}
        canViewCost={false}
      />

      {(promotions.hasMore || promotions.moreError != null) && (
        <div className={ps.sectionFoot}>
          {promotions.moreError != null && (
            <span className="field-err" role="alert">
              {PM.loadMoreFailed} {loadErrorText(promotions.moreError)}
            </span>
          )}
          {promotions.hasMore && (
            <button
              type="button"
              className="btn"
              onClick={() => void promotions.loadMore()}
              disabled={promotions.moreLoading}
              aria-busy={promotions.moreLoading || undefined}
            >
              {promotions.moreLoading ? PM.loadingMore : PM.loadMore}
            </button>
          )}
        </div>
      )}

      {dialog?.kind === "create" && (
        <PromotionForm
          item={item}
          onClose={() => setDialog(null)}
          onSaved={(_saved, mode) => finishAction(mode === "edit" ? PM.updatedToast : PM.createdToast)}
        />
      )}
      {dialog?.kind === "edit" && (
        <PromotionForm
          item={item}
          promotion={dialog.promotion}
          onClose={() => setDialog(null)}
          onSaved={() => finishAction(PM.updatedToast)}
        />
      )}
      {dialog?.kind === "end" && (
        <EndPromotionDialog
          item={item}
          promotion={dialog.promotion}
          onClose={() => setDialog(null)}
          onDone={() => finishAction(PM.endedToast)}
        />
      )}
      {dialog?.kind === "cancel" && (
        <CancelPromotionDialog
          item={item}
          promotion={dialog.promotion}
          onClose={() => setDialog(null)}
          onDone={() => finishAction(PM.cancelledToast)}
        />
      )}
    </Section>
  );
}
