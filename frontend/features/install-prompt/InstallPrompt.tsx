"use client";

import { usePathname } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { useCart } from "@/components/CartContext";
import Button from "@/components/ui/Button";
import { cx } from "@/components/ui/cx";
import { PWA_ENABLED } from "@/features/pwa/config";
import { hasLaunchedAsApp, isStandalone } from "@/features/pwa/displayMode";
import { detectPlatform, type BrowserPlatform } from "./browserDetect";
import {
  hasDeferredInstallPrompt,
  subscribeInstallEvent,
  triggerNativeInstall,
  wasAppInstalled,
} from "./installEvent";
import {
  recordPromptDismissed,
  recordPromptInstalled,
  recordVisitOnce,
  type InstallPromptStorageState,
} from "./installStorage";
import IosInstallGuide from "./IosInstallGuide";
import {
  normalizePathname,
  shouldShow,
  type InstallPromptContext,
} from "./promptRules";
import s from "./InstallPrompt.module.css";

export interface InstallPromptProps {
  /** default: từ lần mở thứ 2 ở trang cho phép · order_paid: trang đơn đã thanh toán · off: ẩn. */
  context?: InstallPromptContext;
  /** Trang đang hiện thanh điều hướng đáy trên điện thoại (mặc định true). */
  hasBottomNav?: boolean;
  /** Báo trạng thái hiển thị cho khung trang để cộng đệm đáy và dời nút nổi. */
  onVisibilityChange?: (visible: boolean) => void;
}

function focusMainContent(): void {
  if (typeof document === "undefined") return;
  window.requestAnimationFrame(() => {
    document.getElementById("main-content")?.focus();
  });
}

/**
 * Dải gợi ý thêm Cá Về vào màn hình chính (S4 Android, S5 iPhone, S6 Zalo/Facebook — 02a U2/U3a/U4, 02b §5.4).
 * Không cướp tiêu điểm, không chặn thao tác mua, không phát sinh yêu cầu mạng khi bấm "Để sau".
 */
export default function InstallPrompt({
  context = "default",
  hasBottomNav = true,
  onVisibilityChange,
}: InstallPromptProps) {
  const pathname = usePathname() || "/";
  const { lineCount } = useCart();
  const barRef = useRef<HTMLElement>(null);

  const [ready, setReady] = useState(false);
  const [platform, setPlatform] = useState<BrowserPlatform>("unknown");
  const [standalone, setStandalone] = useState(false);
  const [hasInstallEvent, setHasInstallEvent] = useState(false);
  const [storageState, setStorageState] = useState<InstallPromptStorageState>({
    visits: 0,
    dismissed_at: null,
    installed: false,
  });
  const [installing, setInstalling] = useState(false);
  const [guideOpen, setGuideOpen] = useState(false);
  const [logoBroken, setLogoBroken] = useState(false);

  useEffect(() => {
    const recorded = recordVisitOnce();
    setPlatform(detectPlatform());
    setStandalone(isStandalone());
    setHasInstallEvent(hasDeferredInstallPrompt());
    setStorageState({
      ...recorded,
      installed: recorded.installed || hasLaunchedAsApp() || wasAppInstalled(),
    });
    setReady(true);

    const unsubscribe = subscribeInstallEvent(() => {
      setHasInstallEvent(hasDeferredInstallPrompt());
      if (wasAppInstalled()) {
        setStorageState((prev) => ({ ...prev, installed: true }));
      }
    });

    let mq: MediaQueryList | null = null;
    const onDisplayModeChange = () => setStandalone(isStandalone());
    try {
      mq = window.matchMedia?.("(display-mode: standalone)") ?? null;
      mq?.addEventListener("change", onDisplayModeChange);
    } catch {
      // bỏ qua trình duyệt cũ
    }

    return () => {
      unsubscribe();
      mq?.removeEventListener("change", onDisplayModeChange);
    };
  }, []);

  useEffect(() => {
    setGuideOpen(false);
  }, [pathname]);

  const normalizedPath = normalizePathname(pathname);
  // Trên /shop/ khi giỏ có hàng thì CartBar đang dính đáy -> tạm nhường chỗ để không đè nút "Xem giỏ" / "Chọn mua" (02a §2.2, S4-AC1).
  const hasBottomOverlay = normalizedPath === "/shop/" && lineCount > 0;

  const variant = ready
    ? shouldShow({
        platform,
        standalone,
        pwaEnabled: PWA_ENABLED,
        hasInstallEvent,
        visits: storageState.visits,
        dismissedAt: storageState.dismissed_at,
        installed: storageState.installed,
        context,
        pathname: normalizedPath,
        now: Date.now(),
        hasBottomOverlay,
      })
    : null;

  const visible = variant !== null;

  useEffect(() => {
    onVisibilityChange?.(visible);
    if (!visible) {
      delete document.body.dataset.installPrompt;
      document.documentElement.style.removeProperty("--install-prompt-h");
      return;
    }

    document.body.dataset.installPrompt = "1";
    const el = barRef.current;
    const updateHeight = () => {
      const h = el ? Math.ceil(el.getBoundingClientRect().height) : 0;
      if (h > 0) {
        document.documentElement.style.setProperty("--install-prompt-h", `${h}px`);
      }
    };
    updateHeight();

    const ro = typeof ResizeObserver !== "undefined" && el ? new ResizeObserver(updateHeight) : null;
    if (el && ro) ro.observe(el);

    return () => {
      ro?.disconnect();
      delete document.body.dataset.installPrompt;
      document.documentElement.style.removeProperty("--install-prompt-h");
    };
  }, [visible, onVisibilityChange]);

  const dismissForThirtyDays = useCallback((moveFocusToMain: boolean) => {
    const next = recordPromptDismissed(Date.now());
    setGuideOpen(false);
    setStorageState((prev) => ({
      ...prev,
      dismissed_at: next.dismissed_at,
    }));
    if (moveFocusToMain) {
      focusMainContent();
    }
  }, []);

  const handleBarDismiss = useCallback(() => {
    const focusInsideBar = Boolean(barRef.current && barRef.current.contains(document.activeElement));
    dismissForThirtyDays(focusInsideBar);
  }, [dismissForThirtyDays]);

  const handleGuideDismiss = useCallback(() => {
    dismissForThirtyDays(true);
  }, [dismissForThirtyDays]);

  const handleInstallClick = useCallback(async () => {
    if (installing) return;
    setInstalling(true);
    const focusInsideBar = Boolean(barRef.current && barRef.current.contains(document.activeElement));
    const outcome = await triggerNativeInstall();
    setInstalling(false);

    if (outcome === "accepted") {
      const next = recordPromptInstalled();
      setStorageState((prev) => ({ ...prev, installed: next.installed }));
    } else {
      const next = recordPromptDismissed(Date.now());
      setStorageState((prev) => ({ ...prev, dismissed_at: next.dismissed_at }));
    }

    if (focusInsideBar) {
      focusMainContent();
    }
  }, [installing]);

  if (!variant) return null;

  const isTwoLineHint = variant === "in_app_hint";
  const hasPrimaryAction = variant === "android_install" || variant === "ios_guide";

  const mainCopy =
    variant === "in_app_hint"
      ? "Mở bằng trình duyệt để thêm Cá Về vào màn hình chính"
      : variant === "ios_open_safari"
        ? "Mở bằng Safari để thêm Cá Về vào màn hình chính"
        : "Thêm Cá Về vào màn hình chính để lần sau đặt nhanh";

  return (
    <>
      <aside
        ref={barRef}
        role="region"
        aria-label="Gợi ý thêm Cá Về vào màn hình chính"
        data-testid="install-prompt"
        data-variant={variant}
        className={cx(s.bar, hasBottomNav ? s.withBottomNav : s.withoutBottomNav)}
      >
        <div className={s.inner}>
          <div className={s.info}>
            <span className={s.appMark} aria-hidden="true">
              {!logoBroken ? (
                <img
                  src="/brand/icon-192.png"
                  alt=""
                  width={36}
                  height={36}
                  className={s.appMarkImg}
                  onError={() => setLogoBroken(true)}
                />
              ) : (
                <span className={s.appMarkText}>Cá Về</span>
              )}
            </span>
            <div className={s.copy}>
              <p className={cx(s.mainLine, isTwoLineHint && s.mainLineStrong)}>{mainCopy}</p>
              {isTwoLineHint ? (
                <p className={s.subLine}>Bấm ••• ở góc trên, chọn Mở bằng trình duyệt.</p>
              ) : null}
            </div>
          </div>

          <div className={s.actions}>
            <Button
              variant={hasPrimaryAction ? "ghost" : "secondary"}
              size="md"
              onClick={handleBarDismiss}
            >
              Để sau
            </Button>

            {variant === "android_install" ? (
              <Button
                variant="primary"
                size="md"
                className={s.installBtn}
                disabled={installing}
                onClick={handleInstallClick}
              >
                Cài
              </Button>
            ) : variant === "ios_guide" ? (
              <Button
                variant="primary"
                size="md"
                onClick={() => setGuideOpen(true)}
              >
                Xem cách
              </Button>
            ) : null}
          </div>
        </div>
      </aside>

      {variant === "ios_guide" ? (
        <IosInstallGuide
          open={guideOpen}
          onClose={() => setGuideOpen(false)}
          onDismiss={handleGuideDismiss}
        />
      ) : null}
    </>
  );
}
