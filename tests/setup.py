"""Runs `scripts/setup` against stand-ins for GitHub, the browser, Healthchecks.io and crates.io."""

import html
import importlib.machinery
import importlib.util
import json
import pathlib
import re
import subprocess
import threading
import urllib.error
import urllib.request

path = pathlib.Path(__file__).resolve().parent.parent / "scripts/setup"
loader = importlib.machinery.SourceFileLoader("setup_script", str(path))
setup = importlib.util.module_from_spec(importlib.util.spec_from_loader("setup_script", loader))
loader.exec_module(setup)

ran, saved, configs, manifests = [], {}, [], []


def run(*command, text=None):
    command = [str(part) for part in command]
    ran.append(command)
    if command[0] == "cargo":
        name = command[-1].split("/")[-2]
        packages = [{"name": f"redhaven-{name}", "publish": None}, {"name": "rules", "publish": []}]
        return json.dumps({"packages": packages})
    if command[1:3] in (["secret", "list"], ["variable", "list"]):
        old = ["CARGO_REGISTRY_TOKEN"] if command[-3:] == ["release", "--json", "name"] and "redhaven-oss/tenantry" in command else []
        return json.dumps([{"name": name} for name in [*saved, *old]])
    if command[1:3] == ["secret", "set"]:
        saved[command[3]] = text
    if command[1:3] == ["variable", "set"]:
        saved[command[3]] = command[-1]
    if "conversions" in command[-1]:
        assert command[-1] == "app-manifests/the-code/conversions"
        return json.dumps({"pem": "pem-1", "client_id": "Iv1", "slug": "bot"})
    return json.dumps({"private": False})


def browser(url):
    """Sends the form as GitHub's page would, and comes back with a wrong state first."""
    if not url.startswith("http://127.0.0.1"):
        return

    def visit():
        page = urllib.request.urlopen(url).read().decode()
        manifest = json.loads(html.unescape(re.search(r'name="manifest" value="([^"]*)"', page)[1]))
        manifests.append(manifest)
        state = re.search(r"\?state=([\w-]+)", page)[1]
        try:
            urllib.request.urlopen(f"{manifest['redirect_url']}?code=forged&state=wrong")
            raise SystemExit("It takes a code with a wrong state.")
        except urllib.error.HTTPError:
            urllib.request.urlopen(f"{manifest['redirect_url']}?code=the-code&state={state}")

    threading.Thread(target=visit).start()


def call(url, headers, body=None):
    if "healthchecks" in url:
        return {"ping_url": "https://hc-ping.com/1"}
    if body:
        configs.append(body["github_config"])
    return {"github_configs": []}


answers = {"API key": "hc-1", "The token that it shows": "sk-ant-oat-1", "Token": "cio-1"}
setup.run, setup.call, setup.ask = run, call, answers.get
setup.webbrowser.open = browser
setup.input = lambda prompt: "y"
setup.shutil.which = lambda tool: None if tool == "claude" else tool
setup.subprocess.run = lambda command, **_: ran.append([str(part) for part in command]) or subprocess.CompletedProcess(command, 0)
setup.os.environ.pop("GITHUB_ACTIONS", None)
setup.main()

assert [command[1] for command in ran if command[0].endswith("setup-repo")] == setup.ALL
assert saved["APP_PRIVATE_KEY"] == "pem-1" and saved["HEALTHCHECKS_URL"] == "https://hc-ping.com/1"
assert list(saved)[-1] == "APP_CLIENT_ID", "The daily run must not start before the other keys exist."
assert manifests[0]["default_permissions"] == setup.PERMISSIONS and manifests[0]["public"] is False
assert [config["crate"] for config in configs] == [f"redhaven-{name}" for name in setup.RUST]
assert all(config["environment"] == "release" for config in configs)
assert not any(key in part for key in ("pem-1", "sk-ant-oat-1", "cio-1", "hc-1") for command in ran for part in command), "A key is in an argument."
deleted = [command for command in ran if command[1:3] == ["secret", "delete"]]
assert [command[4:] for command in deleted] == [["--repo", "redhaven-oss/tenantry", "--env", "release"]]
before = dict(saved)
setup.main()
assert saved == before and len(manifests) == 1, "A second run must change nothing."
