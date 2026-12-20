/**
 * Lưu và đọc thông tin người nhận ngay trên trình duyệt khách cho lần đặt sau (RC-1, quyết định 2026-12-20).
 * Ngoại lệ có chủ đích cho luật không lưu dữ liệu cá nhân trên máy khách:
 * - Chỉ đúng một khoá `localStorage` (`shop_saved_recipients_v1`), tối đa 3 người nhận, có `version` và `consentVersion`.
 * - Chỉ ghi sau khi tạo đơn thành công và khách chủ động tick ô đồng ý nhớ trên máy; bỏ tick khi đặt thành công thì xoá bản của SĐT đó.
 * - Không gửi dữ liệu đã lưu lên máy chủ, không đưa lên URL, console, sessionStorage hay Cache Storage.
 * - Mọi truy cập storage đều bọc try/catch; dữ liệu hỏng bị xoá ngay và trả rỗng; bản lưu khác `consentVersion` hiện hành bị bỏ.
 */

import {
  normalizeVnPhone,
  validName,
  validPhone,
  validStreet,
  type AddressScheme,
  type AddressSelection,
} from "./formRules";

export const SAVED_RECIPIENTS_STORAGE_KEY = "shop_saved_recipients_v1";
export const SAVED_RECIPIENTS_VERSION = 1;
export const MAX_SAVED_RECIPIENTS = 3;
export const REMEMBER_CONSENT_VERSION = "2026-12-20";
export const REMEMBER_RECIPIENT_DEFAULT = false;

/** Hằng số câu chữ duy nhất cho ô tick nhớ người nhận và banner điền sẵn (RC-1, memo pháp lý 05-phap-ly.md mục 2). */
export const REMEMBER_RECIPIENT_COPY = {
  label: "Nhớ thông tin người nhận trên máy này cho lần đặt sau",
  hint: 'Họ tên, số điện thoại, địa chỉ chỉ lưu trên trình duyệt này, Cá Về không nhận về. Bạn bỏ tick hoặc bấm "Xoá thông tin đã lưu" bất cứ lúc nào; không tick vẫn đặt hàng bình thường.',
  prefilledBanner: "Đã điền thông tin lần trước",
  clearAction: "Xoá thông tin đã lưu",
  clearedToast: "Đã xoá thông tin đã lưu trên máy này",
} as const;

export interface RecipientStorageLike {
  getItem(key: string): string | null;
  setItem(key: string, value: string): void;
  removeItem(key: string): void;
}

export interface SavedRecipient {
  name: string;
  phone: string;
  scheme: AddressScheme;
  provinceCode: string;
  districtCode: string;
  wardCode: string;
  street: string;
  savedAt: string;
  consentVersion: string;
}

export interface SavedRecipientInput {
  name: string;
  phone: string;
  scheme: AddressScheme;
  provinceCode: string;
  districtCode: string;
  wardCode: string;
  street: string;
}

export interface SavedRecipientsEnvelope {
  version: typeof SAVED_RECIPIENTS_VERSION;
  recipients: SavedRecipient[];
}

const ALLOWED_ENVELOPE_KEYS = new Set(["version", "recipients"]);
const ALLOWED_RECIPIENT_KEYS = new Set([
  "name",
  "phone",
  "scheme",
  "provinceCode",
  "districtCode",
  "wardCode",
  "street",
  "savedAt",
  "consentVersion",
]);

function resolveStorage(storage: RecipientStorageLike | null | undefined): RecipientStorageLike | null {
  if (storage !== undefined) return storage;
  if (typeof window === "undefined") return null;
  try {
    return window.localStorage;
  } catch {
    return null;
  }
}

function safeRemove(storage: RecipientStorageLike | null): void {
  if (!storage) return;
  try {
    storage.removeItem(SAVED_RECIPIENTS_STORAGE_KEY);
  } catch {
    // Trình duyệt chặn storage: bỏ qua im lặng, không ghi console.
  }
}

function safeWrite(storage: RecipientStorageLike | null, recipients: SavedRecipient[]): void {
  if (!storage) return;
  const payload: SavedRecipientsEnvelope = {
    version: SAVED_RECIPIENTS_VERSION,
    recipients,
  };
  try {
    storage.setItem(SAVED_RECIPIENTS_STORAGE_KEY, JSON.stringify(payload));
  } catch {
    // Hết quota hoặc trình duyệt chặn ghi: bỏ qua im lặng, không vỡ luồng đặt đơn.
  }
}

function isPlainObject(value: unknown): value is Record<string, unknown> {
  return Boolean(value) && typeof value === "object" && !Array.isArray(value);
}

function parseSavedRecipientItem(raw: unknown): SavedRecipient | null {
  if (!isPlainObject(raw)) return null;
  const keys = Object.keys(raw);
  if (keys.length !== ALLOWED_RECIPIENT_KEYS.size || keys.some((k) => !ALLOWED_RECIPIENT_KEYS.has(k))) {
    return null;
  }
  const { name, phone, scheme, provinceCode, districtCode, wardCode, street, savedAt, consentVersion } = raw;
  if (typeof name !== "string" || !validName(name) || name !== name.trim()) return null;
  if (typeof phone !== "string" || !validPhone(phone) || phone !== normalizeVnPhone(phone)) return null;
  if (scheme !== "current" && scheme !== "legacy") return null;
  if (typeof provinceCode !== "string" || !provinceCode.trim() || provinceCode !== provinceCode.trim()) return null;
  if (typeof districtCode !== "string") return null;
  if (scheme === "legacy") {
    if (!districtCode.trim() || districtCode !== districtCode.trim()) return null;
  } else if (districtCode !== "") {
    return null;
  }
  if (typeof wardCode !== "string" || !wardCode.trim() || wardCode !== wardCode.trim()) return null;
  if (typeof street !== "string" || !validStreet(street)) return null;
  if (typeof savedAt !== "string" || !savedAt || !Number.isFinite(Date.parse(savedAt))) return null;
  if (typeof consentVersion !== "string" || !consentVersion.trim()) return null;

  return {
    name,
    phone,
    scheme,
    provinceCode,
    districtCode,
    wardCode,
    street: street.split(/\s+/).filter(Boolean).join(" "),
    savedAt,
    consentVersion,
  };
}

/**
 * Đọc danh sách người nhận đã lưu (mới nhất đứng đầu).
 * Dữ liệu hỏng, sai định dạng, sai `version` hoặc có trường lạ bị xoá khỏi storage và trả về `[]`.
 * Bản lưu có `consentVersion` khác `REMEMBER_CONSENT_VERSION` hiện hành bị loại bỏ.
 */
export function readSavedRecipients(storage?: RecipientStorageLike | null): SavedRecipient[] {
  const target = resolveStorage(storage);
  if (!target) return [];
  let raw: string | null = null;
  try {
    raw = target.getItem(SAVED_RECIPIENTS_STORAGE_KEY);
  } catch {
    return [];
  }
  if (raw === null) return [];
  if (!raw) {
    safeRemove(target);
    return [];
  }

  let parsed: unknown;
  try {
    parsed = JSON.parse(raw);
  } catch {
    safeRemove(target);
    return [];
  }

  if (!isPlainObject(parsed)) {
    safeRemove(target);
    return [];
  }
  const envKeys = Object.keys(parsed);
  if (
    envKeys.length !== ALLOWED_ENVELOPE_KEYS.size ||
    envKeys.some((k) => !ALLOWED_ENVELOPE_KEYS.has(k)) ||
    parsed.version !== SAVED_RECIPIENTS_VERSION ||
    !Array.isArray(parsed.recipients) ||
    parsed.recipients.length > MAX_SAVED_RECIPIENTS
  ) {
    safeRemove(target);
    return [];
  }

  const parsedItems: SavedRecipient[] = [];
  const seenPhones = new Set<string>();
  for (const item of parsed.recipients) {
    const valid = parseSavedRecipientItem(item);
    if (!valid || seenPhones.has(valid.phone)) {
      safeRemove(target);
      return [];
    }
    seenPhones.add(valid.phone);
    parsedItems.push(valid);
  }

  const currentVersionItems = parsedItems.filter((item) => item.consentVersion === REMEMBER_CONSENT_VERSION);
  if (currentVersionItems.length === 0) {
    safeRemove(target);
    return [];
  }
  if (currentVersionItems.length !== parsedItems.length) {
    safeWrite(target, currentVersionItems);
  }
  return currentVersionItems;
}

function resolveSavedAt(now?: number | string): string {
  if (typeof now === "string" && now && Number.isFinite(Date.parse(now))) {
    return new Date(Date.parse(now)).toISOString();
  }
  if (typeof now === "number" && Number.isFinite(now)) {
    return new Date(now).toISOString();
  }
  return new Date().toISOString();
}

/**
 * Lưu hoặc cập nhật người nhận theo SĐT đã chuẩn hoá (RC-1-AC2, AC5).
 * Đưa người vừa dùng lên đầu danh sách; vượt quá 3 người thì bỏ người dùng lâu nhất ở cuối.
 */
export function saveRecipient(
  input: SavedRecipientInput,
  options?: { storage?: RecipientStorageLike | null; now?: number | string }
): SavedRecipient[] {
  const target = resolveStorage(options?.storage);
  const current = readSavedRecipients(target);

  const name = input.name.trim();
  const phone = normalizeVnPhone(input.phone);
  const scheme = input.scheme;
  const provinceCode = input.provinceCode.trim();
  const districtCode = scheme === "legacy" ? input.districtCode.trim() : "";
  const wardCode = input.wardCode.trim();
  const street = input.street.split(/\s+/).filter(Boolean).join(" ");

  if (
    !validName(name) ||
    !validPhone(phone) ||
    (scheme !== "current" && scheme !== "legacy") ||
    !provinceCode ||
    (scheme === "legacy" && !districtCode) ||
    !wardCode ||
    !validStreet(street)
  ) {
    return current;
  }

  const entry: SavedRecipient = {
    name,
    phone,
    scheme,
    provinceCode,
    districtCode,
    wardCode,
    street,
    savedAt: resolveSavedAt(options?.now),
    consentVersion: REMEMBER_CONSENT_VERSION,
  };

  const next = [entry, ...current.filter((item) => item.phone !== phone)].slice(0, MAX_SAVED_RECIPIENTS);
  safeWrite(target, next);
  return next;
}

/**
 * Xoá bản lưu khớp SĐT (khi khách bỏ tick rồi đặt đơn thành công — RC-1-AC7).
 * Còn rỗng thì xoá hẳn khoá khỏi `localStorage`.
 */
export function removeSavedRecipientByPhone(rawPhone: string, storage?: RecipientStorageLike | null): SavedRecipient[] {
  const target = resolveStorage(storage);
  const current = readSavedRecipients(target);
  const phone = normalizeVnPhone(rawPhone);
  if (!validPhone(phone)) return current;

  const next = current.filter((item) => item.phone !== phone);
  if (next.length === current.length) return current;
  if (next.length === 0) {
    safeRemove(target);
    return [];
  }
  safeWrite(target, next);
  return next;
}

/** Xoá toàn bộ thông tin người nhận đã lưu ngay lập tức (RC-1-AC6). */
export function clearSavedRecipients(storage?: RecipientStorageLike | null): void {
  safeRemove(resolveStorage(storage));
}

/**
 * Tìm bản đã lưu theo SĐT khách gõ (RC-1-AC4).
 * Chỉ khớp khi gõ đủ 10 chữ số hợp lệ sau chuẩn hoá (`+84`, khoảng trắng, dấu chấm/gạch); không gợi ý theo vài số đầu.
 */
export function findSavedRecipientByPhone(
  recipients: readonly SavedRecipient[],
  rawPhone: string
): SavedRecipient | null {
  const phone = normalizeVnPhone(rawPhone);
  if (!validPhone(phone)) return null;
  return recipients.find((item) => item.phone === phone) ?? null;
}

/**
 * Quyết định khi khách sửa ô SĐT có nên tự điền người nhận đã lưu lên form hay không (RC-1-AC4, sửa lỗi QA B1):
 * - Chỉ điền khi SĐT đủ 10 số hợp lệ khớp một bản lưu VÀ khác SĐT của bản lưu vừa áp dụng gần nhất (`lastAppliedPhone`),
 *   để khách xoá/gõ lại chính SĐT đang điền không bị ghi đè họ tên và địa chỉ vừa sửa.
 * - Không bao giờ tự bật lại ô tick nhớ nếu khách đã chủ động bỏ tick trong lần mở form này (`userUncheckedRemember`).
 */
export function resolvePhoneMatchAutofill(
  recipients: readonly SavedRecipient[],
  rawPhone: string,
  lastAppliedPhone: string | null,
  userUncheckedRemember: boolean
): { recipient: SavedRecipient; shouldCheckRemember: boolean } | null {
  const matched = findSavedRecipientByPhone(recipients, rawPhone);
  if (!matched) return null;
  if (lastAppliedPhone !== null && matched.phone === normalizeVnPhone(lastAppliedPhone)) {
    return null;
  }
  return {
    recipient: matched,
    shouldCheckRemember: !userUncheckedRemember,
  };
}

export interface PrefilledRecipientSnapshot {
  name: string;
  street: string;
  selection: AddressSelection;
}

export function isSameAddressSelection(a: AddressSelection, b: AddressSelection): boolean {
  return (
    a.scheme === b.scheme &&
    a.provinceCode === b.provinceCode &&
    a.districtCode === b.districtCode &&
    a.wardCode === b.wardCode
  );
}

/**
 * Kiểm form nhận hàng còn nguyên như lúc vừa điền sẵn hay chưa (LD-4-AC1, AC2).
 * Trả `false` nếu form hiện không ở trạng thái điền sẵn (`snapshot === null`), khách đã thao tác sửa ô (`editedSinceAutofill`),
 * hoặc họ tên / địa chỉ hành chính / số nhà hiện tại khác bản chụp lúc điền.
 */
export function isPrefilledFormUnmodified(
  snapshot: PrefilledRecipientSnapshot | null,
  current: PrefilledRecipientSnapshot,
  editedSinceAutofill = false
): boolean {
  if (!snapshot || editedSinceAutofill) return false;
  return (
    current.name === snapshot.name &&
    current.street === snapshot.street &&
    isSameAddressSelection(current.selection, snapshot.selection)
  );
}

export type PhoneChangeAutofillDecision =
  | { action: "autofill"; recipient: SavedRecipient; shouldCheckRemember: boolean }
  | { action: "clear_prefilled"; shouldCheckRemember: boolean }
  | { action: "none" };

export interface ResolvePhoneChangeOptions {
  recipients: readonly SavedRecipient[];
  rawPhone: string;
  lastAppliedPhone: string | null;
  userUncheckedRemember: boolean;
  userCheckedRememberAfterAutofill?: boolean;
  prefilledSnapshot?: PrefilledRecipientSnapshot | null;
  currentForm?: PrefilledRecipientSnapshot;
  editedSinceAutofill?: boolean;
}

/**
 * Quyết định hành động trên form khi khách gõ đủ SĐT hợp lệ mới (RC-1-AC4, QA B1, LD-4-AC1, LD-4-AC2):
 * - SĐT chưa đủ 10 số hợp lệ: `none`.
 * - Khớp bản lưu trùng với `lastAppliedPhone` đang áp dụng: `none` (B1 — không ghi đè, không xoá).
 * - Khớp bản lưu khác (`B`): `autofill` người nhận `B` (tôn trọng `userUncheckedRemember`).
 * - Không khớp bản lưu nào (SĐT lạ): nếu form vẫn nguyên như lúc điền sẵn người `A` thì `clear_prefilled`
 *   (xoá tên, địa chỉ, số nhà, ẩn banner, bỏ tick ô nhớ trừ khi khách đã chủ động tick sau khi điền);
 *   nếu khách đã sửa bất kỳ ô nào hoặc form không phải từ điền sẵn thì `none` (giữ nguyên nội dung đang gõ).
 */
export function resolvePhoneChangeDecision(options: ResolvePhoneChangeOptions): PhoneChangeAutofillDecision {
  const {
    recipients,
    rawPhone,
    lastAppliedPhone,
    userUncheckedRemember,
    userCheckedRememberAfterAutofill = false,
    prefilledSnapshot = null,
    currentForm,
    editedSinceAutofill = false,
  } = options;

  const phone = normalizeVnPhone(rawPhone);
  if (!validPhone(phone)) {
    return { action: "none" };
  }

  const matched = findSavedRecipientByPhone(recipients, phone);
  if (matched) {
    const autofill = resolvePhoneMatchAutofill(recipients, phone, lastAppliedPhone, userUncheckedRemember);
    if (!autofill) {
      return { action: "none" };
    }
    return {
      action: "autofill",
      recipient: autofill.recipient,
      shouldCheckRemember: autofill.shouldCheckRemember,
    };
  }

  if (currentForm && isPrefilledFormUnmodified(prefilledSnapshot, currentForm, editedSinceAutofill)) {
    return {
      action: "clear_prefilled",
      shouldCheckRemember: Boolean(userCheckedRememberAfterAutofill),
    };
  }

  return { action: "none" };
}

export type LoadAdministrativeUnitsFn = (
  scheme: AddressScheme,
  level: "province" | "district" | "ward",
  parent?: string
) => Promise<{ items: readonly { code: string }[] }>;

/**
 * Kiểm mã tỉnh/[quận]/phường đã lưu còn tồn tại trong danh mục địa giới hành chính hay không (RC-1-AC8).
 * Kiểm tuần tự từ cấp cha xuống cấp con để không gọi API với `parent` không còn tồn tại (tránh HTTP 400).
 * Mã nào không còn hoặc tải lỗi thì trả `null` để form chỉ điền tên, SĐT và số nhà.
 */
export async function verifySavedRecipientAddress(
  recipient: Pick<SavedRecipient, "scheme" | "provinceCode" | "districtCode" | "wardCode">,
  loadUnits: LoadAdministrativeUnitsFn
): Promise<AddressSelection | null> {
  try {
    const provinces = await loadUnits(recipient.scheme, "province");
    if (!provinces.items.some((u) => u.code === recipient.provinceCode)) return null;

    if (recipient.scheme === "legacy") {
      if (!recipient.districtCode) return null;
      const districts = await loadUnits("legacy", "district", recipient.provinceCode);
      if (!districts.items.some((u) => u.code === recipient.districtCode)) return null;
      const wards = await loadUnits("legacy", "ward", recipient.districtCode);
      if (!wards.items.some((u) => u.code === recipient.wardCode)) return null;
      return {
        scheme: "legacy",
        provinceCode: recipient.provinceCode,
        districtCode: recipient.districtCode,
        wardCode: recipient.wardCode,
      };
    }

    const wards = await loadUnits("current", "ward", recipient.provinceCode);
    if (!wards.items.some((u) => u.code === recipient.wardCode)) return null;
    return {
      scheme: "current",
      provinceCode: recipient.provinceCode,
      districtCode: "",
      wardCode: recipient.wardCode,
    };
  } catch {
    return null;
  }
}
