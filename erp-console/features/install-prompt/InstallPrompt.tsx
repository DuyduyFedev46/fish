"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useLayoutEffect, useState } from "react";
import { PWA_ENABLED } from "@/features/pwa/config";
import { hasLaunchedAsApp, isStandalone } from "@/features/pwa/displayMode";
import { Icon } from "@/shared/ui/Icon";
import { detectPlatform, type BrowserPlatform } from "./browserDetect";
import { focusMainContent } from "./focusMain";
import {
  hasDeferredInstallPrompt,
  subscribeInstallEvent,
  triggerNativeInstall,
  wasAppInstalled,
} from "./installEvent";
import {
  readPromptState,
  recordPromptDismissed,
  recordPromptInstalled,
  type InstallPromptStorageState,
} from "./installStorage";
import {
  INSTALL_PROMPT_BUTTON_LABEL,
  INSTALL_PROMPT_GUIDE_TEXT_LABEL,
  normalizePathname,
  shouldShow,
} from "./promptRules";
import s from "./InstallPrompt.module.css";

const useIsomorphicLayoutEffect =
  typeof window !== "undefined" ? useLayoutEffect : useEffect;

export const INSTALL_APP_HREF = "/install-app/";

export interface InstallPromptProps {
  /** Đường dẫn hiện tại từ khung cha (Shell hoặc LoginScreen). */
  pathname?: string;
}

/**
 * Thanh mỏng gợi ý cài app Cá Về Quản lý ở đầu màn đăng nhập và đầu cột nội dung Shell (EI-1 AC3, AC5, 02b §4.1, §4.2).
 * Không cướp tiêu điểm, không gửi yêu cầu mạng, nút X nhớ theo máy.
 */
export default function InstallPrompt({ pathname }: InstallPromptProps) {
  const router = useRouter();

  const [ready, setReady] = useState(false);
  const [browserPath, setBrowserPath] = useState("/");
  const [platform, setPlatform] = useState<BrowserPlatform>("unknown");
  const [standalone, setStandalone] = useState(false);
  const [hasInstallEvent, setHasInstallEvent] = useState(false);
  const [storageState, setStorageState] = useState<InstallPromptStorageState>({
    dismissed_at: null,
    installed: false,
  });
  const [installing, setInstalling] = useState(false);
  const [logoBroken, setLogoBroken] = useState(false);

  useIsomorphicLayoutEffect(() => {
    const stored = readPromptState();
    setBrowserPath(window.location.pathname || "/");
    setPlatform(detectPlatform());
    setStandalone(isStandalone());
    setHasInstallEvent(hasDeferredInstallPrompt());
    setStorageState({
      dismissed_at: stored.dismissed_at,
      installed: stored.installed || hasLaunchedAsApp() || wasAppInstalled(),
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

  const activePathname = normalizePathname(pathname ?? browserPath);

  const variant = ready
    ? shouldShow({
        platform,
        standalone,
        pwaEnabled: PWA_ENABLED,
        hasInstallEvent,
        dismissedAt: storageState.dismissed_at,
        installed: storageState.installed,
        pathname: activePathname,
      })
    : null;

  const navigateToGuide = useCallback(() => {
    if (typeof router.push === "function") {
      router.push(INSTALL_APP_HREF);
    } else if (typeof window !== "undefined") {
      window.location.assign(INSTALL_APP_HREF);
    }
  }, [router]);

  const handleDismiss = useCallback(() => {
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
        const next = recordPromptInstalled();
        setStorageState((prev) => ({ ...prev, installed: next.installed }));
        focusMainContent();
        return;
      }

      if (outcome === "unavailable") {
        navigateToGuide();
      }
      return;
    }

    navigateToGuide();
  }, [installing, navigateToGuide, variant]);

  if (!PWA_ENABLED || !variant) return null;

  return (
    <aside
      role="region"
      aria-label="Gợi ý cài app"
      data-testid="install-prompt"
      data-variant={variant}
      className={`install-bar ${s.bar}`}
    >
      <div className={s.inner}>
        <span className={s.appMark} aria-hidden="true">
          {!logoBroken ? (
            // eslint-disable-next-line @next/next/no-img-element
            <img
              src="/brand/icon-192.png"
              alt=""
              width={26}
              height={26}
              className={s.appMarkImg}
              onError={() => setLogoBroken(true)}
            />
          ) : (
            <span className={s.appMarkText}>CV</span>
          )}
        </span>

        <p className={s.mainLine}>Cài app Cá Về Quản lý</p>

        <div className={s.actions}>
          {variant === "guide_text" ? (
            <Link href={INSTALL_APP_HREF} className={s.guideLink}>
              {INSTALL_PROMPT_GUIDE_TEXT_LABEL}
            </Link>
          ) : (
            <button
              type="button"
              className={s.installBtn}
              disabled={installing}
              onClick={handleInstallClick}
            >
              <span className={s.installBtnPill}>{INSTALL_PROMPT_BUTTON_LABEL}</span>
            </button>
          )}
          <button
            type="button"
            className={s.closeBtn}
            aria-label="Đóng gợi ý cài app"
            onClick={handleDismiss}
          >
            <Icon name="close" />
          </button>
        </div>
      </div>
    </aside>
  );
}
