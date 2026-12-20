import s from "./IosInstallGuide.module.css";

/** Biểu tượng Chia sẻ chuẩn iOS (khung hở cạnh trên + mũi tên hướng lên), SVG nội bộ. */
export function IosShareGraphic() {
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

/** Biểu tượng dấu cộng trong khung vuông bo góc ("Thêm vào MH chính" / "Cài đặt ứng dụng"), SVG nội bộ. */
export function PlusSquareGraphic() {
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

/** Viên nhãn chữ "Thêm" xác nhận hoàn tất, SVG nội bộ. */
export function AddPillGraphic() {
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

/** Biểu tượng menu ba chấm dọc `⋮` trên trình duyệt Android, SVG nội bộ. */
export function MoreVerticalGraphic() {
  return (
    <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" focusable="false">
      <circle cx="12" cy="5.5" r="1.8" />
      <circle cx="12" cy="12" r="1.8" />
      <circle cx="12" cy="18.5" r="1.8" />
    </svg>
  );
}

/** Biểu tượng menu ba chấm ngang `•••` trong Zalo / Facebook / Messenger trên iPhone, SVG nội bộ. */
export function MoreHorizontalGraphic() {
  return (
    <svg width="20" height="20" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" focusable="false">
      <circle cx="5.5" cy="12" r="1.8" />
      <circle cx="12" cy="12" r="1.8" />
      <circle cx="18.5" cy="12" r="1.8" />
    </svg>
  );
}

/**
 * Hướng dẫn 3 bước thêm Cá Về vào màn hình chính trên Safari iPhone/iPad (IT-2-AC1, IT-2-AC2).
 */
export default function IosInstallGuide() {
  return (
    <ol className={s.steps} data-testid="ios-install-guide">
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
  );
}

/**
 * Hướng dẫn 3 bước cài từ menu `⋮` trên trình duyệt Android (IT-2-AC4, IT-2-AC5).
 */
export function AndroidMenuSteps({ samsungHint = false }: { samsungHint?: boolean }) {
  return (
    <ol className={s.steps} data-testid="android-install-steps">
      <li className={s.step}>
        <span className={s.stepBadge} aria-hidden="true">
          <MoreVerticalGraphic />
        </span>
        <span className={s.stepText}>
          <span className={s.stepTitle}>1. Bấm menu ⋮ của trình duyệt</span>
          <span className={s.stepDesc}>
            {samsungHint
              ? "Ở góc trên phải (hoặc nút menu ☰ ở góc dưới phải trên Samsung Internet)."
              : "Ở góc trên phải hoặc góc dưới phải màn hình."}
          </span>
        </span>
      </li>

      <li className={s.step}>
        <span className={s.stepBadge} aria-hidden="true">
          <PlusSquareGraphic />
        </span>
        <span className={s.stepText}>
          <span className={s.stepTitle}>2. Chọn “Cài đặt ứng dụng” hoặc “Thêm vào màn hình chính”</span>
          <span className={s.stepDesc}>Tuỳ trình duyệt đang dùng sẽ hiện một trong hai dòng này.</span>
        </span>
      </li>

      <li className={s.step}>
        <span className={s.stepBadge} aria-hidden="true">
          <AddPillGraphic />
        </span>
        <span className={s.stepText}>
          <span className={s.stepTitle}>3. Bấm “Thêm” để hoàn tất</span>
          <span className={s.stepDesc}>Biểu tượng Cá Về sẽ hiện trên màn hình chính điện thoại.</span>
        </span>
      </li>
    </ol>
  );
}
