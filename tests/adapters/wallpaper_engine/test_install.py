"""Finding Wallpaper Engine: Steam's registry value, libraryfolders.vdf, and the folder setting (fixtures only)."""

from pathlib import Path

from wallpaper_controls.adapters.wallpaper_engine import install

VDF = r""""libraryfolders"
{
	"0"
	{
		"path"		"{steam}"
		"label"		""
		"apps"
		{
			"228980"		"1"
		}
	}
	"1"
	{
		"path"		"{library}"
		"apps"
		{
			"431960"		"123456"
		}
	}
}
"""


def engine_folder(library: Path) -> Path:
    folder = library / "steamapps" / "common" / "wallpaper_engine"
    folder.mkdir(parents=True)
    (folder / "wallpaper64.exe").write_bytes(b"MZ")
    return folder


def steam_with_library(tmp_path: Path) -> tuple[Path, Path]:
    steam, library = tmp_path / "Steam", tmp_path / "Library"
    (steam / "steamapps").mkdir(parents=True)
    text = VDF.replace("{steam}", str(steam).replace("\\", "\\\\")).replace(
        "{library}", str(library).replace("\\", "\\\\")
    )
    (steam / "steamapps" / "libraryfolders.vdf").write_text(text, encoding="utf-8")
    return steam, library


def test_parse_vdf():
    data = install.parse_vdf('"a" { "b" "c\\\\d" "e" { "f" "g" } } "h" "i"')
    assert data == {"a": {"b": "c\\d", "e": {"f": "g"}}, "h": "i"}
    assert install.parse_vdf("") == {}
    assert install.parse_vdf('"a" { "b" ') == {"a": {}}  # cut short: what was read so far
    assert install.parse_vdf('"a" "b" "c"') == {"a": "b"}  # a key without value is dropped
    assert install.parse_vdf('// comment\n"a" "b"') == {"a": "b"}
    assert install.parse_vdf('{ } "x" "y"') == {"x": "y"}


def test_found_in_the_library_that_lists_the_app(tmp_path):
    steam, library = steam_with_library(tmp_path)
    folder = engine_folder(library)
    workshop = library / "steamapps" / "workshop" / "content" / "431960"
    workshop.mkdir(parents=True)
    found = install.locate("", steam_path=lambda: str(steam))
    assert found is not None
    assert found.folder == str(folder) and found.workshop == str(workshop)
    assert found.config_file == str(folder / "config.json")


def test_found_in_steam_itself_and_without_workshop(tmp_path):
    steam, _ = steam_with_library(tmp_path)
    folder = engine_folder(steam)
    found = install.locate("", steam_path=lambda: str(steam))
    assert found.folder == str(folder) and found.workshop == ""


def test_not_found(tmp_path):
    steam, _ = steam_with_library(tmp_path)
    assert install.locate("", steam_path=lambda: str(steam)) is None
    assert install.locate("", steam_path=lambda: None) is None
    assert install.locate("", steam_path=lambda: str(tmp_path / "nowhere")) is None


def test_a_huge_vdf_is_not_read(tmp_path):
    steam = tmp_path / "Steam"
    (steam / "steamapps").mkdir(parents=True)
    (steam / "steamapps" / "libraryfolders.vdf").write_bytes(b" " * (install.MAX_VDF + 1))
    engine_folder(steam)
    assert install.locate("", steam_path=lambda: str(steam)).folder.endswith(
        "wallpaper_engine"
    )  # steam itself still tried


def test_the_folder_setting_wins_when_it_holds_the_executable(tmp_path):
    steam, library = steam_with_library(tmp_path)
    engine_folder(library)
    own = tmp_path / "Games" / "steamapps" / "common" / "wallpaper_engine"
    own.mkdir(parents=True)
    (own / "wallpaper32.exe").write_bytes(b"MZ")
    workshop = tmp_path / "Games" / "steamapps" / "workshop" / "content" / "431960"
    workshop.mkdir(parents=True)
    found = install.locate(str(own), steam_path=lambda: str(steam))
    assert found.folder == str(own) and found.workshop == str(workshop)
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    (elsewhere / "wallpaper64.exe").write_bytes(b"MZ")
    assert install.locate(str(elsewhere), steam_path=lambda: None).workshop == ""
    # a folder without the executable is ignored: Steam's is used
    assert install.locate(str(tmp_path), steam_path=lambda: str(steam)).folder.startswith(str(library))


class FakeKey:
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False


class FakeWinreg:
    """The calls read_steam_path makes, without touching the real registry."""

    HKEY_CURRENT_USER = "HKCU"

    def __init__(self, value=None, error=None):
        self.value, self.error, self.opened = value, error, []

    def OpenKey(self, root, path):  # noqa: N802 (winreg's names)
        self.opened.append((root, path))
        if self.error:
            raise self.error
        return FakeKey()

    def QueryValueEx(self, key, name):  # noqa: N802
        assert name == "SteamPath"
        return self.value, 1


def test_the_registry_reader():
    fake = FakeWinreg("c:/program files (x86)/steam")
    assert install.read_steam_path(fake) == "c:/program files (x86)/steam"
    assert fake.opened == [("HKCU", r"Software\Valve\Steam")]
    assert install.read_steam_path(FakeWinreg(error=FileNotFoundError())) is None
    assert install.read_steam_path(FakeWinreg("")) is None


def test_without_winreg_there_is_no_steam_path(monkeypatch):
    import builtins

    real_import = builtins.__import__

    def no_winreg(name, *args, **kwargs):
        if name == "winreg":
            raise ImportError("not Windows")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", no_winreg)
    assert install.read_steam_path() is None
