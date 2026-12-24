"use client";

import { useEffect } from "react";
import { PWA_ENABLED } from "./config";
import { isStandalone, rememberStandaloneLaunch } from "./displayMode";
import { registerServiceWorker, removeServiceWorkers } from "./registerServiceWorker";

/**
 * Thành phần gắn một lần ở layout gốc ERP (EI-1 AC2, AC6, 02b §2).
 * Bật cờ thì đăng ký lớp chạy nền; tắt cờ thì gỡ lớp chạy nền và dọn kho đệm cũ.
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
