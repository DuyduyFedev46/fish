"use client";

import { useCallback, useEffect, useRef, useState, type KeyboardEvent } from "react";
import ShopFrame from "@/components/ShopFrame";
import Banner from "@/components/ui/Banner";
import Button from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import Skeleton from "@/components/ui/Skeleton";
import { useToast } from "@/components/ui/Toast";
import { PWA_ENABLED } from "@/features/pwa/config";
import { isStandalone } from "@/features/pwa/displayMode";
import AndroidInstallGuide from "./AndroidInstallGuide";
import {
  detectAndroidBrowser,
  detectInAppHostOs,
  detectPlatform,
  type AndroidBrowser,
  type BrowserPlatform,
  type InAppHostOs,
} from "./browserDetect";
import {
  hasDeferredInstallPrompt,
  subscribeInstallEvent,
  triggerNativeInstall,
  wasAppInstalled,
} from "./installEvent";
import { recordPromptInstalled } from "./installStorage";
import IosInstallGuide from "./IosInstallGuide";
import {
  INSTALL_PROMPT_BUTTON_LABEL,
  INSTALL_TAB_LABELS,
  resolveDefaultInstallTab,
  resolveInstallGuideBranch,
  type InstallGuideTab,
} from "./promptRules";
import s from "./InstallAppScreen.module.css";

function getShopHomeUrl(): string {
  if (typeof window === "undefined") return "/";
  return `${window.location.origin}/`;
}

async function copyTextToClipboard(text: string): Promise<boolean> {
  if (typeof navigator !== "undefined" && navigator.clipboard?.writeText) {
    try {
      await navigator.clipboard.writeText(text);
      return true;
    } catch {
      // Lùi về execCommand khi WebView nhúng chặn Clipboard API.
    }
  }
  if (typeof document === "undefined") return false;
  try {
    const textarea = document.createElement("textarea");
    textarea.value = text;
    textarea.readOnly = true;
    textarea.setAttribute("aria-hidden", "true");
    textarea.style.position = "fixed";
    textarea.style.top = "-9999px";
    textarea.style.opacity = "0";
    document.body.appendChild(textarea);
    textarea.select();
    textarea.setSelectionRange(0, text.length);
    const copied = document.execCommand("copy");
    document.body.removeChild(textarea);
    return copied;
  } catch {
    return false;
  }
}

/**
 * Màn hướng dẫn cài app Cá Về `/install-app/` với 2 thẻ chọn "iPhone (Safari)" và "Android (Chrome)"
 * luôn xem được, mở sẵn thẻ đúng máy (shop-install-topbar IT-2, low-debt-cleanup LD-6, LD-7).
 */
export default function InstallAppScreen() {
  const toast = useToast();

  const [ready, setReady] = useState(!PWA_ENABLED);
  const [platform, setPlatform] = useState<BrowserPlatform>("unknown");
  const [androidBrowser, setAndroidBrowser] = useState<AndroidBrowser>("other");
  const [inAppHostOs, setInAppHostOs] = useState<InAppHostOs>("other");
  const [activeTab, setActiveTab] = useState<InstallGuideTab>("ios");
  const [standalone, setStandalone] = useState(false);
  const [hasInstallEvent, setHasInstallEvent] = useState(false);
  const [installing, setInstalling] = useState(false);
  const [installedJustNow, setInstalledJustNow] = useState(false);
  const [copyFeedback, setCopyFeedback] = useState<string | null>(null);
  const [logoBroken, setLogoBroken] = useState(false);

  const iosTabRef = useRef<HTMLButtonElement | null>(null);
  const androidTabRef = useRef<HTMLButtonElement | null>(null);

  useEffect(() => {
    if (!PWA_ENABLED) return;

    const detectedPlatform = detectPlatform();
    const detectedAndroidBrowser = detectAndroidBrowser();
    const detectedHostOs = detectInAppHostOs();

    setPlatform(detectedPlatform);
    setAndroidBrowser(detectedAndroidBrowser);
    setInAppHostOs(detectedHostOs);
    setActiveTab(
      resolveDefaultInstallTab({
        platform: detectedPlatform,
        inAppHostOs: detectedHostOs,
      })
    );
    setStandalone(isStandalone());
    setHasInstallEvent(hasDeferredInstallPrompt());
    setInstalledJustNow(wasAppInstalled());
    setReady(true);

    const unsubscribe = subscribeInstallEvent(() => {
      setHasInstallEvent(hasDeferredInstallPrompt());
      if (wasAppInstalled()) {
        setInstalledJustNow(true);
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

  const handleCopyShopLink = useCallback(async () => {
    const shopUrl = getShopHomeUrl();
    const ok = await copyTextToClipboard(shopUrl);
    if (ok) {
      setCopyFeedback(`Đã chép địa chỉ Shop (${shopUrl}). Bạn mở Safari hoặc Chrome và dán vào thanh địa chỉ.`);
      toast.show({ message: "Đã chép địa chỉ Shop", tone: "success" });
    } else {
      setCopyFeedback(`Chưa tự chép được. Bạn chép tay địa chỉ này: ${shopUrl}`);
    }
  }, [toast]);

  const handleNativeInstall = useCallback(async () => {
    if (installing) return;
    setInstalling(true);
    const outcome = await triggerNativeInstall();
    setInstalling(false);

    if (outcome === "accepted") {
      recordPromptInstalled();
      setInstalledJustNow(true);
    }
  }, [installing]);

  const selectAndFocusTab = useCallback((nextTab: InstallGuideTab) => {
    setActiveTab(nextTab);
    const ref = nextTab === "ios" ? iosTabRef : androidTabRef;
    ref.current?.focus();
  }, []);

  const handleTabKeyDown = useCallback(
    (event: KeyboardEvent<HTMLButtonElement>, currentTab: InstallGuideTab) => {
      if (event.key === "ArrowRight" || event.key === "ArrowLeft") {
        event.preventDefault();
        selectAndFocusTab(currentTab === "ios" ? "android" : "ios");
      } else if (event.key === "Home") {
        event.preventDefault();
        selectAndFocusTab("ios");
      } else if (event.key === "End") {
        event.preventDefault();
        selectAndFocusTab("android");
      }
    },
    [selectAndFocusTab]
  );

  const branch = resolveInstallGuideBranch({
    pwaEnabled: PWA_ENABLED,
    standalone,
    platform,
    hasInstallEvent,
  });

  const showGuideTabs = ready && branch !== "pwa_disabled" && branch !== "already_in_app";
  const hasPrimaryCtaAbove =
    ready && (branch === "in_app" || (branch === "android_native" && activeTab === "android"));

  const headingText =
    branch === "pwa_disabled"
      ? "Sắp có app Cá Về"
      : branch === "already_in_app"
        ? "Bạn đang dùng app Cá Về rồi"
        : "Cài app Cá Về";

  return (
    <ShopFrame
      header="sub"
      title="Cài app Cá Về"
      footer="full"
      bottomNav={false}
      backHref="/"
      tone="muted"
      installPrompt="off"
    >
      <div
        className={s.page}
        data-testid="install-app-screen"
        data-branch={ready ? branch : "loading"}
        data-host-os={ready ? inAppHostOs : undefined}
        data-active-tab={showGuideTabs ? activeTab : undefined}
      >
        <header className={s.hero}>
          <span className={s.appMark} aria-hidden="true">
            {!logoBroken ? (
              <img
                src="/brand/icon-192.png"
                alt=""
                width={56}
                height={56}
                className={s.appMarkImg}
                onError={() => setLogoBroken(true)}
              />
            ) : (
              <span className={s.appMarkText}>Cá Về</span>
            )}
          </span>
          <h1 className={s.title}>{headingText}</h1>
          {ready && branch === "pwa_disabled" ? (
            <p className={s.lead}>
              Bạn vẫn xem hải sản và đặt hàng trực tiếp trên trang web Cá Về như bình thường.
            </p>
          ) : null}
          {ready && branch === "already_in_app" ? (
            <p className={s.lead}>
              Biểu tượng Cá Về đã có trên màn hình chính điện thoại của bạn.
            </p>
          ) : null}
          {ready && branch === "desktop" ? (
            <p className={s.lead}>Mở trang này trên điện thoại để cài app Cá Về.</p>
          ) : null}
          {showGuideTabs && branch !== "desktop" && branch !== "in_app" ? (
            <p className={s.lead}>Thêm biểu tượng Cá Về lên màn hình chính để lần sau đặt hàng nhanh.</p>
          ) : null}
        </header>

        {!ready ? (
          <div className={s.loadingBox} role="status" aria-busy="true" aria-label="Đang nhận diện trình duyệt">
            <Skeleton width="72%" height={18} />
            <Skeleton width="100%" height={56} />
            <Skeleton width="100%" height={56} />
          </div>
        ) : null}

        {ready && installedJustNow && branch !== "already_in_app" && branch !== "pwa_disabled" ? (
          <Banner tone="success" live="polite" title="Đã cài app Cá Về">
            Biểu tượng Cá Về sẽ hiện trên màn hình chính điện thoại của bạn.
          </Banner>
        ) : null}

        {ready && branch === "in_app" ? (
          <div className={s.calloutBox} data-testid="in-app-callout">
            <p className={s.calloutTitle}>
              Bấm ••• (hoặc ⋮) ở góc trên rồi chọn “Mở bằng trình duyệt”
            </p>
            <p className={s.calloutDesc}>
              Ứng dụng nhắn tin hoặc mạng xã hội không tự cài được biểu tượng. Bạn mở sang Safari (iPhone) hoặc Chrome (Android), hoặc chép địa chỉ Shop bên dưới:
            </p>
            <Button
              variant="primary"
              size="lg"
              shape="pill"
              fullWidth
              iconStart={<Icon name="copy" size={18} />}
              onClick={handleCopyShopLink}
            >
              Chép link
            </Button>
            {copyFeedback ? (
              <p className={s.copyStatus} role="status" aria-live="polite">
                {copyFeedback}
              </p>
            ) : null}
          </div>
        ) : null}

        {showGuideTabs ? (
          <div className={s.tabsSection} data-testid="install-guide-tabs">
            <div
              role="tablist"
              aria-label="Chọn hướng dẫn theo điện thoại"
              className={s.tabList}
            >
              <button
                ref={iosTabRef}
                id="install-tab-ios"
                type="button"
                role="tab"
                aria-selected={activeTab === "ios"}
                aria-controls="install-panel-ios"
                tabIndex={activeTab === "ios" ? 0 : -1}
                className={s.tabBtn}
                onClick={() => setActiveTab("ios")}
                onKeyDown={(event) => handleTabKeyDown(event, "ios")}
              >
                {INSTALL_TAB_LABELS.ios}
              </button>
              <button
                ref={androidTabRef}
                id="install-tab-android"
                type="button"
                role="tab"
                aria-selected={activeTab === "android"}
                aria-controls="install-panel-android"
                tabIndex={activeTab === "android" ? 0 : -1}
                className={s.tabBtn}
                onClick={() => setActiveTab("android")}
                onKeyDown={(event) => handleTabKeyDown(event, "android")}
              >
                {INSTALL_TAB_LABELS.android}
              </button>
            </div>

            <div
              id="install-panel-ios"
              role="tabpanel"
              aria-labelledby="install-tab-ios"
              hidden={activeTab !== "ios"}
              tabIndex={0}
              className={s.tabPanel}
            >
              <IosInstallGuide />
              <p className={s.tabNote} data-testid="ios-chrome-note">
                Dùng Chrome trên iPhone: bấm nút Chia sẻ ở góc trên phải thanh địa chỉ → chọn “Thêm vào MH chính” → “Thêm”.
              </p>
            </div>

            <div
              id="install-panel-android"
              role="tabpanel"
              aria-labelledby="install-tab-android"
              hidden={activeTab !== "android"}
              tabIndex={branch === "android_native" ? undefined : 0}
              className={s.tabPanel}
            >
              {branch === "android_native" ? (
                <div className={s.primaryCtaBox} data-testid="android-native-cta">
                  <Button
                    variant="primary"
                    size="lg"
                    shape="pill"
                    fullWidth
                    loading={installing}
                    loadingText="Đang mở hộp cài…"
                    onClick={handleNativeInstall}
                  >
                    {INSTALL_PROMPT_BUTTON_LABEL}
                  </Button>
                  <p className={s.fallbackHeading}>
                    Nếu hộp cài không hiện, dùng menu ⋮ của Chrome:
                  </p>
                </div>
              ) : null}
              <AndroidInstallGuide samsungHint={androidBrowser === "samsung"} />
              <p className={s.tabNote} data-testid="android-topbar-note">
                Trên Chrome hoặc Samsung Internet, bạn cũng có thể bấm nút “Cài đặt” ngay trên thanh đầu trang Shop.
              </p>
            </div>
          </div>
        ) : null}

        <div className={s.footerActions}>
          <Button
            href="/"
            variant={hasPrimaryCtaAbove ? "secondary" : "primary"}
            size="lg"
            shape="pill"
            fullWidth={
              !ready ||
              (branch !== "pwa_disabled" && branch !== "already_in_app" && branch !== "desktop")
            }
          >
            Về trang chủ
          </Button>
        </div>
      </div>
    </ShopFrame>
  );
}
