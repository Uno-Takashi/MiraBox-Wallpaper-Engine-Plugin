"""The write gate: only the commands of contracts/wallpaper-engine.md, with well-formed arguments."""

import pytest

from wallpaper_controls.domain import commands
from wallpaper_controls.domain.commands import Command, verdict
from wallpaper_controls.domain.errors import UnsafeCommand

PROJECT = r"C:\Program Files (x86)\Steam\steamapps\workshop\content\431960\123\project.json"


def test_the_allow_list_is_exactly_the_contract():
    assert commands.ALLOWED == {"pause", "play", "mute", "unmute", "openWallpaper", "getWallpaper"}
    assert commands.READ_ONLY == {"getWallpaper"}


@pytest.mark.parametrize(
    ("command", "arguments"),
    [
        (commands.pause(), ("-control", "pause")),
        (commands.play(), ("-control", "play")),
        (commands.mute(), ("-control", "mute")),
        (commands.unmute(), ("-control", "unmute")),
        (commands.open_wallpaper(PROJECT, None), ("-control", "openWallpaper", "-file", PROJECT)),
        (commands.open_wallpaper(PROJECT, 1), ("-control", "openWallpaper", "-file", PROJECT, "-monitor", "1")),
        (commands.get_wallpaper(None), ("-control", "getWallpaper")),
        (commands.get_wallpaper(0), ("-control", "getWallpaper", "-monitor", "0")),
    ],
)
def test_arguments_are_a_list_in_the_documented_order(command, arguments):
    assert command.arguments() == arguments


@pytest.mark.parametrize(
    "verb",
    ["stop", "nextWallpaper", "closeWallpaper", "applyProperties", "openPlaylist", "openProfile", "hideIcons",
     "showIcons", "revealWallpaper", "PAUSE", "", "pause;stop"],
)  # fmt: skip
def test_every_other_command_is_refused(verb):
    with pytest.raises(UnsafeCommand):
        verdict(Command(verb))
    with pytest.raises(UnsafeCommand):
        Command(verb).arguments()


@pytest.mark.parametrize("monitor", [-1, 16, 99])
def test_monitors_outside_0_to_15_are_refused(monitor):
    with pytest.raises(UnsafeCommand, match="monitor"):
        verdict(commands.open_wallpaper(PROJECT, monitor))


def test_a_monitor_must_be_a_plain_int():
    with pytest.raises(UnsafeCommand):
        verdict(Command("openWallpaper", PROJECT, True))  # bool is an int subclass: refused
    with pytest.raises(UnsafeCommand):
        verdict(Command("openWallpaper", PROJECT, "1"))  # type: ignore[arg-type]


@pytest.mark.parametrize(
    "path",
    [
        "",
        "project.json",  # relative
        "/home/user/project.json",  # not a Windows path
        r"C:\wallpapers\scene.pkg",  # not a project.json
        r"C:\wallpapers\notproject.json",
        "-file C:\\x\\project.json",
        "C:\\x\\project.json\n-control stop",
        'C:\\x"\\project.json',
        "C:\\x|y\\project.json",
        "C:\\" + "a\\" * 200 + "project.json",  # longer than 260 characters
    ],
)
def test_bad_files_are_refused(path):
    with pytest.raises(UnsafeCommand):
        verdict(commands.open_wallpaper(path, None))


def test_forward_slashes_and_case_are_accepted():
    verdict(commands.open_wallpaper("D:/SteamLibrary/steamapps/common/wallpaper_engine/projects/x/Project.JSON", 0))


def test_commands_without_parameters_take_none():
    with pytest.raises(UnsafeCommand):
        verdict(Command("pause", PROJECT))
    with pytest.raises(UnsafeCommand):
        verdict(Command("mute", "", 0))
    with pytest.raises(UnsafeCommand):
        verdict(Command("getWallpaper", PROJECT))


def test_open_needs_a_file():
    with pytest.raises(UnsafeCommand):
        verdict(Command("openWallpaper"))


def test_read_only_and_describe():
    assert commands.get_wallpaper(0).read_only and not commands.pause().read_only
    assert commands.open_wallpaper(PROJECT, None).describe() == "openWallpaper (all monitors)"
    assert commands.open_wallpaper(PROJECT, 1).describe() == "openWallpaper (monitor 2)"
    assert commands.play().describe() == "play"
