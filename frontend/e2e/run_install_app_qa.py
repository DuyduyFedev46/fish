#!/usr/bin/env python3
"""
Chạy bài QA độc lập của lô shop-install-app (`shop_install_app_qa.py`) trên môi trường e2e đầy đủ.

Dựng giống `run_shop_e2e.py` (SQLite tạm → migrate → seed → BE thật + Shop/ERP build staging), nhưng chỉ chạy một kịch bản của QA.
Dùng lại hàm của `run_shop_e2e.py`, không sửa nó. Cổng cố định 8000/3000/3100: bận thì dừng, không kill ai.

    python3 frontend/e2e/run_install_app_qa.py [--skip-build] [--keep]
"""
import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_shop_e2e as base  # noqa: E402
from shop_e2e_lib import BACKEND, BE_PORT, ERP, ERP_PORT, FRONTEND, SHOP_PORT  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--skip-build", action="store_true")
    ap.add_argument("--keep", action="store_true")
    args = ap.parse_args()
    busy = [f"{n} {pt}" for n, pt in (("backend", BE_PORT), ("Shop", SHOP_PORT), ("ERP", ERP_PORT)) if base.port_in_use(pt)]
    if busy:
        sys.exit("Cổng đã bị chiếm, dừng ngay: " + ", ".join(busy))
    workdir = Path(tempfile.mkdtemp(prefix="install_qa_")).resolve()
    env = base.be_env(workdir)
    api_env = {"NEXT_PUBLIC_API_BASE": f"http://localhost:{BE_PORT}", "NEXT_PUBLIC_USE_MOCK": "0", "NEXT_PUBLIC_PWA_MODE": "staging"}
    if not args.skip_build:
        base.run(["npm", "run", "build"], env=api_env, cwd=FRONTEND, label="Shop build (staging)")
        base.run(["npm", "run", "build"], env=api_env, cwd=ERP, label="ERP build")
    mg = [base.PYTHON, "manage.py"]
    base.run(mg + ["migrate", "-v0"], env=env, cwd=BACKEND, label="migrate")
    base.run(mg + ["seed_demo"], env=env, cwd=BACKEND, label="seed_demo")
    base.run(mg + ["seed_qa", "--manifest", str(workdir / "qa_ids.json")], env=env, cwd=BACKEND, label="seed_qa")
    base.run(mg + ["shell", "--no-imports"], env=env, cwd=BACKEND, stdin=open(Path(__file__).parent / "shop_seed.py"), label="shop_seed")
    base.run(mg + ["load_shop_content", "--author", "qa_owner", "--publish"], env=env, cwd=BACKEND, label="load_shop_content")
    (workdir / "env.json").write_text(json.dumps({"be_env": env, "internal_token": env["INTERNAL_SERVICE_TOKEN"]}))
    procs, servers, code = [], [], 1
    try:
        be = subprocess.Popen(mg + ["runserver", str(BE_PORT), "--noreload"], cwd=BACKEND, env={**os.environ, **env},
                              stdout=open(workdir / "be.log", "w"), stderr=subprocess.STDOUT)
        procs.append(be)
        servers.append(base.serve_static(FRONTEND / "out", SHOP_PORT))
        servers.append(base.serve_static(ERP / "out", ERP_PORT))
        base.wait_http(f"http://localhost:{BE_PORT}/api/shop/catalog/")
        base.wait_http(f"http://localhost:{SHOP_PORT}/shop/")
        base.wait_http(f"http://localhost:{ERP_PORT}/login/")
        r = subprocess.run([sys.executable, str(Path(__file__).parent / "shop_install_app_qa.py")],
                           env={**os.environ, "SHOP_E2E_WORKDIR": str(workdir)})
        code = r.returncode
    finally:
        for p in procs:
            p.send_signal(signal.SIGTERM)
        for s in servers:
            s.shutdown()
        if args.keep:
            print(f"Giữ lại: {workdir}")
        else:
            shutil.rmtree(workdir, ignore_errors=True)
    sys.exit(code)


if __name__ == "__main__":
    main()
