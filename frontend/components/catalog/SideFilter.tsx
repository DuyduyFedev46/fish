import Link from "next/link";
import Icon from "../ui/Icon";
import { cx } from "../ui/cx";
import s from "./SideFilter.module.css";

export interface SideFilterChildGroup {
  slug: string;
  label: string;
  count: number;
  href: string;
}

export interface SideFilterGroup {
  slug: string;
  label: string;
  count: number;
  href: string;
  children?: SideFilterChildGroup[];
}

export interface SideFilterProps {
  groups: SideFilterGroup[];
  /** "all" khi đang xem tất cả. */
  currentSlug: string;
  /** Câu luật mua dựng từ `min_qty` và `qty_step`. */
  rulesText?: string;
}

/** Cột lọc nhóm hàng có đếm món (máy tính). Mục cấp 1 mở nhánh con khi chính nó hoặc một mục con đang chọn (CR-2). */
export default function SideFilter({ groups, currentSlug, rulesText }: SideFilterProps) {
  return (
    <aside className={s.aside} aria-labelledby="side-filter-title">
      <nav className={s.box} aria-labelledby="side-filter-title">
        <h2 id="side-filter-title" className={s.title}>
          Danh mục
        </h2>
        <ul className={s.list}>
          {groups.map((g) => {
            const current = g.slug === currentSlug;
            const childCurrent = Boolean(g.children?.some((c) => c.slug === currentSlug));
            const showChildren = Boolean(g.children && g.children.length > 0 && (current || childCurrent));
            return (
              <li key={g.slug}>
                <Link
                  href={g.href}
                  className={cx(s.link, current && s.current, !current && childCurrent && s.parentActive)}
                  aria-current={current ? "page" : undefined}
                >
                  <span>{g.label}</span>
                  <span className={cx(s.count, "num")}>
                    {g.count}
                    <span className="visually-hidden"> món</span>
                  </span>
                </Link>
                {showChildren ? (
                  <ul className={s.subList}>
                    {g.children!.map((child) => {
                      const isChildSelected = child.slug === currentSlug;
                      return (
                        <li key={child.slug}>
                          <Link
                            href={child.href}
                            className={cx(s.subLink, isChildSelected && s.current)}
                            aria-current={isChildSelected ? "page" : undefined}
                          >
                            <span>{child.label}</span>
                            <span className={cx(s.count, "num")}>
                              {child.count}
                              <span className="visually-hidden"> món</span>
                            </span>
                          </Link>
                        </li>
                      );
                    })}
                  </ul>
                ) : null}
              </li>
            );
          })}
        </ul>
      </nav>
      {rulesText ? (
        <p className={s.rules}>
          <Icon name="info" size={18} />
          <span>{rulesText}</span>
        </p>
      ) : null}
    </aside>
  );
}
