/**
 * Lưu trữ cờ kỹ thuật của thanh gợi ý cài app ERP (EI-1 AC5, 02b §1, §4.2).
 * Tuyệt đối chỉ lưu mốc ẩn (dismissed_at) và cờ đã cài (installed) — không visits, không sessionStorage, không dữ liệu cá nhân (bất biến 9).
 */
export const INSTALL_PROMPT_STORAGE_KEY = "erp_install_prompt_v1";

export interface InstallPromptStorageState {
  dismissed_at: number | null;
  installed: boolean;
}

export interface StorageLike {
  getItem(key: string): string | null;
  setItem(key: string, value: string): void;
}

const DEFAULT_STATE: InstallPromptStorageState = {
  dismissed_at: null,
  installed: false,
};

let memoryState: InstallPromptStorageState = { ...DEFAULT_STATE };

function defaultLocalStorage(): StorageLike | null {
  if (typeof window === "undefined") return null;
  try {
    return window.localStorage;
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
  const dismissedAt =
    typeof obj.dismissed_at === "number" && Number.isFinite(obj.dismissed_at)
      ? obj.dismissed_at
      : null;
  const installed = obj.installed === true;
  return {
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
    dismissed_at:
      typeof state.dismissed_at === "number" && Number.isFinite(state.dismissed_at)
        ? state.dismissed_at
        : null,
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
