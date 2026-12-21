"use client";

// Trang "Thêm mặt hàng" / "Thêm combo" (ED-30 / F1k, F1m): /catalog/new/ và /catalog/new/?type=BUNDLE. Cần catalog.add_item (Chủ).
// Mặt hàng thường: Mã hàng · Tên · Nhóm hàng · Hạn dùng mặc định · Quản lý theo lô · Có hạn dùng · Đang bán · Mô tả.
// Combo: thêm công thức (các mặt hàng thường và số kg cho MỘT combo). BE tạo mặt hàng trước (POST items) rồi từng dòng (POST bundle-lines):
// nếu dòng nào lỗi thì mặt hàng ĐÃ có, form khoá phần đã lưu, báo rõ và nút chính thành "Thử lại" chỉ gửi nốt các dòng còn thiếu
// (không tạo lại mặt hàng). Mã trùng: BE trả 400 {code:[…]} và form hiện ngay dưới ô Mã hàng. Không có giá vốn, không có giá bán ở form này:
// giá đặt riêng bằng "Đặt giá mới" sau khi tạo.

import { useRouter, useSearchParams } from "next/navigation";
import { useMemo, useRef, useState } from "react";
import { useAuth } from "@/features/auth/components/AuthProvider";
import { Switch } from "@/shared/ui/form/Choice";
import { Field } from "@/shared/ui/form/Field";
import { FormAlert } from "@/shared/ui/form/FormAlert";
import { FormPage } from "@/shared/ui/form/FormPage";
import { FormGrid, FormSection } from "@/shared/ui/form/FormSection";
import { useSubmit } from "@/shared/ui/form/useSubmit";
import { Icon } from "@/shared/ui/Icon";
import { useToast } from "@/shared/ui/overlay/Toast";
import { NoPermission } from "@/shared/ui/states/NoPermission";
import { createBundleLine, createItem } from "../api";
import {
  emptyItemDraft,
  groupSelectOptions,
  hasItemErrors,
  ITEM_LIMITS,
  itemInputOf,
  lineInputOf,
  parentGroupNotice,
  parseItemTypeParam,
  SALE_STATUS_OPTIONS,
  saveErrorMessage,
  validateItem,
  type ItemDraft,
  type ItemErrors,
  type LineDraft,
} from "../catalogModel";
import { CATALOG_MSG as M } from "../messages";
import { catalogAbility } from "../permissions";
import type { ItemSaleStatus } from "../types";
import { useGroupOptions, useItemOptions } from "../useCatalogOptions";
import s from "../catalog.module.css";

export function ItemForm() {
  const { me } = useAuth();
  const params = useSearchParams();
  const type = parseItemTypeParam(`?${params.toString()}`);
  const ability = catalogAbility(me?.permissions ?? []);
  if (!me) return null;
  if (!ability.addItem) return <NoPermission />;
  return <ItemFormBody key={type} type={type} />;
}

function ItemFormBody({ type }: { type: "SIMPLE" | "BUNDLE" }) {
  const router = useRouter();
  const toast = useToast();
  const isBundle = type === "BUNDLE";
  const [draft, setDraft] = useState<ItemDraft>(() => emptyItemDraft(type));
  const [errs, setErrs] = useState<ItemErrors>({ line: {} });
  const [createdId, setCreatedId] = useState<number | null>(null);
  const [savedLines, setSavedLines] = useState<number[]>([]);
  const createdRef = useRef<number | null>(null);
  const savedRef = useRef<Set<number>>(new Set());
  const nextKey = useRef(2);
  const groups = useGroupOptions(true);
  const items = useItemOptions(isBundle);

  const components = items.rows.filter((i) => i.item_type === "SIMPLE" && i.is_active);
  const locked = createdId !== null;

  const sub = useSubmit(
    async () => {
      if (createdRef.current === null) {
        const created = await createItem(itemInputOf(draft));
        createdRef.current = created.id;
        setCreatedId(created.id);
      }
      const id = createdRef.current;
      if (isBundle) {
        for (const line of draft.lines) {
          if (savedRef.current.has(line.key)) continue;
          try {
            await createBundleLine(lineInputOf(id, line));
          } catch (err) {
            throw new Error(`${M.linesPartial} ${saveErrorMessage(err)}`);
          }
          savedRef.current.add(line.key);
          setSavedLines([...savedRef.current]);
        }
      }
      return id;
    },
    {
      onSuccess: (id) => {
        toast.success(M.itemCreated);
        router.push(`/catalog/detail/?id=${id}`);
      },
    },
  );

  const set = <K extends keyof ItemDraft>(key: K) => (value: ItemDraft[K]) => {
    setDraft((d) => ({ ...d, [key]: value }));
    setErrs((e) => (key in e ? { ...e, [key]: undefined } : e));
  };
  const setLine = (key: number, change: Partial<LineDraft>) => {
    setDraft((d) => ({ ...d, lines: d.lines.map((l) => (l.key === key ? { ...l, ...change } : l)) }));
    setErrs((e) => {
      const line = { ...e.line };
      delete line[key];
      return { ...e, lines: undefined, line };
    });
  };
  const addLine = () => {
    setDraft((d) => ({ ...d, lines: [...d.lines, { key: nextKey.current++, component: "", qty: "" }] }));
    setErrs((e) => ({ ...e, lines: undefined }));
  };
  const removeLine = (key: number) => setDraft((d) => ({ ...d, lines: d.lines.filter((l) => l.key !== key) }));

  const submit = () => {
    const found = validateItem(draft);
    setErrs(found);
    if (hasItemErrors(found)) return;
    void sub.submit();
  };

  const optionsFailed = groups.status === "error" || (isBundle && items.status === "error");
  const loadingOptions = groups.status === "loading" || (isBundle && items.status === "loading");
  const lineError = (key: number) => errs.line[key];
  const groupOptions = useMemo(
    () => [
      { value: "", label: groups.status === "loading" ? M.loadingMore : M.groupPlaceholder },
      ...groupSelectOptions(groups.rows),
    ],
    [groups.status, groups.rows],
  );
  const groupNotice = useMemo(() => parentGroupNotice(draft.itemGroup, groups.rows), [draft.itemGroup, groups.rows]);

  const alert = optionsFailed ? (
    <div className="alert-box err" role="alert">
      <Icon name="sync_problem" />
      <span>{M.optionsFailed}</span>
      <button
        type="button"
        className="btn"
        onClick={() => {
          groups.reload();
          items.reload();
        }}
      >
        {M.retry}
      </button>
    </div>
  ) : sub.error ? (
    <FormAlert>{sub.error}</FormAlert>
  ) : undefined;

  return (
    <FormPage
      title={isBundle ? M.bundleFormTitle : M.itemFormTitle}
      back={{ href: "/catalog/", label: M.backToList }}
      alert={alert}
      onSubmit={submit}
      primaryText={isBundle ? M.bundleSubmit : M.itemSubmit}
      submitting={sub.submitting}
      failed={sub.failed}
      primaryDisabled={optionsFailed || loadingOptions}
      secondary={{ label: M.cancel, onClick: () => router.push("/catalog/") }}
    >
      <FormSection title={M.itemSectionInfo}>
        <FormGrid>
          <Field label={M.fieldItemCode} required name="code" value={draft.code} onChange={set("code")} maxLength={ITEM_LIMITS.code} error={errs.code ?? sub.fieldErrors.code} disabled={locked} autoFocus />
          <Field label={M.fieldItemName} required name="name" value={draft.name} onChange={set("name")} maxLength={ITEM_LIMITS.name} error={errs.name ?? sub.fieldErrors.name} disabled={locked} />
          <div className={s.fieldWithNotice}>
            <Field
              as="select"
              label={M.fieldItemGroup}
              required
              name="item_group"
              value={draft.itemGroup}
              onChange={set("itemGroup")}
              options={groupOptions}
              error={errs.itemGroup ?? sub.fieldErrors.item_group}
              disabled={locked}
            />
            {groupNotice && <FormAlert kind="warn">{groupNotice}</FormAlert>}
          </div>
          <Field label={M.fieldItemShelfLife} type="number" unit="ngày" required name="shelf_life_in_days" value={draft.shelfLife} onChange={set("shelfLife")} error={errs.shelfLife ?? sub.fieldErrors.shelf_life_in_days} disabled={locked} />
          <Field
            as="select"
            label={M.fieldSaleStatus}
            name="sale_status"
            value={draft.saleStatus}
            onChange={(v) => set("saleStatus")(v as ItemSaleStatus)}
            options={SALE_STATUS_OPTIONS}
            error={errs.saleStatus ?? sub.fieldErrors.sale_status}
            disabled={locked}
          />
          {isBundle && (
            <Field
              label={M.fieldDisplayUnit}
              name="display_unit"
              placeholder={M.displayUnitPlaceholder}
              value={draft.displayUnit}
              onChange={set("displayUnit")}
              maxLength={ITEM_LIMITS.displayUnit}
              error={errs.displayUnit ?? sub.fieldErrors.display_unit}
              disabled={locked}
            />
          )}
        </FormGrid>
        {draft.saleStatus === "ON_SALE" && (
          <FormGrid>
            <Field
              label={M.fieldSelfDeclarationNo}
              name="self_declaration_no"
              value={draft.selfDeclarationNo}
              onChange={set("selfDeclarationNo")}
              maxLength={ITEM_LIMITS.selfDeclarationNo}
              error={errs.selfDeclarationNo ?? sub.fieldErrors.self_declaration_no}
              disabled={locked}
            />
            <Field
              label={M.fieldSelfDeclarationDate}
              type="date"
              name="self_declaration_date"
              value={draft.selfDeclarationDate}
              onChange={set("selfDeclarationDate")}
              error={errs.selfDeclarationDate ?? sub.fieldErrors.self_declaration_date}
              disabled={locked}
            />
          </FormGrid>
        )}
        <FormGrid cols={3}>
          {!isBundle && (
            <>
              <Switch label={M.fieldItemBatch} checked={draft.hasBatch} onChange={set("hasBatch")} disabled={locked} />
              <Switch label={M.fieldItemExpiry} checked={draft.hasExpiry} onChange={set("hasExpiry")} disabled={locked} />
            </>
          )}
          <Switch label={M.fieldItemActive} checked={draft.isActive} onChange={set("isActive")} disabled={locked} />
        </FormGrid>
      </FormSection>

      <FormSection title={M.sectionShopText}>
        <p className="muted">{M.shopTextHint}</p>
        <FormGrid>
          <Field label={M.fieldShortNote} name="short_note" value={draft.shortNote} onChange={set("shortNote")} maxLength={ITEM_LIMITS.shortNote} counter error={errs.shortNote ?? sub.fieldErrors.short_note} disabled={locked} />
          <Field label={M.fieldOrigin} name="origin" value={draft.origin} onChange={set("origin")} maxLength={ITEM_LIMITS.text} error={errs.origin ?? sub.fieldErrors.origin} disabled={locked} />
        </FormGrid>
        <FormGrid>
          <Field as="textarea" label={M.fieldSpec} name="spec" value={draft.spec} onChange={set("spec")} rows={2} maxLength={ITEM_LIMITS.text} counter error={errs.spec ?? sub.fieldErrors.spec} disabled={locked} />
          <Field as="textarea" label={M.fieldStorage} name="storage" value={draft.storage} onChange={set("storage")} rows={2} maxLength={ITEM_LIMITS.text} counter error={errs.storage ?? sub.fieldErrors.storage} disabled={locked} />
        </FormGrid>
        <Field as="textarea" label={M.fieldItemDescription} name="description" value={draft.description} onChange={set("description")} rows={2} maxLength={ITEM_LIMITS.description} counter error={errs.description ?? sub.fieldErrors.description} disabled={locked} />
      </FormSection>

      {isBundle && (
        <FormSection title={M.sectionBundleLines}>
          {errs.lines && (
            <p className="field-err" role="alert">
              <Icon name="error" />
              {errs.lines}
            </p>
          )}
          <ul className={s.lines}>
            {draft.lines.map((line, idx) => {
              const saved = savedLines.includes(line.key);
              const le = lineError(line.key);
              return (
                <li key={line.key} className={s.line}>
                  <Field
                    as="select"
                    label={M.fieldLineComponent}
                    required
                    name={`component-${idx}`}
                    value={line.component}
                    onChange={(v) => setLine(line.key, { component: v })}
                    options={[{ value: "", label: items.status === "loading" ? M.loadingMore : M.linePlaceholder }, ...components.map((i) => ({ value: String(i.id), label: i.name }))]}
                    error={le?.component}
                    disabled={saved}
                  />
                  <Field label={M.fieldLineQty} type="number" unit="kg" required name={`qty-${idx}`} value={line.qty} onChange={(v) => setLine(line.key, { qty: v })} error={le?.qty} disabled={saved} />
                  {!saved && draft.lines.length > 1 && (
                    <button type="button" className={`btn ${s.lineRemove}`} onClick={() => removeLine(line.key)} aria-label={`${M.removeLine} ${idx + 1}`}>
                      <Icon name="close" />
                      <span className="sr-only">{M.removeLine}</span>
                    </button>
                  )}
                </li>
              );
            })}
          </ul>
          <div>
            <button type="button" className="btn" onClick={addLine} disabled={sub.submitting}>
              <Icon name="add" />
              <span>{M.addLine}</span>
            </button>
          </div>
        </FormSection>
      )}
    </FormPage>
  );
}
