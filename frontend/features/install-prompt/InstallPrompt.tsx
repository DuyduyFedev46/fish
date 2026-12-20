"use client";

import { usePathname, useRouter } from "next/navigation";
import { useCallback, useEffect, useLayoutEffect, useState } from "react";
import Button from "@/components/ui/Button";
import IconButton from "@/components/ui/IconButton";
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
import {
  normalizePathname,
  shouldShow,
  type InstallPromptContext,
} from "./promptRules";
import {
  clearInstallPromptReserve,
  setInstallPromptReserve,
} from "./reserveScript";
import s from "./InstallPrompt.module.css";

const useIsomorphicLayoutEffect =
  typeof window !== "undefined" ? useLayoutEffect : useEffect;

export const INSTALL_APP_HREF = "/install-app/";

export interface InstallPromptProps {
  /** default: hiện ở trang cho phép · order_paid: trang đơn đã thanh toán · off: ẩn. */
  context?: InstallPromptContext;
}

function focusMainContent(): void {
  if (typeof document === "undefined") return;
  window.requestAnimationFrame(() => {
    document.getElementById("main-content")?.focus();
  });
}

/**
 * Thanh mỏng gợi ý cài app Cá Về nằm trên cùng trang Shop, phía trên `ShopHeader` (shop-install-topbar IT-1).
 * Hiện từ lần mở đầu tiên trên mọi trình duyệt điện thoại, không cướp tiêu điểm, không phát sinh yêu cầu mạng.
 */
export default function InstallPrompt({
  context = "default",
}: InstallPromptProps) {
  const pathname = usePathname() || "/";
  const router = useRouter();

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
  const [logoBroken, setLogoBroken] = useState(false);

  useIsomorphicLayoutEffect(() => {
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
        clearInstallPromptReserve();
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

  const normalizedPath = normalizePathname(pathname);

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
      })
    : null;

  // Đồng bộ thuộc tính chừa chỗ trên <html> khi quyết định không hiện, bấm X hoặc đổi trang phía client (LD-1).
  useIsomorphicLayoutEffect(() => {
    if (!PWA_ENABLED || context === "off") {
      clearInstallPromptReserve();
      return;
    }
    if (!ready) return;
    if (variant) {
      setInstallPromptReserve();
    } else {
      clearInstallPromptReserve();
    }
  }, [context, ready, variant]);

  const handleDismiss = useCallback(() => {
    clearInstallPromptReserve();
    const next = recordPromptDismissed(Date.now());
    setStorageState((prev) => ({
      ...prev,
      dismissed_at: next.dismissed_at,
    }));
    focusMainContent();
  }, []);

  const handleInstallClick = useCallback(async () => {
    if (installing) return;

    if (variant === "native_install" && hasDeferredInstallPrompt()) {
      setInstalling(true);
      const outcome = await triggerNativeInstall();
      setInstalling(false);

      if (outcome === "accepted") {
        clearInstallPromptReserve();
        const next = recordPromptInstalled();
        setStorageState((prev) => ({ ...prev, installed: next.installed }));
        focusMainContent();
        return;
      }

      if (outcome === "unavailable") {
        router.push(INSTALL_APP_HREF);
      }
      // outcome === "dismissed": khách huỷ ở hộp hệ điều hành -> giữ thanh, không tính là bấm X (IT-1-AC4).
      return;
    }

    router.push(INSTALL_APP_HREF);
  }, [installing, router, variant]);

  if (!PWA_ENABLED || context === "off") return null;

  return (
    <div className={s.slot} data-install-slot="">
      {variant ? (
        <aside
          role="region"
          aria-label="Gợi ý cài app"
          data-testid="install-prompt"
          data-variant={variant}
          className={s.bar}
        >
          <div className={s.inner}>
            <span className={s.appMark} aria-hidden="true">
              {!logoBroken ? (
                <img
                  src="/brand/icon-192.png"
                  alt=""
                  width={30}
                  height={30}
                  className={s.appMarkImg}
                  onError={() => setLogoBroken(true)}
                />
              ) : (
                <span className={s.appMarkText}>Cá Về</span>
              )}
            </span>

            <p className={s.mainLine}>Cài app Cá Về để lần sau đặt nhanh</p>

            <div className={s.actions}>
              <Button
                variant="primary"
                size="md"
                shape="pill"
                className={s.installBtn}
                disabled={installing}
                onClick={handleInstallClick}
              >
                Cài
              </Button>
              <IconButton
                label="Đóng gợi ý cài app"
                icon="close"
                variant="close"
                iconSize={18}
                onClick={handleDismiss}
              />
            </div>
          </div>
        </aside>
      ) : null}
    </div>
  );
}
