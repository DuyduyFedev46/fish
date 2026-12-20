import { MoreVerticalGraphic, PlusSquareGraphic } from "./IosInstallGuide";
import s from "./AndroidInstallGuide.module.css";

/** Viên nhãn chữ "Cài đặt" xác nhận hoàn tất trên hộp cài Android/Chrome, SVG nội bộ cùng kiểu với AddPillGraphic. */
export function InstallConfirmPillGraphic() {
  return (
    <svg width="42" height="22" viewBox="0 0 42 22" fill="none" aria-hidden="true" focusable="false">
      <rect
        x="1"
        y="1"
        width="40"
        height="20"
        rx="10"
        fill="var(--surface)"
        stroke="currentColor"
        strokeWidth="1.3"
      />
      <text x="21" y="14.2" textAnchor="middle" fill="currentColor" fontSize="9.2" fontWeight="600">
        Cài đặt
      </text>
    </svg>
  );
}

export interface AndroidInstallGuideProps {
  samsungHint?: boolean;
}

/**
 * Hướng dẫn 3 bước cài app Cá Về trên Android (Chrome / Samsung Internet / Firefox) có minh hoạ SVG (LD-7-AC2).
 */
export default function AndroidInstallGuide({ samsungHint = false }: AndroidInstallGuideProps) {
  return (
    <ol className={s.steps} data-testid="android-install-guide">
      <li className={s.step}>
        <span className={s.stepBadge} aria-hidden="true">
          <MoreVerticalGraphic />
        </span>
        <span className={s.stepText}>
          <span className={s.stepTitle}>1. Bấm menu ⋮ của trình duyệt</span>
          <span className={s.stepDesc}>
            {samsungHint
              ? "Ở góc trên phải Chrome (hoặc nút menu ☰ ở góc dưới phải trên Samsung Internet)."
              : "Ở góc trên phải Chrome (hoặc góc dưới phải trên một số máy Android)."}
          </span>
        </span>
      </li>

      <li className={s.step}>
        <span className={s.stepBadge} aria-hidden="true">
          <PlusSquareGraphic />
        </span>
        <span className={s.stepText}>
          <span className={s.stepTitle}>2. Chọn “Cài đặt ứng dụng” hoặc “Thêm vào màn hình chính”</span>
          <span className={s.stepDesc}>Tuỳ phiên bản trình duyệt đang dùng sẽ hiện một trong hai dòng này.</span>
        </span>
      </li>

      <li className={s.step}>
        <span className={s.stepBadge} aria-hidden="true">
          <InstallConfirmPillGraphic />
        </span>
        <span className={s.stepText}>
          <span className={s.stepTitle}>3. Bấm “Cài đặt” để hoàn tất</span>
          <span className={s.stepDesc}>
            Một số máy ghi “Thêm”; biểu tượng Cá Về sẽ hiện trên màn hình chính điện thoại.
          </span>
        </span>
      </li>
    </ol>
  );
}
