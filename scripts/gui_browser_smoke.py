"""Optional real browser acceptance test; no user data, network or fake UI.

Run after the integrated frontend bundle is built::
    python -m pip install -e '.[render]' 'playwright>=1.48'
    python -m playwright install chromium
    python scripts/gui_browser_smoke.py --screenshots /absolute/test-output
On Windows an already installed signed Edge is an alternative: --channel msedge.
The runner intentionally fails if a working browser or integrated bundle is absent.
"""
from __future__ import annotations

import argparse
import os
import time
from contextlib import ExitStack, contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event, Thread
from urllib.parse import urlsplit


class Fixture(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, kind: str):
        super().__init__(("127.0.0.1", 0), FixtureHandler)
        self.kind = kind
        self.release = Event()
        self.entered = Event()
        self.bad = True

    @property
    def url(self):
        return f"http://127.0.0.1:{self.server_port}/"


class FixtureHandler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass

    def do_GET(self):
        path = urlsplit(self.path).path
        fixture = self.server
        if path == "/robots.txt":
            return self.reply(200, b"User-agent: *\nAllow: /\n", "text/plain")
        if path == "/sitemap.xml":
            listing = [fixture.url, fixture.url+"guide"]
            if fixture.kind == "partial":
                listing.append(fixture.url+"missing")
            data = '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(
                f"<url><loc>{u}</loc></url>" for u in listing
            ) + "</urlset>"
            return self.reply(200, data.encode(), "application/xml")
        if fixture.kind == "empty" and path in ("/", "/guide"):
            return self.reply(403, b"Deliberately unavailable", "text/plain")
        if fixture.kind == "slow" and path == "/":
            fixture.entered.set()
            fixture.release.wait(30)
        if fixture.kind == "partial" and path == "/missing" and fixture.bad:
            return self.reply(403, b"Deliberately blocked fixture", "text/plain")
        if path not in ("/", "/guide", "/missing"):
            return self.reply(404, b"Not a fixture route", "text/plain")
        label = "Fixture entry" if path == "/" else "Exact source guide" if path == "/guide" else "Recovered source"
        links = '<a href="/guide">Exact source guide</a>'
        if fixture.kind == "partial":
            links += '<a href="/missing">Recovered source</a>'
        body = f"<html><head><title>{label}</title></head><body><main><article><h1>{label}</h1><p>" + (
            "Synthetic source-linked documentation explains fixture behavior and acceptance checks. " * 12
        ) + f"</p>{links}</article></main></body></html>"
        self.reply(200, body.encode(), "text/html; charset=utf-8")

    def reply(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        try:
            self.wfile.write(body)
        except (ConnectionResetError, BrokenPipeError):
            pass


@contextmanager
def fixture(kind):
    server = Fixture(kind)
    thread = Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield server
    finally:
        server.release.set()
        server.shutdown()
        server.server_close()
        thread.join(3)


# Keep the actual OS profile paths required by the browser sandbox. Do not
# pass CI tokens, proxy credentials, or arbitrary inherited variables to Edge.
_BROWSER_OS_KEYS = {
    "SYSTEMROOT", "WINDIR", "SYSTEMDRIVE", "COMSPEC", "PATH", "PATHEXT",
    "HOME", "USERPROFILE", "HOMEDRIVE", "HOMEPATH", "USERNAME", "USERDOMAIN",
    "APPDATA", "LOCALAPPDATA", "ALLUSERSPROFILE", "PROGRAMDATA",
    "PROGRAMFILES", "PROGRAMFILES(X86)", "PROGRAMW6432", "TEMP", "TMP",
    "TMPDIR", "LANG", "LC_ALL", "LD_LIBRARY_PATH", "XDG_RUNTIME_DIR",
    "PROCESSOR_ARCHITECTURE", "PROCESSOR_IDENTIFIER", "NUMBER_OF_PROCESSORS",
}


def browser_environment():
    return {key: value for key, value in os.environ.items()
            if key.upper() in _BROWSER_OS_KEYS}


def wait_job_snapshot(read_status, states, *, expected_id=None, old_id=None,
                      worker_alive=False, timeout=60.0):
    """Return the exact observed RPC snapshot that meets the job conditions."""
    if (expected_id is None) == (old_id is None):
        raise ValueError("Specify exactly one expected job ID or previous job ID")
    wanted = (states,) if isinstance(states, str) else tuple(states)
    deadline = time.monotonic() + timeout
    last = {}
    while time.monotonic() < deadline:
        status = read_status()
        job = status.get("job") if isinstance(status, dict) else None
        alive = status.get("worker_alive") if isinstance(status, dict) else None
        ok = isinstance(status, dict) and status.get("success") is True
        last = {
            "success": ok,
            "worker_alive": alive,
            "job_state": job.get("state") if isinstance(job, dict) else None,
            "revision": job.get("revision") if isinstance(job, dict) else None,
            "status_keys": sorted(status) if isinstance(status, dict) else [],
            "job_keys": sorted(job) if isinstance(job, dict) else [],
        }
        if ok and isinstance(job, dict) and isinstance(job.get("id"), str) and job["id"]:
            identity = job["id"] == expected_id if expected_id is not None else job["id"] != old_id
            if identity and job.get("state") in wanted and (worker_alive is None or alive is worker_alive):
                if worker_alive is False:
                    required = ("pages_captured", "results", "completed", "partial", "failed")
                    assert all(key in job for key in required), f"Terminal job fields missing: {last}"
                    assert type(job["pages_captured"]) is int and job["pages_captured"] >= 0
                    assert isinstance(job["results"], list)
                    assert all(type(job[key]) is int and job[key] >= 0 for key in ("completed", "partial", "failed"))
                    assert sum(r.get("pages_captured", 0) for r in job["results"]) == job["pages_captured"]
                return job
        time.sleep(min(0.1, max(0.0, deadline - time.monotonic())))
    raise AssertionError(f"No matching job snapshot for states {wanted}: {last}")


def smoke(args, temp, context):
    # Configure synthetic home before importing product settings/storage modules.
    for key in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "http_proxy", "https_proxy", "all_proxy"):
        os.environ.pop(key, None)
    os.environ.update(HOME=str(temp), USERPROFILE=str(temp), XDG_CONFIG_HOME=str(temp/"config"),
                      APPDATA=str(temp/"appdata"), LOCALAPPDATA=str(temp/"localappdata"),
                      DOCHARVEST_HOME=str(temp/"library"), NO_PROXY="127.0.0.1,localhost", no_proxy="127.0.0.1,localhost")
    os.chdir(temp)
    from docharvest.gui.app import get_web_dir
    from docharvest.gui.bridge import ApiBridge
    from docharvest.gui.server import GuiServer
    from docharvest.storage import StorageManager
    from playwright.sync_api import expect

    web = get_web_dir()
    assert (web/"index.html").is_file(), "Build the integrated frontend first."
    bridge = ApiBridge(storage_manager=StorageManager(base_dir=temp/"library"))
    with ExitStack() as stack:
        slow = stack.enter_context(fixture("slow"))
        good = stack.enter_context(fixture("good"))
        partial = stack.enter_context(fixture("partial"))
        empty = stack.enter_context(fixture("empty"))
        gui = GuiServer(("127.0.0.1", 0), web, bridge)
        thread = Thread(target=gui.serve_forever, daemon=True)
        thread.start()
        stack.callback(gui.stop)
        stack.callback(slow.release.set)
        app = f"http://127.0.0.1:{gui.server_port}/"
        allowed = {gui.server_port, slow.server_port, good.server_port, partial.server_port, empty.server_port}
        external = []
        def guard(route):
            target = urlsplit(route.request.url)
            if target.scheme in ("data", "blob") or (target.hostname == "127.0.0.1" and target.port in allowed):
                route.continue_()
            else:
                external.append(route.request.url)
                route.abort()
        context.route("**/*", guard)
        # This application uses SSE, not WebSockets. Block every WebSocket at
        # the browser routing layer; require a Playwright version supporting it.
        if not hasattr(context, "route_web_socket"):
            raise RuntimeError("Playwright >=1.48 is required for safe WebSocket routing")
        def reject_websocket(socket):
            external.append(f"Unexpected WebSocket: {socket.url}")
            socket.close(code=1008, reason="Fixture uses SSE; WebSockets are blocked")
        context.route_web_socket("**/*", reject_websocket)
        page = context.new_page()
        stack.callback(page.close)
        errors = []
        page.on("pageerror", lambda error: errors.append(str(error)))
        page.goto(app)
        expect(page.get_by_role("heading", name="Capture workbench")).to_be_visible(timeout=15000)
        if page.get_by_role("button", name="Skip onboarding tour").is_visible():
            page.get_by_role("button", name="Skip onboarding tour").click()
        expect(page.get_by_text("Local bridge connected")).to_be_visible(timeout=15000)

        def rpc(method, *values):
            # The live GUI's authenticated local shim; never a mock API.
            return page.evaluate("""async ([method, values]) => {
                let timer;
                try {
                    return await Promise.race([
                        window.pywebview.api[method](...values),
                        new Promise((_, reject) => {
                            timer = setTimeout(() => reject(new Error("Local RPC deadline exceeded")), 5000);
                        })
                    ]);
                } finally { clearTimeout(timer); }
            }""", [method, values])

        def wait_job(state, *, expected_id=None, old_id=None, worker_alive=False, timeout=60.0):
            return wait_job_snapshot(
                lambda: rpc("get_capture_status"), state, expected_id=expected_id,
                old_id=old_id, worker_alive=worker_alive, timeout=timeout,
            )

        def nav(label):
            if page.get_by_role("button", name="Open workspace navigation").is_visible():
                page.get_by_role("button", name="Open workspace navigation").click()
            page.get_by_role("navigation", name="Main navigation").get_by_role("button", name=label, exact=False).click()

        def start(url):
            mode_button = page.get_by_role("button", name="Single URL", exact=True)
            expect(mode_button).to_be_enabled()
            mode_button.click()
            page.get_by_role("textbox", name="Documentation URL").fill(url)
            start_button = page.get_by_role("button", name="Start capture", exact=True)
            expect(start_button).to_be_enabled()
            start_button.click()

        def expect_single_result(label, pages):
            region = page.get_by_role("region", name="Capture results")
            expect(region).to_be_visible(timeout=15000)
            summary = region.locator("summary").first
            expect(summary.get_by_text(label, exact=True)).to_be_visible()
            expect(summary.get_by_text(f"{pages} pages", exact=True)).to_be_visible()
            expect(page.get_by_role("button", name="Cancel capture", exact=True)).not_to_be_visible()
            expect(page.get_by_role("button", name="Start capture", exact=True)).to_be_visible()
            return region

        def screenshot(name):
            if args.screenshots is not None:
                page.screenshot(path=str(args.screenshots/(name+".png")), animations="disabled")

        # A real held HTTP response guarantees that route changes happen mid-run.
        start(slow.url)
        assert slow.entered.wait(15), "Fixture did not receive capture"
        initial = rpc("get_capture_status")
        assert initial["job"]["state"] == "running"
        job_id = initial["job"]["id"]
        expect(page.get_by_role("button", name="Cancel capture", exact=True)).to_be_visible()
        nav("Library")
        expect(page.get_by_role("heading", name="Document Library")).to_be_visible()
        nav("Capture")
        page.reload()
        expect(page.get_by_role("button", name="Cancel capture", exact=True)).to_be_visible(timeout=15000)
        assert rpc("get_capture_status")["job"]["id"] == job_id
        assert not rpc("cancel_capture", "not-this-job")["success"]
        assert rpc("get_capture_status")["job"]["state"] == "running"
        screenshot("capture-running")
        slow.release.set()
        done = wait_job("completed", expected_id=job_id)
        assert done["urls"] == [slow.url] and done["mode"] == "single"
        assert done["pages_captured"] == 2 and done["completed"] == 1
        assert len(done["results"]) == 1 and done["results"][0]["outcome"] == "completed"
        assert done["results"][0]["pages_captured"] == 2
        expect_single_result("Captured", 2)
        screenshot("capture-complete")

        # Batch uses controller scope, not mutable draft URLs; cancel remains real.
        slow.release.clear()
        slow.entered.clear()
        page.get_by_role("button", name="Batch queue").click()
        page.get_by_role("textbox", name="URLs (one per line)").fill(slow.url+"\n"+good.url)
        page.get_by_role("button", name="Add URLs").click()
        page.get_by_role("button", name="Run Batch").click()
        assert slow.entered.wait(15)
        batch = rpc("get_capture_status")["job"]
        assert batch["mode"] == "batch" and len(batch["urls"]) == 2
        expect(page.get_by_role("button", name="Single URL")).to_be_disabled()
        page.get_by_role("button", name="Cancel Batch").click()
        # Confirm the owned worker has received cancellation before allowing
        # the held request to complete. Never race release against the click.
        wait_job(("cancelling", "cancelled"), expected_id=batch["id"],
                 worker_alive=None, timeout=10.0)
        slow.release.set()
        cancelled = wait_job("cancelled", expected_id=batch["id"])
        assert cancelled["urls"] == [slow.url, good.url] and cancelled["mode"] == "batch"
        assert len(cancelled["results"]) <= 1
        assert all(r["url"] == slow.url for r in cancelled["results"])

        # Capture a real partial result on a separate fixture domain. Re-enable the
        # deliberately blocked route and retry the entire source from its result.
        start(partial.url)
        failed = wait_job("partial", old_id=cancelled["id"])
        assert failed["urls"] == [partial.url] and failed["mode"] == "single"
        assert len(failed["results"]) == 1 and failed["results"][0]["outcome"] == "partial"
        assert failed["pages_captured"] == 2 and failed["partial"] == 1
        assert failed["results"][0]["pages_failed"] == 1
        assert failed["results"][0]["failed_urls"][0][0] == partial.url + "missing"
        region = expect_single_result("Partial result", 2)
        region.locator("summary").first.click()
        expect(page.get_by_role("button", name="Retry source")).to_be_enabled()
        screenshot("capture-partial")
        partial.bad = False
        page.get_by_role("button", name="Retry source").click()
        retried = wait_job("completed", old_id=failed["id"])
        assert retried["urls"] == failed["urls"] and retried["options"] == failed["options"]
        assert retried["pages_captured"] == 3 and retried["completed"] == 1
        assert len(retried["results"]) == 1 and retried["results"][0]["outcome"] == "completed"
        assert retried["results"][0]["pages_failed"] == 0
        expect_single_result("Captured", 3)
        start(empty.url)
        zero = wait_job("failed", old_id=retried["id"])
        assert zero["urls"] == [empty.url] and zero["mode"] == "single"
        assert zero["pages_captured"] == 0 and zero["failed"] == 1
        assert len(zero["results"]) == 1 and zero["results"][0]["outcome"] == "failed"
        expect_single_result("Failed", 0)

        nav("Library")
        expect(page.get_by_role("heading", name="Document Library")).to_be_visible()
        expect(page.get_by_role("textbox", name="Filter documentation library")).to_be_visible()
        domain = urlsplit(partial.url).netloc
        page.get_by_role("textbox", name="Filter documentation library").fill(domain)
        page.get_by_role("button", name=f"Read {domain}", exact=True).click()
        reader = page.get_by_role("dialog")
        expect(reader).to_be_visible()
        guide = reader.get_by_label("Document pages", exact=True).get_by_role("button", name="Exact source guide", exact=True)
        guide.click()
        expect(guide).to_have_attribute("aria-current", "page")
        source_link = reader.get_by_role("link", name=partial.url+"guide", exact=True)
        expect(source_link).to_be_visible()
        expect(source_link).to_have_attribute("href", partial.url+"guide")
        expect(reader.get_by_text("Loading document…", exact=True)).not_to_be_visible()
        expect(reader.locator("article").get_by_text("Synthetic source-linked documentation explains fixture behavior and acceptance checks.", exact=False)).to_be_visible()
        screenshot("reader-source")
        page.keyboard.press("Escape")
        expect(reader).not_to_be_visible()
        page.get_by_role("textbox", name="Filter documentation library").fill("")
        screenshot("library")
        nav("Capture")

        # Real layout checks: desktop/tablet/phone, theme switch, keyboard nav and
        # reduced motion media preference. No claim of full accessibility audit.
        for width in (1366, 768, 360):
            page.set_viewport_size({"width": width, "height": 900})
            expect(page.get_by_role("heading", name="Capture workbench")).to_be_visible()
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth + 1"), f"Horizontal overflow at {width}"
            assert page.evaluate("matchMedia('(prefers-reduced-motion: reduce)').matches")
            theme = page.evaluate("document.documentElement.classList.contains('dark')")
            page.get_by_role("button", name="Switch theme", exact=True).click()
            page.wait_for_function("(old) => document.documentElement.classList.contains('dark') !== old", arg=theme)
            screenshot(f"workbench-{width}")
            if width == 360:
                page.get_by_role("button", name="Open workspace navigation").focus()
                page.keyboard.press("Enter")
                expect(page.get_by_role("navigation", name="Main navigation")).to_be_visible()
                page.keyboard.press("Escape")
                expect(page.get_by_role("navigation", name="Main navigation")).not_to_be_visible()
        assert not external, f"Unexpected external requests: {external}"
        assert not errors, f"Browser uncaught errors: {errors}"
        print("PASS: actual GUI browser acceptance; isolated synthetic data only")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--channel", choices=["msedge"], help="Use existing installed signed Edge instead of Playwright Chromium")
    parser.add_argument("--screenshots", type=Path, help="Optional directory for actual runtime fixture screenshots")
    args = parser.parse_args()
    if args.screenshots:
        args.screenshots = args.screenshots.resolve()
        args.screenshots.mkdir(parents=True, exist_ok=True)
        if not args.screenshots.is_dir() or any(args.screenshots.iterdir()):
            parser.error("--screenshots requires a new or empty directory")
    from playwright.sync_api import sync_playwright

    # Start the browser driver and browser before overriding application data
    # paths. In hosted Windows, Edge needs the runner's real OS profile paths
    # to initialize its sandbox; using product fixture paths can prevent launch.
    browser_env = browser_environment()
    runner_temp = os.environ.get("RUNNER_TEMP")
    with TemporaryDirectory(prefix="docharvest-gui-smoke-", dir=runner_temp) as folder:
        original = Path.cwd()
        root = Path(folder)
        product_home = root / "product-home"
        product_home.mkdir()
        try:
            with ExitStack() as browser_stack:
                pw = browser_stack.enter_context(sync_playwright())
                context = pw.chromium.launch_persistent_context(
                    user_data_dir=str(root / "browser-profile"),
                    channel=args.channel,
                    headless=True,
                    chromium_sandbox=True,
                    env=browser_env,
                    args=["--no-proxy-server"],
                    viewport={"width": 1366, "height": 900},
                    reduced_motion="reduce",
                    service_workers="block",
                )
                browser_stack.callback(context.close)
                smoke(args, product_home, context)
        finally:
            os.chdir(original)


if __name__ == "__main__":
    main()
