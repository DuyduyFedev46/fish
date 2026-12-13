"use client";

import Banner from "@/components/ui/Banner";
import Button from "@/components/ui/Button";
import { formatTime } from "@/lib/format";
import s from "./GatewayReturnNotice.module.css";

export interface GatewayReturnNoticeProps {
  openedAt: string;
  checking?: boolean;
  onCheck: () => void;
}

/** Cảnh báo ở màn D1 khi máy chủ đã ghi mốc mở cổng trước đó (shop-install-app S7 Lớp 2, 02b §6.2). */
export default function GatewayReturnNotice({
  openedAt,
  checking = false,
  onCheck,
}: GatewayReturnNoticeProps) {
  return (
    <Banner
      tone="warn"
      title={`Bạn đã mở trang thanh toán lúc ${formatTime(openedAt)}`}
      live="polite"
    >
      <div className={s.content}>
        <p className={s.message}>
          Nếu đã chuyển khoản, đừng thanh toán lại. Cá Về đang kiểm tra, trang tự cập nhật.
        </p>
        <Button
          size="sm"
          variant="secondary"
          loading={checking}
          loadingText="Đang kiểm tra…"
          onClick={onCheck}
        >
          Kiểm tra lại
        </Button>
      </div>
    </Banner>
  );
}
