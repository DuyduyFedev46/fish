import { PWA_ENABLED } from "@/features/pwa/config";
import { recordPromptInstalled } from "./installStorage";

/**
 * Bắt sự kiện `beforeinstallprompt` và `appinstalled` ở cấp module cho ERP console (EI-1 AC3, 02b §1).
 * Không dùng `instanceof BeforeInstallPromptEvent` vì không có trong `lib.dom` và e2e phát sự kiện giả.
 */
export interface InstallChoiceResult {
  outcome: "accepted" | "dismissed";
  platform?: string;
}

export interface DeferredInstallPromptEvent extends Event {
  prompt: () => Promise<unknown> | void;
  userChoice: Promise<InstallChoiceResult>;
}

let deferredPrompt: DeferredInstallPromptEvent | null = null;
let installedEventFired = false;
let listenersAttached = false;
const subscribers = new Set<() => void>();

function notifySubscribers(): void {
  for (const listener of Array.from(subscribers)) {
    listener();
  }
}

export function isDeferredInstallPromptEvent(event: unknown): event is DeferredInstallPromptEvent {
  if (!event || typeof event !== "object") return false;
  const candidate = event as Partial<DeferredInstallPromptEvent>;
  return (
    typeof candidate.prompt === "function" &&
    candidate.userChoice != null &&
    typeof (candidate.userChoice as Promise<InstallChoiceResult>).then === "function"
  );
}

function attachModuleListeners(): void {
  if (listenersAttached || typeof window === "undefined" || !PWA_ENABLED) return;
  listenersAttached = true;

  window.addEventListener("beforeinstallprompt", (event: Event) => {
    if (!isDeferredInstallPromptEvent(event)) return;
    event.preventDefault();
    deferredPrompt = event;
    notifySubscribers();
  });

  window.addEventListener("appinstalled", () => {
    deferredPrompt = null;
    installedEventFired = true;
    recordPromptInstalled();
    notifySubscribers();
  });
}

attachModuleListeners();

export function hasDeferredInstallPrompt(): boolean {
  return deferredPrompt !== null;
}

export function wasAppInstalled(): boolean {
  return installedEventFired;
}

export function subscribeInstallEvent(listener: () => void): () => void {
  attachModuleListeners();
  subscribers.add(listener);
  return () => {
    subscribers.delete(listener);
  };
}

/**
 * Mở hộp xác nhận cài đặt của trình duyệt (Chrome/Edge trên Android hoặc máy tính).
 * Mỗi sự kiện `beforeinstallprompt` chỉ được gọi `prompt()` một lần.
 */
export async function triggerNativeInstall(): Promise<"accepted" | "dismissed" | "unavailable"> {
  const current = deferredPrompt;
  if (!current) return "unavailable";
  deferredPrompt = null;
  notifySubscribers();

  try {
    await current.prompt();
    const choice = await current.userChoice;
    return choice?.outcome === "accepted" ? "accepted" : "dismissed";
  } catch {
    return "dismissed";
  }
}
