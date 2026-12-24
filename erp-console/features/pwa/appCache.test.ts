// EI-1 AC5, AC6: kiểm clearAppCaches xoá sạch bộ nhớ đệm khi đăng xuất và gửi erp-reprecache, cùng displayMode (02b §3.3, §3.4).
import { afterEach, describe, expect, it, vi } from "vitest";
import { APP_LAUNCHED_KEY, hasLaunchedAsApp, isIOS, isStandalone, rememberStandaloneLaunch } from "./displayMode";
import { clearAppCaches, removeServiceWorkers } from "./registerServiceWorker";

afterEach(() => {
  vi.unstubAllGlobals();
});

describe("clearAppCaches (EI-1 AC6, 02b §3.3)", () => {
  it("xoá mọi kho trả về từ caches.keys() rồi gửi tin erp-reprecache cho lớp chạy nền", async () => {
    const order: string[] = [];
    const deleted: string[] = [];
    const cachesMock = {
      keys: vi.fn(async () => {
        order.push("keys");
        return ["erp-offline-v1", "unexpected-cache"];
      }),
      delete: vi.fn(async (key: string) => {
        order.push(`delete:${key}`);
        deleted.push(key);
        return true;
      }),
    };
    const postMessage = vi.fn((msg: unknown) => {
      order.push("postMessage");
      return msg;
    });

    vi.stubGlobal("caches", cachesMock);
    vi.stubGlobal("navigator", {
      serviceWorker: {
        controller: { postMessage },
      },
    });
    vi.stubGlobal("window", { caches: cachesMock, navigator: globalThis.navigator });

    await clearAppCaches();

    expect(deleted).toEqual(["erp-offline-v1", "unexpected-cache"]);
    expect(postMessage).toHaveBeenCalledTimes(1);
    expect(postMessage).toHaveBeenCalledWith({ type: "erp-reprecache" });
    expect(order).toEqual(["keys", "delete:erp-offline-v1", "delete:unexpected-cache", "postMessage"]);
  });

  it("không ném lỗi khi trình duyệt thiếu caches, thiếu serviceWorker hoặc API ném lỗi", async () => {
    vi.stubGlobal("window", {});
    await expect(clearAppCaches()).resolves.toBeUndefined();

    const failingCaches = {
      keys: () => Promise.reject(new Error("SecurityError")),
      delete: () => Promise.reject(new Error("SecurityError")),
    };
    vi.stubGlobal("caches", failingCaches);
    vi.stubGlobal("window", { caches: failingCaches });
    await expect(clearAppCaches()).resolves.toBeUndefined();

    const throwingCaches = {
      keys: () => {
        throw new Error("SyncSecurityError");
      },
      delete: () => Promise.resolve(false),
    };
    vi.stubGlobal("caches", throwingCaches);
    await expect(clearAppCaches()).resolves.toBeUndefined();
  });
});

describe("removeServiceWorkers (chế độ off)", () => {
  it("huỷ đăng ký lớp chạy nền và chỉ xoá kho có tiền tố erp-", async () => {
    const unregister = vi.fn(async () => true);
    const deleted: string[] = [];
    const cachesMock = {
      keys: vi.fn(async () => ["erp-offline-v1", "other-origin-cache"]),
      delete: vi.fn(async (k: string) => {
        deleted.push(k);
        return true;
      }),
    };
    const navMock = {
      serviceWorker: {
        getRegistrations: vi.fn(async () => [{ unregister }]),
      },
    };

    vi.stubGlobal("caches", cachesMock);
    vi.stubGlobal("navigator", navMock);
    vi.stubGlobal("window", { caches: cachesMock, navigator: navMock });

    removeServiceWorkers();
    await new Promise((r) => setTimeout(r, 10));

    expect(unregister).toHaveBeenCalledTimes(1);
    expect(deleted).toEqual(["erp-offline-v1"]);
  });
});

describe("displayMode (erp_app_launched_v1)", () => {
  it("dùng đúng khoá kỹ thuật erp_app_launched_v1 và nhận diện standalone / iOS", () => {
    expect(APP_LAUNCHED_KEY).toBe("erp_app_launched_v1");

    const map = new Map<string, string>();
    vi.stubGlobal("window", {
      localStorage: {
        getItem: (k: string) => map.get(k) ?? null,
        setItem: (k: string, v: string) => void map.set(k, v),
      },
      matchMedia: (q: string) => ({ matches: q.includes("standalone") }),
      navigator: { standalone: false },
    });

    expect(isStandalone()).toBe(true);
    expect(hasLaunchedAsApp()).toBe(false);
    rememberStandaloneLaunch();
    expect(map.get("erp_app_launched_v1")).toBe("1");
    expect(hasLaunchedAsApp()).toBe(true);

    expect(
      isIOS(
        "Mozilla/5.0 (iPhone; CPU iPhone OS 17_5 like Mac OS X) AppleWebKit/605.1.15 Version/17.5 Mobile/15E148 Safari/604.1",
        5
      )
    ).toBe(true);
    expect(isIOS("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)", 5)).toBe(true);
    expect(isIOS("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7)", 0)).toBe(false);
  });
});
