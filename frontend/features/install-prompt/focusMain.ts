export interface FocusableElement {
  focus(options?: FocusOptions): void;
}

export interface MainContentDocumentLike {
  getElementById(elementId: string): FocusableElement | null;
}

export type FrameScheduler = (callback: () => void) => unknown;

/**
 * Chuyển tiêu điểm bàn phím / trình đọc màn hình về `#main-content` sau khi ẩn thanh cài app (IT-1-AC10),
 * nhưng không cuộn khung nhìn (`preventScroll: true` — sửa lỗi B1 của LD-1-AC3).
 */
export function focusMainContent(
  doc: MainContentDocumentLike | null = typeof document === "undefined" ? null : document,
  schedule: FrameScheduler = typeof window !== "undefined" && typeof window.requestAnimationFrame === "function"
    ? (cb) => window.requestAnimationFrame(cb)
    : (cb) => cb()
): void {
  if (!doc) return;
  schedule(() => {
    const target = doc.getElementById("main-content");
    if (!target) return;
    try {
      target.focus({ preventScroll: true });
    } catch {
      target.focus();
    }
  });
}
