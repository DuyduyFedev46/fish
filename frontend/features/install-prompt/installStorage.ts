/**
 * Lưu trữ cờ kỹ thuật của dải gợi ý cài app (shop-install-app S4–S6, 02b §5.2).
 * Tuyệt đối chỉ lưu số lần mở, mốc ngày ẩn và cờ đã cài — không có tên, SĐT, địa chỉ, mã đơn (bất biến 9).
 */
export const INSTALL_PROMPT_STORAGE_KEY = "shop_install_prompt_v1";
export const INSTALL_VISIT_SESSION_KEY = "shop_install_visit_v1";

export interface InstallPromptStorageState {
  visits: number;
  dismissed_at: number | null;
  installed: boolean;
}

export interface StorageLike {
  getItem(key: string): string | null;
  setItem(key: string, value: string): void;
}

const DEFAULT_STATE: InstallPromptStorageState = {
  visits: 0,
  dismissed_at: null,
  installed: false,
};

// Dự phòng trong bộ nhớ RAM khi trình duyệt chặn sessionStorage (chế độ ẩn danh nghiêm ngặt),
// tránh mỗi lần chuyển trang trong cùng phiên lại cộng thêm visits.
let memorySessionCounted = false;
let memoryState: InstallPromptStorageState = { ...DEFAULT_STATE };

function defaultLocalStorage(): StorageLike | null {
  if (typeof window === "undefined") return null;
  try {
    return window.localStorage;
  } catch {
    return null;
  }
}

function defaultSessionStorage(): StorageLike | null {
  if (typeof window === "undefined") return null;
  try {
    return window.sessionStorage;
  } catch {
    return null;
  }
}

export function parsePromptState(raw: string | null): InstallPromptStorageState {
  if (!raw) return { ...DEFAULT_STATE };
  let parsed: unknown;
  try {
    parsed = JSON.parse(raw);
  } catch {
    return { ...DEFAULT_STATE };
  }
  if (!parsed || typeof parsed !== "object" || Array.isArray(parsed)) {
    return { ...DEFAULT_STATE };
  }
  const obj = parsed as Record<string, unknown>;
  const visits =
    typeof obj.visits === "number" && Number.isFinite(obj.visits) && obj.visits >= 0
      ? Math.floor(obj.visits)
      : 0;
  const dismissedAt =
    typeof obj.dismissed_at === "number" && Number.isFinite(obj.dismissed_at)
      ? obj.dismissed_at
      : null;
  const installed = obj.installed === true;
  return {
    visits,
    dismissed_at: dismissedAt,
    installed,
  };
}

export function readPromptState(local: StorageLike | null = defaultLocalStorage()): InstallPromptStorageState {
  if (!local) return { ...memoryState };
  try {
    return parsePromptState(local.getItem(INSTALL_PROMPT_STORAGE_KEY));
  } catch {
    return { ...memoryState };
  }
}

export function writePromptState(
  state: InstallPromptStorageState,
  local: StorageLike | null = defaultLocalStorage()
): void {
  const normalized: InstallPromptStorageState = {
    visits: Math.max(0, Math.floor(state.visits || 0)),
    dismissed_at: typeof state.dismissed_at === "number" && Number.isFinite(state.dismissed_at) ? state.dismissed_at : null,
    installed: Boolean(state.installed),
  };
  memoryState = normalized;
  if (!local) return;
  try {
    local.setItem(INSTALL_PROMPT_STORAGE_KEY, JSON.stringify(normalized));
  } catch {
    // Trình duyệt chặn ghi storage — giữ bản RAM cho phiên hiện tại.
  }
}

/**
 * Tăng số lần mở Shop tối đa 1 lần cho mỗi phiên trình duyệt (chưa có `shop_install_visit_v1`).
 */
export function recordVisitOnce(
  local: StorageLike | null = defaultLocalStorage(),
  session: StorageLike | null = defaultSessionStorage()
): InstallPromptStorageState {
  const current = readPromptState(local);
  const usingBrowserDefault = local === defaultLocalStorage() && session === defaultSessionStorage();

  let alreadyCounted = false;
  if (session) {
    try {
      alreadyCounted = session.getItem(INSTALL_VISIT_SESSION_KEY) === "1";
    } catch {
      alreadyCounted = usingBrowserDefault && memorySessionCounted;
    }
  } else if (usingBrowserDefault) {
    alreadyCounted = memorySessionCounted;
  }

  if (alreadyCounted) return current;

  if (session) {
    try {
      session.setItem(INSTALL_VISIT_SESSION_KEY, "1");
    } catch {
      // bỏ qua
    }
  }
  if (usingBrowserDefault) {
    memorySessionCounted = true;
  }

  const next: InstallPromptStorageState = {
    ...current,
    visits: current.visits + 1,
  };
  writePromptState(next, local);
  return next;
}

export function recordPromptDismissed(
  now: number = Date.now(),
  local: StorageLike | null = defaultLocalStorage()
): InstallPromptStorageState {
  const current = readPromptState(local);
  const next: InstallPromptStorageState = {
    ...current,
    dismissed_at: now,
  };
  writePromptState(next, local);
  return next;
}

export function recordPromptInstalled(
  local: StorageLike | null = defaultLocalStorage()
): InstallPromptStorageState {
  const current = readPromptState(local);
  const next: InstallPromptStorageState = {
    ...current,
    installed: true,
  };
  writePromptState(next, local);
  return next;
}
