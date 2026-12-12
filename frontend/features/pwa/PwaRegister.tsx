"use client";

import { useEffect } from "react";
import { PWA_ENABLED } from "./config";
import { isStandalone, rememberStandaloneLaunch } from "./displayMode";
import { registerServiceWorker, removeServiceWorkers } from "./registerServiceWorker";

/**
 * Thành phần gắn một lần ở layout gốc (shop-install-app S1, S3).
 * Bật cờ thì đăng ký lớp chạy nền; tắt cờ thì gỡ lớp chạy nền và dọn bộ nhớ đệm cũ.
 */
export default function PwaRegister(): null {
  useEffect(() => {
    if (PWA_ENABLED) {
      registerServiceWorker();
    } else {
      removeServiceWorkers();
    }
    if (isStandalone()) {
      rememberStandaloneLaunch();
    }
  }, []);

  return null;
}
