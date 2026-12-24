export interface FocusableElement {
  focus(options?: FocusOptions): void;
}

export interface MainContentDocumentLike {
  getElementById(elementId: string): FocusableElement | null;
  querySelector?(selector: string): FocusableElement | null;
}

export type FrameScheduler = (callback: () => void) => unknown;

/**
 * Chuyển tiêu điểm bàn phím / trình đọc màn hình về `#main` (Shell) hoặc `.login` (LoginScreen)
 * sau khi ẩn thanh cài app mà không cuộn trang (`preventScroll: true` — 02b §1, §4.2).
 */
export function focusMainContent(
  doc: MainContentDocumentLike | null = typeof document === "undefined" ? null : document,
  schedule: FrameScheduler = typeof window !== "undefined" && typeof window.requestAnimationFrame === "function"
    ? (cb) => window.requestAnimationFrame(cb)
    : (cb) => cb()
): void {
  if (!doc) return;
  schedule(() => {
    const target = doc.getElementById("main") ?? doc.querySelector?.(".login") ?? null;
    if (!target) return;
    try {
      target.focus({ preventScroll: true });
    } catch {
      target.focus();
    }
  });
}
