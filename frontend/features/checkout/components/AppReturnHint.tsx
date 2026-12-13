"use client";

import { useEffect, useState } from "react";
import Banner from "@/components/ui/Banner";
import { hasLaunchedAsApp, isIOS, isStandalone } from "@/features/pwa/displayMode";
import { appReturnCopy, shouldShowAppReturnHint } from "../gatewayReturn";
import type { PaymentResult } from "../orderState";
import s from "./AppReturnHint.module.css";

export interface AppReturnHintProps {
  phase: "form" | "loaded";
  result: PaymentResult;
  layout?: "inline" | "pending" | "expired" | "order";
}

type ClientDisplayEnv = {
  standalone: boolean;
  hasLaunchedAsApp: boolean;
  isIOS: boolean;
};

/** Nhắc khách quay lại app Cá Về khi cổng thanh toán đưa về trình duyệt ngoài (shop-install-app S7 Lớp 3, 02b §6.2, 02a §3.5). */
export default function AppReturnHint({
  phase,
  result,
  layout = "inline",
}: AppReturnHintProps) {
  const [env, setEnv] = useState<ClientDisplayEnv | null>(null);

  useEffect(() => {
    setEnv({
      standalone: isStandalone(),
      hasLaunchedAsApp: hasLaunchedAsApp(),
      isIOS: isIOS(),
    });
  }, []);

  if (!env || !shouldShowAppReturnHint({ result, ...env })) return null;
  const copy = appReturnCopy(phase, result);
  if (!copy) return null;

  return (
    <div className={s[layout]} data-testid="app-return-hint">
      <Banner tone="info" title={copy.title} live="polite">
        <p className={s.message}>{copy.body}</p>
      </Banner>
    </div>
  );
}
