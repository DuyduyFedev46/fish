"use client";

import Button from "@/components/ui/Button";
import IconButton from "@/components/ui/IconButton";
import BottomSheet from "@/components/ui/Sheet";
import s from "./IosInstallGuide.module.css";

export interface IosInstallGuideProps {
  open: boolean;
  /** Đóng tạm (nút ×, phím Escape, chạm nền mờ): giữ thanh gợi ý dưới đáy và trả tiêu điểm về nút "Xem cách". */
  onClose: () => void;
  /** Bấm "Đã thêm" hoặc "Để sau": đóng hướng dẫn và ẩn gợi ý trong 30 ngày (S5-AC3). */
  onDismiss: () => void;
}

const CLOSE_LABEL = "Đóng hướng dẫn thêm vào màn hình chính";

/** Biểu tượng Chia sẻ chuẩn iOS (khung hở cạnh trên + mũi tên hướng lên), SVG nội bộ (02a §3.3). */
function IosShareGraphic() {
  return (
    <svg
      width="20"
      height="20"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
    >
      <path d="M12 3v12" />
      <path d="M8 7l4-4 4 4" />
      <path d="M5 12v7a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2v-7" />
    </svg>
  );
}

/** Biểu tượng dấu cộng trong khung vuông bo góc ("Thêm vào MH chính"), SVG nội bộ (02a §3.3). */
function PlusSquareGraphic() {
  return (
    <svg
      width="20"
      height="20"
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      aria-hidden="true"
      focusable="false"
    >
      <rect x="4" y="4" width="16" height="16" rx="3.5" />
      <path d="M12 8.5v7M8.5 12h7" />
    </svg>
  );
}

/** Viên nhãn chữ "Thêm" ở góc trên phải Safari, SVG nội bộ (02a §3.3). */
function AddPillGraphic() {
  return (
    <svg width="36" height="22" viewBox="0 0 36 22" fill="none" aria-hidden="true" focusable="false">
      <rect
        x="1"
        y="1"
        width="34"
        height="20"
        rx="10"
        fill="var(--surface)"
        stroke="currentColor"
        strokeWidth="1.3"
      />
      <text x="18" y="14.5" textAnchor="middle" fill="currentColor" fontSize="10.5" fontWeight="600">
        Thêm
      </text>
    </svg>
  );
}

/**
 * Hướng dẫn 3 bước thêm Cá Về vào màn hình chính trên Safari iPhone/iPad (S5-AC2, S5-AC3, 02a U3b).
 */
export default function IosInstallGuide({ open, onClose, onDismiss }: IosInstallGuideProps) {
  return (
    <BottomSheet
      open={open}
      onClose={onClose}
      title="Thêm Cá Về vào màn hình chính"
      description="Làm 3 bước trong Safari để lần sau mở nhanh từ màn hình điện thoại:"
      initialFocus="title"
      closeLabel={CLOSE_LABEL}
      actions={
        <>
          <Button variant="primary" size="lg" shape="pill" fullWidth onClick={onDismiss}>
            Đã thêm
          </Button>
          <Button variant="secondary" size="lg" fullWidth onClick={onDismiss}>
            Để sau
          </Button>
        </>
      }
    >
      <div className={s.guideBody} data-testid="ios-install-guide">
        {/* Sheet.module.css ẩn nút đóng dưới 768 px; hiển thị nút đóng 44×44 trên điện thoại tại góc trên phải của hộp. */}
        <span className={s.mobileClose}>
          <IconButton label={CLOSE_LABEL} icon="close" variant="close" iconSize={18} onClick={onClose} />
        </span>

        <ol className={s.steps}>
          <li className={s.step}>
            <span className={s.stepBadge} aria-hidden="true">
              <IosShareGraphic />
            </span>
            <span className={s.stepText}>
              <span className={s.stepTitle}>1. Bấm nút Chia sẻ</span>
              <span className={s.stepDesc}>Ở thanh dưới hoặc góc trên của Safari.</span>
            </span>
          </li>

          <li className={s.step}>
            <span className={s.stepBadge} aria-hidden="true">
              <PlusSquareGraphic />
            </span>
            <span className={s.stepText}>
              <span className={s.stepTitle}>2. Chọn “Thêm vào MH chính”</span>
              <span className={s.stepDesc}>Kéo danh sách lên nếu chưa thấy dòng này.</span>
            </span>
          </li>

          <li className={s.step}>
            <span className={s.stepBadge} aria-hidden="true">
              <AddPillGraphic />
            </span>
            <span className={s.stepText}>
              <span className={s.stepTitle}>3. Bấm “Thêm” ở góc trên phải</span>
              <span className={s.stepDesc}>Biểu tượng Cá Về sẽ hiện trên màn hình chính.</span>
            </span>
          </li>
        </ol>
      </div>
    </BottomSheet>
  );
}
