"use client";

// Hộp "Thêm nhóm hàng" / "Sửa nhóm hàng" (ED-31, CR-1, 02b §6.2):
// Tên nhóm hàng *, Nhóm cha (chỉ nhóm cấp 1 khác chính nó; khoá khi nhóm đang có nhóm con), Thứ tự, Đường dẫn trên Shop,
// Mô tả trên Shop (đếm ký tự /200). Khi sửa chỉ gửi các trường đã đổi qua PATCH.
// Lỗi 400 theo trường hiện dưới đúng ô; lỗi khác hiện alert đỏ đầu hộp, giữ giá trị đã gõ, nút chính đổi "Thử lại".

import { useEffect, useId, useMemo, useRef, useState } from "react";
import { Field } from "@/shared/ui/form/Field";
import { FormAlert } from "@/shared/ui/form/FormAlert";
import { primaryLabel, useSubmit } from "@/shared/ui/form/useSubmit";
import { Icon } from "@/shared/ui/Icon";
import { Modal } from "@/shared/ui/overlay/Modal";
import { createItemGroup, updateItemGroup } from "../api";
import {
  draftOfGroup,
  eligibleParentGroups,
  emptyGroupDraft,
  GROUP_LIMITS,
  groupInputOf,
  groupPatchOf,
  groupServerErrors,
  hasGroupErrors,
  isGroupParentLocked,
  validateGroupDraft,
  type GroupDraft,
  type GroupErrors,
} from "../catalogModel";
import { CATALOG_MSG as M } from "../messages";
import type { ItemGroup } from "../types";
import s from "../catalog.module.css";

type Props = {
  /** Danh sách nhóm đã có để lọc lựa chọn nhóm cha cấp 1. */
  groups: ItemGroup[];
  /** Có thì sửa nhóm này; không có thì tạo nhóm mới. */
  editing?: ItemGroup;
  onClose: () => void;
  onSaved: (group: ItemGroup) => void;
};

function focusFirstInvalidField(form: HTMLFormElement | null) {
  form?.querySelector<HTMLElement>('[aria-invalid="true"]')?.focus();
}

export function ItemGroupModal({ groups, editing, onClose, onSaved }: Props) {
  const formId = useId();
  const formRef = useRef<HTMLFormElement>(null);
  const [draft, setDraft] = useState<GroupDraft>(() => (editing ? draftOfGroup(editing) : emptyGroupDraft()));
  const [errs, setErrs] = useState<GroupErrors>({});
  const [serverErrs, setServerErrs] = useState<GroupErrors>({});

  const parentLocked = isGroupParentLocked(editing);
  const parentOptions = useMemo(
    () => [
      { value: "", label: M.groupParentNone },
      ...eligibleParentGroups(groups, editing?.id).map((g) => ({ value: String(g.id), label: g.name })),
    ],
    [groups, editing?.id],
  );

  const sub = useSubmit(
    async () => {
      setServerErrs({});
      try {
        if (editing) {
          return await updateItemGroup(editing.id, groupPatchOf(editing, draft));
        }
        return await createItemGroup(groupInputOf(draft));
      } catch (err) {
        setServerErrs(groupServerErrors(err));
        throw err;
      }
    },
    { onSuccess: onSaved },
  );

  useEffect(() => {
    if (sub.failed && !sub.submitting) focusFirstInvalidField(formRef.current);
  }, [sub.failed, sub.submitting]);

  const setField = <K extends keyof GroupDraft>(key: K) => (value: GroupDraft[K]) => {
    setDraft((prev) => ({ ...prev, [key]: value }));
    setErrs((prev) => (prev[key] ? { ...prev, [key]: undefined } : prev));
    setServerErrs((prev) => (prev[key] ? { ...prev, [key]: undefined } : prev));
  };

  const submit = () => {
    const found = validateGroupDraft(draft, !!editing);
    setErrs(found);
    if (hasGroupErrors(found)) {
      requestAnimationFrame(() => requestAnimationFrame(() => focusFirstInvalidField(formRef.current)));
      return;
    }
    if (editing && Object.keys(groupPatchOf(editing, draft)).length === 0) {
      onClose();
      return;
    }
    void sub.submit();
  };

  const fieldError = (key: keyof GroupDraft) => errs[key] ?? serverErrs[key] ?? null;
  const hasMappedServerErrors = Object.values(serverErrs).some(Boolean);

  return (
    <Modal
      title={editing ? M.groupEditTitle : M.groupModalTitle}
      onClose={onClose}
      busy={sub.submitting}
      footer={
        <>
          <button type="button" className="btn" onClick={onClose} disabled={sub.submitting}>
            {M.cancel}
          </button>
          <button type="submit" form={formId} className="btn primary" disabled={sub.submitting} aria-busy={sub.submitting || undefined}>
            {sub.submitting ? (
              <>
                <Icon name="progress_activity" className="spin" />
                <span>{M.busy}</span>
              </>
            ) : (
              primaryLabel(editing ? M.groupEditSubmit : M.groupSubmit, sub.failed)
            )}
          </button>
        </>
      }
    >
      <form
        ref={formRef}
        id={formId}
        noValidate
        className={s.form}
        onSubmit={(e) => {
          e.preventDefault();
          if (!sub.submitting) submit();
        }}
      >
        {sub.error && !hasMappedServerErrors && <FormAlert>{sub.error}</FormAlert>}
        <Field
          label={M.fieldGroupName}
          required
          name="name"
          value={draft.name}
          onChange={setField("name")}
          maxLength={GROUP_LIMITS.name}
          error={fieldError("name")}
          autoFocus
        />
        <div className={s.fieldWithNotice}>
          <Field
            as="select"
            label={M.fieldGroupParent}
            name="parent"
            value={draft.parent}
            onChange={setField("parent")}
            options={parentOptions}
            error={fieldError("parent")}
            disabled={parentLocked}
          />
          {parentLocked && (
            <p className={s.fieldNote}>
              <Icon name="lock" />
              <span>{M.groupParentLockedHasChildren}</span>
            </p>
          )}
        </div>
        <div className={s.groupOrderSlugRow}>
          <Field
            label={M.fieldGroupSortOrder}
            type="number"
            name="sort_order"
            value={draft.sortOrder}
            onChange={setField("sortOrder")}
            maxLength={4}
            error={fieldError("sortOrder")}
          />
          <Field
            label={M.fieldGroupSlug}
            name="slug"
            value={draft.slug}
            onChange={setField("slug")}
            maxLength={GROUP_LIMITS.slug}
            error={fieldError("slug")}
          />
        </div>
        {!editing && <p className="muted">{M.groupSlugHint}</p>}
        <Field
          as="textarea"
          label={M.fieldGroupDescription}
          name="description"
          value={draft.description}
          onChange={setField("description")}
          rows={2}
          maxLength={GROUP_LIMITS.description}
          counter
          error={fieldError("description")}
        />
      </form>
    </Modal>
  );
}
