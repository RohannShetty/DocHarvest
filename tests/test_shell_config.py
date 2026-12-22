"""Shell-lane tests — config wiring (utils/config.py).

Precedence: built-in defaults < global < project < preset < CLI overrides.
No network; config files are written to temp dirs.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from docharvest.api import CaptureOptions
from docharvest.utils.config import (
    AppConfig,
    capture_options_from_config,
    find_config_files,
    init_default_config,
    load_full_config,
)


def write_toml(path: Path, text: str) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


GLOBAL_TOML = """\
[defaults]
workers = 3
timeout = 30.0
"""

PROJECT_TOML = """\
[defaults]
workers = 7
path_scope = ["/api/"]

[presets.api-docs]
url = "https://docs.example.com/"
max_pages = 500
exclude_paths = ["/forum/"]
site_versions = ["v2"]
output_mode = "local"
snapshot = false
"""


@pytest.fixture
def cfg(tmp_path) -> AppConfig:
    global_path = write_toml(tmp_path / "global.toml", GLOBAL_TOML)
    project_path = write_toml(tmp_path / "project.toml", PROJECT_TOML)
    return load_full_config(project_path=project_path,
                            global_path=global_path)


# ── Precedence ──────────────────────────────────────────────────────────


class TestMergePrecedence:
    def test_defaults_survive_without_files(self, tmp_path):
        cfg = load_full_config(
            project_path=tmp_path / "nope.toml",
            global_path=tmp_path / "also-nope.toml",
        )
        options = capture_options_from_config(cfg)
        assert isinstance(options, CaptureOptions)
        assert options.workers == 8          # built-in canonical default
        assert options.timeout == 20.0
        assert options.max_pages is None     # unlimited
        assert options.snapshot is True
        assert options.output_mode == "both"

    def test_project_overrides_global(self, cfg):
        options = capture_options_from_config(cfg)
        assert options.workers == 7            # project beats global(3)
        assert options.timeout == 30.0         # only global set it
        assert options.path_scope == ("/api/",)

    def test_preset_overrides_files(self, cfg):
        options = capture_options_from_config(cfg, preset="api-docs")
        assert options.max_pages == 500
        assert options.exclude_paths == ("/forum/",)
        assert options.site_versions == ("v2",)
        assert options.output_mode == "local"
        assert options.snapshot is False
        # File-level values still apply where the preset is silent.
        assert options.workers == 7
        assert options.path_scope == ("/api/",)

    def test_cli_overrides_everything(self, cfg):
        options = capture_options_from_config(
            cfg, preset="api-docs",
            cli_overrides={"workers": 9, "max_pages": 10,
                           "output_mode": "library"},
        )
        assert options.workers == 9
        assert options.max_pages == 10
        assert options.output_mode == "library"

    def test_none_cli_overrides_are_ignored(self, cfg):
        options = capture_options_from_config(
            cfg, cli_overrides={"workers": None, "timeout": None},
        )
        assert options.workers == 7   # file value survives a None flag
        assert options.timeout == 30.0


class TestPresetLookup:
    def test_unknown_preset_raises_keyerror(self, cfg):
        with pytest.raises(KeyError, match="nope"):
            capture_options_from_config(cfg, preset="nope")

    def test_preset_url_not_swallowed_into_options(self, cfg):
        table = cfg.preset("api-docs")
        assert table["url"] == "https://docs.example.com/"
        options = capture_options_from_config(cfg, preset="api-docs")
        # CaptureOptions has no url field — the caller consumes it.
        assert not hasattr(options, "url")

    def test_case_insensitive_preset_lookup(self, cfg):
        assert cfg.preset("API-DOCS") is not None


# ── Value coercion ──────────────────────────────────────────────────────


class TestValueCoercion:
    def test_max_pages_zero_means_unlimited(self, tmp_path):
        project = write_toml(tmp_path / "p.toml", "[defaults]\nmax_pages = 0\n")
        options = capture_options_from_config(
            load_full_config(project_path=project))
        assert options.max_pages is None

    def test_max_pages_positive_kept(self, tmp_path):
        project = write_toml(tmp_path / "p.toml",
                             "[defaults]\nmax_pages = 25\n")
        options = capture_options_from_config(
            load_full_config(project_path=project))
        assert options.max_pages == 25

    def test_comma_separated_string_becomes_tuple(self, tmp_path):
        project = write_toml(
            tmp_path / "p.toml",
            '[defaults]\npath_scope = "/api/, /sdk/"\n',
        )
        options = capture_options_from_config(
            load_full_config(project_path=project))
        assert options.path_scope == ("/api/", "/sdk/")

    def test_local_dir_expanded(self, tmp_path, monkeypatch):
        project = write_toml(
            tmp_path / "p.toml",
            f"[defaults]\nlocal_dir = '{tmp_path / 'out'}'\n",  # TOML literal string
        )
        options = capture_options_from_config(
            load_full_config(project_path=project))
        assert options.local_dir == tmp_path / "out"

    def test_invalid_output_mode_falls_back_to_both(self, tmp_path):
        project = write_toml(tmp_path / "p.toml",
                             '[defaults]\noutput_mode = "sideways"\n')
        options = capture_options_from_config(
            load_full_config(project_path=project))
        assert options.output_mode == "both"


# ── Legacy compatibility ────────────────────────────────────────────────


class TestLegacyCompat:
    def test_v6_download_section_still_flattens(self, tmp_path):
        legacy = write_toml(
            tmp_path / "legacy.toml",
            "[download]\nworkers = 4\ntimeout = 12\n\n"
            "[output]\ndir = \"~/docs\"\n",
        )
        cfg = load_full_config(project_path=legacy,
                               global_path=tmp_path / "none.toml")
        assert cfg.values["workers"] == 4
        assert cfg.values["timeout"] == 12
        assert cfg.values["dir"] == "~/docs"

    def test_init_default_config_creates_valid_template(self, tmp_path):
        dest = tmp_path / "sub" / "config.toml"
        result = init_default_config(str(dest))
        assert Path(result).is_absolute()
        content = dest.read_text(encoding="utf-8")
        assert "[defaults]" in content
        assert "[presets]" in content
        # Legacy sections documented for v6 upgraders.
        assert "[download]" in content
        assert "[output]" in content

    def test_find_config_files_reports_existing_only(self, tmp_path):
        existing = write_toml(tmp_path / "found.toml", "")
        files = find_config_files()  # real FS: may or may not have configs
        assert all(Path(p).is_file() for _label, p in files)


class TestDynamicConfigAndRetryHardening:
    def test_dynamic_docharvest_home_updates_paths_when_unpatched(self, tmp_path, monkeypatch):
        from docharvest.utils import config as config_module

        custom_home = tmp_path / "dynamic-home"
        monkeypatch.setenv("DOCHARVEST_HOME", str(custom_home))

        paths = dict(config_module.config_search_paths())
        assert paths["global"] == custom_home / "config.toml"

        cfg = config_module.load_full_config(project_path=tmp_path / "absent.toml")
        assert cfg.values["output_dir"] == str(custom_home)

        created = Path(config_module.init_default_config())
        assert created == (custom_home / "config.toml").resolve()
        assert created.is_file()

        saved = Path(config_module.save_config_values({"workers": 11}))
        assert saved == (custom_home / "config.toml").resolve()
        reloaded = config_module.load_full_config(project_path=tmp_path / "absent.toml")
        assert reloaded.values["workers"] == 11

    def test_monkeypatched_global_config_path_overrides_dynamic_home(self, tmp_path, monkeypatch):
        from docharvest.utils import config as config_module

        monkeypatch.setenv("DOCHARVEST_HOME", str(tmp_path / "dynamic-home"))
        patched_global = tmp_path / "override" / "global.toml"
        monkeypatch.setattr(config_module, "GLOBAL_CONFIG_PATH", str(patched_global))

        paths = dict(config_module.config_search_paths())
        assert paths["global"] == patched_global

    def test_create_session_skips_config_when_retries_explicit_and_handles_errors(self, monkeypatch):
        from docharvest.utils import config as config_module
        from docharvest.utils.retry import DEFAULT_RETRIES, create_session

        def boom():
            raise RuntimeError("config read failed")

        monkeypatch.setattr(config_module, "load_full_config", boom)

        # Explicit retries must not call load_full_config() at all
        session_explicit = create_session(retries=4)
        assert session_explicit.get_adapter("https://example.com").max_retries.total == 4

        # retries=None handles config errors gracefully by falling back to DEFAULT_RETRIES
        session_fallback = create_session()
        assert session_fallback.get_adapter("https://example.com").max_retries.total == DEFAULT_RETRIES


def test_missing_toml_parser_fails_only_when_config_exists(tmp_path, monkeypatch):
    from docharvest.utils import config as config_module

    monkeypatch.setattr(config_module, "tomllib", None)
    global_path = tmp_path / "global.toml"
    project_path = tmp_path / "project.toml"
    assert load_full_config(global_path=global_path, project_path=project_path).sources == []
    write_toml(project_path, PROJECT_TOML)
    monkeypatch.setattr(config_module, "find_config_files", lambda: [("project", project_path)])
    with pytest.raises(RuntimeError, match=r"project\.toml.*tomli"):
        load_full_config(global_path=global_path, project_path=project_path)
    with pytest.raises(RuntimeError, match=r"project\.toml.*tomli"):
        config_module.load_config()


def test_malformed_config_does_not_claim_source(tmp_path, caplog):
    global_path = write_toml(tmp_path / "global.toml", GLOBAL_TOML)
    project_path = write_toml(tmp_path / "project.toml", "[defaults\nworkers = 7")
    cfg = load_full_config(global_path=global_path, project_path=project_path)
    assert cfg.values["workers"] == 3
    assert cfg.sources == [f"global:{global_path}"]
    assert "Invalid TOML" in caplog.text
