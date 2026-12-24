"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState, type KeyboardEvent } from "react";
import { PWA_ENABLED } from "@/features/pwa/config";
import { isStandalone } from "@/features/pwa/displayMode";
import { BrandMark } from "@/shared/ui/BrandMark";
import { Icon } from "@/shared/ui/Icon";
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

/**
 * Trang hướng dẫn cài app Cá Về Quản lý `/install-app/` (EI-1 AC4, 02b §4.3).
 * Đặt ngoài nhóm `(console)` nên mở được khi chưa đăng nhập, không gọi `useAuth`.
 */
export default function InstallAppScreen() {
  const [ready, setReady] = useState(!PWA_ENABLED);
  const [platform, setPlatform] = useState<BrowserPlatform>("unknown");
  const [androidBrowser, setAndroidBrowser] = useState<AndroidBrowser>("other");
  const [inAppHostOs, setInAppHostOs] = useState<InAppHostOs>("other");
  const [activeTab, setActiveTab] = useState<InstallGuideTab>("ios");
  const [standalone, setStandalone] = useState(false);
  const [hasInstallEvent, setHasInstallEvent] = useState(false);
  const [installing, setInstalling] = useState(false);
  const [installedJustNow, setInstalledJustNow] = useState(false);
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
  const hasPrimaryCtaAbove = ready && branch === "android_native" && activeTab === "android";

  const headingText =
    branch === "pwa_disabled"
      ? "Chưa bật cài app ở bản này"
      : branch === "already_in_app"
        ? "Bạn đang mở trong app"
        : "Cài app Cá Về Quản lý";

  return (
    <div className={s.shell}>
      <header className={s.topHeader}>
        <div className={s.topHeaderInner}>
          <Link href="/" className={s.brandLink}>
            <BrandMark size={32} />
            <span className={s.brandMeta}>
              <b>Cá Về</b>
              <small>Vận hành</small>
            </span>
          </Link>
        </div>
      </header>

      <main
        id="main"
        tabIndex={-1}
        className={s.page}
        data-testid="install-app-screen"
        data-branch={ready ? branch : "loading"}
        data-host-os={ready ? inAppHostOs : undefined}
        data-active-tab={showGuideTabs ? activeTab : undefined}
      >
        <div className={s.hero}>
          <span className={s.appMark} aria-hidden="true">
            {!logoBroken ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img
                src="/brand/icon-192.png"
                alt=""
                width={52}
                height={52}
                className={s.appMarkImg}
                onError={() => setLogoBroken(true)}
              />
            ) : (
              <span className={s.appMarkText}>CV</span>
            )}
          </span>
          <h1 className={s.title}>{headingText}</h1>
          {ready && branch === "pwa_disabled" ? (
            <p className={s.lead}>
              Bạn vẫn đăng nhập và sử dụng trang quản lý trên trình duyệt như bình thường.
            </p>
          ) : null}
          {ready && branch === "already_in_app" ? (
            <p className={s.lead}>
              Biểu tượng CV Quản lý đã được cài đặt trên thiết bị này.
            </p>
          ) : null}
          {showGuideTabs ? (
            <p className={s.lead}>
              Thêm biểu tượng CV Quản lý ra màn hình chính để mở nhanh ở chế độ toàn màn hình.
            </p>
          ) : null}
        </div>

        {!ready ? (
          <div className={s.loadingBox} role="status" aria-busy="true" aria-label="Đang nhận diện trình duyệt">
            <span className="sk sk-l" />
            <span className="sk sk-m" />
            <span className="sk sk-l" />
          </div>
        ) : null}

        {ready && installedJustNow && branch !== "already_in_app" && branch !== "pwa_disabled" ? (
          <div className="alert-box ok" role="status" aria-live="polite">
            <Icon name="check_circle" />
            <span>Đã cài app Cá Về Quản lý. Biểu tượng sẽ hiện trên màn hình chính của bạn.</span>
          </div>
        ) : null}

        {showGuideTabs && branch === "desktop" ? (
          <div className="alert-box info" data-testid="desktop-install-note">
            <Icon name="info" />
            <span>Trên máy tính: mở bằng Chrome hoặc Edge, bấm biểu tượng cài ở thanh địa chỉ.</span>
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
                Dùng Chrome trên iPhone: bấm nút Chia sẻ ở góc trên phải thanh địa chỉ → chọn “Thêm vào màn hình chính” → “Thêm”.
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
                  <button
                    type="button"
                    className={`btn primary ${s.fullBtn}`}
                    disabled={installing}
                    aria-busy={installing || undefined}
                    onClick={handleNativeInstall}
                  >
                    {installing && <Icon name="progress_activity" className="spin" />}
                    {installing ? "Đang mở hộp cài…" : INSTALL_PROMPT_BUTTON_LABEL}
                  </button>
                  <p className={s.fallbackHeading}>
                    Nếu hộp cài không hiện, dùng menu ⋮ của Chrome:
                  </p>
                </div>
              ) : null}
              <AndroidInstallGuide samsungHint={androidBrowser === "samsung"} />
              <p className={s.tabNote} data-testid="android-topbar-note">
                Trên Chrome hoặc Edge, bạn cũng có thể bấm nút “Cài đặt” ngay trên thanh đầu trang quản lý.
              </p>
            </div>
          </div>
        ) : null}

        <div className={s.footerActions}>
          <Link
            href="/"
            className={`btn${hasPrimaryCtaAbove ? "" : " primary"} ${s.backBtn}`}
          >
            Về trang quản lý
          </Link>
        </div>
      </main>
    </div>
  );
}
