"use client";

import { useCallback, useEffect, useState } from "react";
import ShopFrame from "@/components/ShopFrame";
import Banner from "@/components/ui/Banner";
import Button from "@/components/ui/Button";
import Icon from "@/components/ui/Icon";
import Skeleton from "@/components/ui/Skeleton";
import { useToast } from "@/components/ui/Toast";
import { PWA_ENABLED } from "@/features/pwa/config";
import { isStandalone } from "@/features/pwa/displayMode";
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
import IosInstallGuide, {
  AndroidMenuSteps,
  IosShareGraphic,
  MoreHorizontalGraphic,
  MoreVerticalGraphic,
  PlusSquareGraphic,
} from "./IosInstallGuide";
import { resolveInstallGuideBranch } from "./promptRules";
import stepStyles from "./IosInstallGuide.module.css";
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

function InAppIphoneSection() {
  return (
    <section className={s.guideGroup} aria-labelledby="in-app-ios-heading">
      <h2 id="in-app-ios-heading" className={s.sectionTitle}>
        Trên iPhone / iPad
      </h2>
      <ol className={stepStyles.steps}>
        <li className={stepStyles.step}>
          <span className={stepStyles.stepBadge} aria-hidden="true">
            <MoreHorizontalGraphic />
          </span>
          <span className={stepStyles.stepText}>
            <span className={stepStyles.stepTitle}>
              1. Bấm ••• ở góc trên phải → chọn “Mở bằng trình duyệt”
            </span>
            <span className={stepStyles.stepDesc}>
              Hoặc chọn “Mở bằng Safari”. Nếu không thấy, bấm “Chép link” ở trên rồi mở Safari và dán địa chỉ.
            </span>
          </span>
        </li>
        <li className={stepStyles.step}>
          <span className={stepStyles.stepBadge} aria-hidden="true">
            <IosShareGraphic />
          </span>
          <span className={stepStyles.stepText}>
            <span className={stepStyles.stepTitle}>
              2. Trong Safari, bấm Chia sẻ → “Thêm vào MH chính” → “Thêm”
            </span>
            <span className={stepStyles.stepDesc}>
              Biểu tượng Cá Về sẽ hiện ngay trên màn hình chính iPhone.
            </span>
          </span>
        </li>
      </ol>
    </section>
  );
}

function InAppAndroidSection() {
  return (
    <section className={s.guideGroup} aria-labelledby="in-app-android-heading">
      <h2 id="in-app-android-heading" className={s.sectionTitle}>
        Trên Android
      </h2>
      <ol className={stepStyles.steps}>
        <li className={stepStyles.step}>
          <span className={stepStyles.stepBadge} aria-hidden="true">
            <MoreVerticalGraphic />
          </span>
          <span className={stepStyles.stepText}>
            <span className={stepStyles.stepTitle}>
              1. Bấm ⋮ (hoặc •••) ở góc trên phải → chọn “Mở bằng trình duyệt”
            </span>
            <span className={stepStyles.stepDesc}>
              Trang này sẽ mở sang Chrome hoặc Samsung Internet. Nếu không thấy, bấm “Chép link” rồi mở trình duyệt và dán địa chỉ Shop.
            </span>
          </span>
        </li>
        <li className={stepStyles.step}>
          <span className={stepStyles.stepBadge} aria-hidden="true">
            <PlusSquareGraphic />
          </span>
          <span className={stepStyles.stepText}>
            <span className={stepStyles.stepTitle}>
              2. Bấm “Cài app Cá Về” trên màn này hoặc mở menu ⋮ → “Cài đặt ứng dụng”
            </span>
            <span className={stepStyles.stepDesc}>
              Nếu vào từ trang chủ Shop thì bấm nút “Cài đặt” trên thanh đầu trang Shop; một số máy ghi “Thêm vào màn hình chính”, bấm “Thêm” để hoàn tất.
            </span>
          </span>
        </li>
      </ol>
    </section>
  );
}

/**
 * Màn hướng dẫn cài app Cá Về `/install-app/` theo đúng trình duyệt khách đang mở (shop-install-topbar IT-2).
 */
export default function InstallAppScreen() {
  const toast = useToast();

  const [ready, setReady] = useState(!PWA_ENABLED);
  const [platform, setPlatform] = useState<BrowserPlatform>("unknown");
  const [androidBrowser, setAndroidBrowser] = useState<AndroidBrowser>("other");
  const [inAppHostOs, setInAppHostOs] = useState<InAppHostOs>("other");
  const [standalone, setStandalone] = useState(false);
  const [hasInstallEvent, setHasInstallEvent] = useState(false);
  const [installing, setInstalling] = useState(false);
  const [installedJustNow, setInstalledJustNow] = useState(false);
  const [copyFeedback, setCopyFeedback] = useState<string | null>(null);
  const [logoBroken, setLogoBroken] = useState(false);

  useEffect(() => {
    if (!PWA_ENABLED) return;

    setPlatform(detectPlatform());
    setAndroidBrowser(detectAndroidBrowser());
    setInAppHostOs(detectInAppHostOs());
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
      setCopyFeedback(`Đã chép địa chỉ Shop (${shopUrl}). Bạn mở trình duyệt và dán vào thanh địa chỉ.`);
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

  const branch = resolveInstallGuideBranch({
    pwaEnabled: PWA_ENABLED,
    standalone,
    platform,
    hasInstallEvent,
  });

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
      <div className={s.page} data-testid="install-app-screen" data-branch={ready ? branch : "loading"}>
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
          {ready && branch === "ios_safari" ? (
            <p className={s.lead}>Làm 3 bước trong Safari để lần sau mở nhanh từ màn hình chính:</p>
          ) : null}
          {ready && branch === "android_manual" ? (
            <p className={s.lead}>Làm 3 bước từ menu trình duyệt để thêm Cá Về vào màn hình chính:</p>
          ) : null}
          {ready && branch === "android_native" ? (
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

        {ready && branch === "ios_safari" ? <IosInstallGuide /> : null}

        {ready && branch === "ios_other" ? (
          <>
            <div className={s.calloutBox}>
              <p className={s.calloutTitle}>Mở bằng Safari để thêm Cá Về vào màn hình chính</p>
              <p className={s.calloutDesc}>
                Trên iPhone, chỉ Safari mới thêm được biểu tượng ra màn hình chính. Bấm chép địa chỉ Shop rồi dán vào Safari:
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

            <section className={s.guideGroup} aria-labelledby="safari-steps-heading">
              <h2 id="safari-steps-heading" className={s.sectionTitle}>
                Sau khi mở trong Safari, làm 3 bước:
              </h2>
              <IosInstallGuide />
            </section>
          </>
        ) : null}

        {ready && branch === "in_app" ? (
          <>
            <div className={s.calloutBox}>
              <p className={s.calloutTitle}>
                Bấm ••• (hoặc ⋮) ở góc trên rồi chọn “Mở bằng trình duyệt”
              </p>
              <p className={s.calloutDesc}>
                Ứng dụng nhắn tin hoặc mạng xã hội không tự cài được biểu tượng. Bạn mở sang trình duyệt của máy hoặc chép địa chỉ Shop bên dưới:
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

            {inAppHostOs === "ios" ? (
              <>
                <InAppIphoneSection />
                <InAppAndroidSection />
              </>
            ) : (
              <>
                <InAppAndroidSection />
                <InAppIphoneSection />
              </>
            )}
          </>
        ) : null}

        {ready && branch === "android_native" ? (
          <>
            <div className={s.primaryCtaBox}>
              <Button
                variant="primary"
                size="lg"
                shape="pill"
                fullWidth
                loading={installing}
                loadingText="Đang mở hộp cài…"
                onClick={handleNativeInstall}
              >
                Cài app Cá Về
              </Button>
            </div>

            <section className={s.guideGroup} aria-labelledby="android-fallback-heading">
              <h2 id="android-fallback-heading" className={s.sectionTitle}>
                Nếu hộp cài không hiện, dùng menu ⋮ của trình duyệt:
              </h2>
              <AndroidMenuSteps samsungHint={androidBrowser === "samsung"} />
            </section>
          </>
        ) : null}

        {ready && branch === "android_manual" ? (
          <AndroidMenuSteps samsungHint={androidBrowser === "samsung"} />
        ) : null}

        <div className={s.footerActions}>
          <Button
            href="/"
            variant={
              ready && (branch === "ios_other" || branch === "in_app" || branch === "android_native")
                ? "secondary"
                : "primary"
            }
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
