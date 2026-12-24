// EI-1 AC6: kiểm lớp chạy nền public/sw.js không lưu HTML/JS/API, không chạm header xác thực (02b §3.1, §3.4).
import { readFileSync } from "node:fs";
import { resolve } from "node:path";
import { fileURLToPath } from "node:url";
import { describe, expect, it, vi } from "vitest";

const ROOT_DIR = resolve(fileURLToPath(import.meta.url), "..", "..", "..");
const SW_PATH = resolve(ROOT_DIR, "public/sw.js");
const SW_KILL_PATH = resolve(ROOT_DIR, "scripts/sw-kill.js");
const ORIGIN = "https://erp.example.test";

class FakeRequest {
  readonly url: string;
  readonly method: string;
  readonly mode: string;
  readonly cache: string;
  private readonly rawHeaders: Record<string, string>;
  headersAccessed = false;

  constructor(
    input: string | FakeRequest,
    init?: { method?: string; mode?: string; cache?: string; headers?: Record<string, string> }
  ) {
    if (input instanceof FakeRequest) {
      this.url = input.url;
      this.method = init?.method ?? input.method;
      this.mode = init?.mode ?? input.mode;
      this.cache = init?.cache ?? input.cache;
      this.rawHeaders = init?.headers ?? { ...input.rawHeaders };
    } else {
      this.url = input.startsWith("http") ? input : `${ORIGIN}${input.startsWith("/") ? "" : "/"}${input}`;
      this.method = init?.method ?? "GET";
      this.mode = init?.mode ?? "cors";
      this.cache = init?.cache ?? "default";
      this.rawHeaders = init?.headers ?? {};
    }
  }

  get headers(): Record<string, string> {
    this.headersAccessed = true;
    return this.rawHeaders;
  }
}

class FakeResponse {
  readonly body: string;
  readonly status: number;
  readonly headers: Record<string, string>;

  constructor(body = "", init?: { status?: number; headers?: Record<string, string> }) {
    this.body = body;
    this.status = init?.status ?? 200;
    this.headers = init?.headers ?? {};
  }

  async text(): Promise<string> {
    return this.body;
  }
}

interface SwHarnessOptions {
  initialCaches?: Record<string, Record<string, FakeResponse>>;
  networkImpl?: (req: FakeRequest) => Promise<FakeResponse>;
}

function createSwHarness(options: SwHarnessOptions = {}) {
  const swSource = readFileSync(SW_PATH, "utf8");
  const listeners = new Map<string, Array<(event: Record<string, unknown>) => void>>();

  const store = new Map<string, Map<string, FakeResponse>>();
  for (const [cacheName, entries] of Object.entries(options.initialCaches ?? {})) {
    store.set(cacheName, new Map(Object.entries(entries)));
  }

  const addAllCalls: Array<{ cacheName: string; items: FakeRequest[] }> = [];
  const putCalls: Array<{ cacheName: string; url: string }> = [];
  const addCalls: Array<{ cacheName: string; url: string }> = [];
  const deletedCaches: string[] = [];

  const cachesMock = {
    open: vi.fn(async (cacheName: string) => {
      if (!store.has(cacheName)) {
        store.set(cacheName, new Map());
      }
      const bucket = store.get(cacheName)!;
      return {
        addAll: vi.fn(async (items: Array<string | FakeRequest>) => {
          const normalized = items.map((it) => (it instanceof FakeRequest ? it : new FakeRequest(it)));
          addAllCalls.push({ cacheName, items: normalized });
          for (const req of normalized) {
            const path = new URL(req.url).pathname;
            bucket.set(path, new FakeResponse(`precached:${path}`));
          }
        }),
        put: vi.fn(async (req: string | FakeRequest) => {
          const url = req instanceof FakeRequest ? req.url : req;
          putCalls.push({ cacheName, url });
        }),
        add: vi.fn(async (req: string | FakeRequest) => {
          const url = req instanceof FakeRequest ? req.url : req;
          addCalls.push({ cacheName, url });
        }),
      };
    }),
    keys: vi.fn(async () => Array.from(store.keys())),
    delete: vi.fn(async (cacheName: string) => {
      deletedCaches.push(cacheName);
      return store.delete(cacheName);
    }),
    match: vi.fn(async (urlOrReq: string | FakeRequest) => {
      const rawUrl = urlOrReq instanceof FakeRequest ? urlOrReq.url : urlOrReq;
      const pathname = rawUrl.startsWith("http") ? new URL(rawUrl).pathname : rawUrl;
      for (const bucket of store.values()) {
        if (bucket.has(pathname)) return bucket.get(pathname)!;
      }
      return undefined;
    }),
  };

  const fetchCalls: FakeRequest[] = [];
  const fetchMock = vi.fn(async (input: string | FakeRequest) => {
    const req = input instanceof FakeRequest ? input : new FakeRequest(input);
    fetchCalls.push(req);
    if (options.networkImpl) {
      return options.networkImpl(req);
    }
    return new FakeResponse("<html>ok</html>", { status: 200 });
  });

  const selfMock = {
    location: new URL(ORIGIN),
    skipWaiting: vi.fn(async () => undefined),
    clients: {
      claim: vi.fn(async () => undefined),
    },
    addEventListener: (type: string, handler: (event: Record<string, unknown>) => void) => {
      const list = listeners.get(type) ?? [];
      list.push(handler);
      listeners.set(type, list);
    },
  };

  const runner = new Function("self", "caches", "fetch", "Request", "Response", "URL", swSource);
  runner(selfMock, cachesMock, fetchMock, FakeRequest, FakeResponse, URL);

  async function dispatchExtendable(type: string, extra: Record<string, unknown> = {}) {
    const pending: Promise<unknown>[] = [];
    const event = {
      ...extra,
      waitUntil: (p: Promise<unknown>) => {
        pending.push(p);
      },
    };
    for (const handler of listeners.get(type) ?? []) {
      handler(event);
    }
    await Promise.all(pending);
  }

  function dispatchFetch(request: FakeRequest): Promise<FakeResponse> | null {
    let responded: Promise<FakeResponse> | null = null;
    const event = {
      request,
      respondWith: (p: Promise<FakeResponse>) => {
        responded = p;
      },
    };
    for (const handler of listeners.get("fetch") ?? []) {
      handler(event);
    }
    return responded;
  }

  return {
    store,
    selfMock,
    cachesMock,
    fetchMock,
    fetchCalls,
    addAllCalls,
    putCalls,
    addCalls,
    deletedCaches,
    dispatchExtendable,
    dispatchFetch,
  };
}

describe("public/sw.js — lớp chạy nền ERP (EI-1 AC6, 02b §3.1, §3.4)", () => {
  it("ca 1: install mở đúng kho erp-offline-v1, addAll đúng 2 mục PRECACHE với cache='reload' và gọi skipWaiting", async () => {
    const h = createSwHarness();
    await h.dispatchExtendable("install");

    expect(h.cachesMock.open).toHaveBeenCalledWith("erp-offline-v1");
    expect(h.addAllCalls).toHaveLength(1);
    expect(h.addAllCalls[0].cacheName).toBe("erp-offline-v1");
    expect(h.addAllCalls[0].items.map((r) => new URL(r.url).pathname)).toEqual([
      "/offline/",
      "/brand/icon-192.png",
    ]);
    expect(h.addAllCalls[0].items.every((r) => r.cache === "reload")).toBe(true);
    expect(h.selfMock.skipWaiting).toHaveBeenCalledTimes(1);
  });

  it("activate xoá mọi kho erp-* cũ khác erp-offline-v1 và gọi clients.claim", async () => {
    const h = createSwHarness({
      initialCaches: {
        "erp-offline-v0": { "/offline/": new FakeResponse("old") },
        "erp-legacy": {},
        "erp-offline-v1": { "/offline/": new FakeResponse("current") },
        "other-cache": {},
      },
    });
    await h.dispatchExtendable("activate");

    expect(h.deletedCaches.sort()).toEqual(["erp-legacy", "erp-offline-v0"]);
    expect(h.store.has("erp-offline-v1")).toBe(true);
    expect(h.store.has("other-cache")).toBe(true);
    expect(h.selfMock.clients.claim).toHaveBeenCalledTimes(1);
  });

  it("ca 2: fetch bỏ qua (không respondWith, không đụng header) với API khác origin có token, POST, JS /_next/, điều hướng /api/ và khác origin", () => {
    const h = createSwHarness();

    const apiReq = new FakeRequest("https://api.erp.example.test/api/inventory/batches/", {
      method: "GET",
      mode: "cors",
      headers: { Authorization: "Token test-secret-token" },
    });
    expect(h.dispatchFetch(apiReq)).toBeNull();
    expect(apiReq.headersAccessed).toBe(false);

    const postReq = new FakeRequest(`${ORIGIN}/orders/`, {
      method: "POST",
      mode: "same-origin",
    });
    expect(h.dispatchFetch(postReq)).toBeNull();

    const nextChunkReq = new FakeRequest(`${ORIGIN}/_next/static/chunks/x.js`, {
      method: "GET",
      mode: "no-cors",
    });
    expect(h.dispatchFetch(nextChunkReq)).toBeNull();

    const apiNavigateReq = new FakeRequest(`${ORIGIN}/api/sales/orders/`, {
      method: "GET",
      mode: "navigate",
    });
    expect(h.dispatchFetch(apiNavigateReq)).toBeNull();

    const crossOriginNavReq = new FakeRequest("https://other.example.test/orders/", {
      method: "GET",
      mode: "navigate",
    });
    expect(h.dispatchFetch(crossOriginNavReq)).toBeNull();

    expect(h.fetchCalls).toHaveLength(0);
    expect(h.putCalls).toHaveLength(0);
  });

  it("ca 3: điều hướng /orders/ có mạng -> lấy từ mạng với cache='no-cache', không ghi bất kỳ kho nào", async () => {
    const networkHtml = new FakeResponse("<html><body>Đơn hàng</body></html>", { status: 200 });
    const h = createSwHarness({
      initialCaches: {
        "erp-offline-v1": {
          "/offline/": new FakeResponse("<html>Mất kết nối</html>"),
        },
      },
      networkImpl: async () => networkHtml,
    });

    const navReq = new FakeRequest(`${ORIGIN}/orders/`, { method: "GET", mode: "navigate" });
    const responded = h.dispatchFetch(navReq);
    expect(responded).not.toBeNull();

    const res = await responded!;
    expect(res).toBe(networkHtml);
    expect(h.fetchCalls).toHaveLength(1);
    expect(h.fetchCalls[0].cache).toBe("no-cache");
    expect(h.putCalls).toHaveLength(0);
    expect(h.addCalls).toHaveLength(0);
    expect(h.addAllCalls).toHaveLength(0);
    expect(Array.from(h.store.get("erp-offline-v1")!.keys())).toEqual(["/offline/"]);
  });

  it("ca 4: điều hướng khi mất mạng -> trả /offline/ trong kho; nếu kho vừa bị xoá rỗng -> trả 503 HTML có 'Mất kết nối'", async () => {
    const cachedOffline = new FakeResponse("<!doctype html><title>Mất kết nối</title>", { status: 200 });
    const hWithCache = createSwHarness({
      initialCaches: {
        "erp-offline-v1": { "/offline/": cachedOffline },
      },
      networkImpl: async () => {
        throw new Error("NetworkError");
      },
    });

    const resCached = await hWithCache.dispatchFetch(
      new FakeRequest(`${ORIGIN}/orders/`, { method: "GET", mode: "navigate" })
    )!;
    expect(resCached).toBe(cachedOffline);

    const hEmptyCache = createSwHarness({
      initialCaches: {},
      networkImpl: async () => {
        throw new Error("NetworkError");
      },
    });
    const resFallback = await hEmptyCache.dispatchFetch(
      new FakeRequest(`${ORIGIN}/inventory/`, { method: "GET", mode: "navigate" })
    )!;
    expect(resFallback.status).toBe(503);
    expect(resFallback.headers["Content-Type"]).toContain("text/html");
    expect(await resFallback.text()).toContain("Mất kết nối");
  });

  it("ca 5: message 'erp-reprecache' chỉ nạp lại đúng 2 URL cố định, phớt lờ urls truyền từ ngoài và tin lạ", async () => {
    const h = createSwHarness();

    await h.dispatchExtendable("message", { data: { type: "other-event", urls: ["/orders/"] } });
    await h.dispatchExtendable("message", { data: null });
    expect(h.addAllCalls).toHaveLength(0);

    await h.dispatchExtendable("message", {
      data: { type: "erp-reprecache", urls: ["/orders/", "/api/sales/orders/"] },
    });
    expect(h.addAllCalls).toHaveLength(1);
    expect(h.addAllCalls[0].cacheName).toBe("erp-offline-v1");
    expect(h.addAllCalls[0].items.map((r) => new URL(r.url).pathname)).toEqual([
      "/offline/",
      "/brand/icon-192.png",
    ]);
  });

  it("ca 6: quét nguồn sw.js và sw-kill.js không chứa lệnh/từ khoá cấm", () => {
    const swText = readFileSync(SW_PATH, "utf8");
    expect(swText).not.toContain(".put(");
    expect(swText).not.toMatch(/Authorization/i);
    expect(swText).not.toContain("importScripts");
    expect(swText).not.toContain("http://");
    expect(swText).not.toContain("https://");
    expect(swText).not.toMatch(/cangca/i);
    expect(swText).not.toMatch(/headers\s*\.\s*(get|set)\b/);
    expect(swText).not.toContain(".clone(");

    const killText = readFileSync(SW_KILL_PATH, "utf8");
    expect(killText).toContain("unregister()");
    expect(killText).toContain('"erp-"');
    expect(killText).not.toMatch(/addEventListener\s*\(\s*["']fetch["']/);
    expect(killText).not.toMatch(/cangca/i);
  });
});
