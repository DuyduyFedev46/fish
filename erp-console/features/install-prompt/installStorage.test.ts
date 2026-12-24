// EI-1 AC5, AC6: kiểm lưu trữ cờ kỹ thuật erp_install_prompt_v1 chỉ chứa dismissed_at và installed (02b §1, §3.4).
import { describe, expect, it } from "vitest";
import {
  INSTALL_PROMPT_STORAGE_KEY,
  parsePromptState,
  readPromptState,
  recordPromptDismissed,
  recordPromptInstalled,
  type StorageLike,
} from "./installStorage";

function createMemoryStorage(initial: Record<string, string> = {}): StorageLike & { map: Map<string, string> } {
  const map = new Map<string, string>(Object.entries(initial));
  return {
    map,
    getItem(key: string) {
      return map.get(key) ?? null;
    },
    setItem(key: string, value: string) {
      map.set(key, value);
    },
  };
}

describe("installStorage (erp_install_prompt_v1)", () => {
  it("dùng đúng khoá erp_install_prompt_v1 và chỉ lưu đúng 2 trường dismissed_at, installed (không visits, không PII)", () => {
    expect(INSTALL_PROMPT_STORAGE_KEY).toBe("erp_install_prompt_v1");
    const local = createMemoryStorage();

    expect(readPromptState(local)).toEqual({ dismissed_at: null, installed: false });

    const t0 = 1766570000000;
    const afterDismiss = recordPromptDismissed(t0, local);
    expect(afterDismiss).toEqual({ dismissed_at: t0, installed: false });

    const afterInstall = recordPromptInstalled(local);
    expect(afterInstall).toEqual({ dismissed_at: t0, installed: true });

    expect(Array.from(local.map.keys())).toEqual(["erp_install_prompt_v1"]);
    const rawObj = JSON.parse(local.map.get("erp_install_prompt_v1")!) as Record<string, unknown>;
    expect(Object.keys(rawObj).sort()).toEqual(["dismissed_at", "installed"]);
  });

  it("giá trị hỏng, không phải object hoặc trường thừa đều trả mặc định an toàn, lọc bỏ trường lạ", () => {
    for (const raw of [null, "", "{hỏng json", "null", "123", '"str"', "[1,2]"]) {
      expect(parsePromptState(raw), String(raw)).toEqual({ dismissed_at: null, installed: false });
    }

    const polluted = JSON.stringify({
      dismissed_at: "không phải số",
      installed: "yes",
      visits: 9,
      phone: "0900000001",
    });
    expect(parsePromptState(polluted)).toEqual({ dismissed_at: null, installed: false });
    expect(Object.keys(parsePromptState(polluted)).sort()).toEqual(["dismissed_at", "installed"]);
  });

  it("chịu được trình duyệt khoá localStorage (SecurityError / QuotaExceededError)", () => {
    const throwingStorage: StorageLike = {
      getItem() {
        throw new Error("SecurityError");
      },
      setItem() {
        throw new Error("QuotaExceededError");
      },
    };
    expect(() => recordPromptDismissed(12345, throwingStorage)).not.toThrow();
    expect(() => recordPromptInstalled(throwingStorage)).not.toThrow();
  });
});
