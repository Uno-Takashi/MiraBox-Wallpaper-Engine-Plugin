"""Wallpapers from project.json: plain-text titles, kinds, safe preview names, keys, order and Workshop pages."""

import pytest

from wallpaper_controls.domain import wallpapers as w

FOLDER = r"C:\Steam\steamapps\workshop\content\431960\2000000001"


def make(**changes):
    base = dict(
        key="workshop/2000000001", title="Aurora Peaks", kind="scene", source=w.WORKSHOP, folder=FOLDER,
        project_file=FOLDER + r"\project.json", preview_file=FOLDER + r"\preview.jpg", rating="Everyone",
        workshop_id="2000000001",
    )  # fmt: skip
    base.update(changes)
    return w.Wallpaper(**base)


@pytest.mark.parametrize(
    ("raw", "clean"),
    [
        ("Aurora Peaks", "Aurora Peaks"),
        ("  Neon\tRain \n Over  the Harbour ", "Neon Rain Over the Harbour"),
        ("夜の街", "夜の街"),
        ("bell\x07 and\x00 nul\x1b[31m", "bell and nul[31m"),
        ("\u202eevil", "evil"),  # a right-to-left override is a format control: dropped
        ("", "Untitled"),
        ("   ", "Untitled"),
        (None, "Untitled"),
        (42, "42"),
        ("x" * 300, "x" * 117 + "..."),
    ],
)
def test_titles_are_plain_text(raw, clean):
    assert w.clean_title(raw) == clean
    assert len(w.clean_title(raw)) <= w.MAX_TITLE


def test_parse_project_reads_the_fields():
    info = w.parse_project(
        {"title": " Tidal Glow ", "type": "Video", "preview": "preview.gif", "contentrating": "Everyone", "x": 1}
    )
    assert info == w.ProjectInfo(title="Tidal Glow", kind="video", preview="preview.gif", rating="Everyone")


@pytest.mark.parametrize("data", [None, [], "text", 3])
def test_parse_project_refuses_what_is_not_an_object(data):
    assert w.parse_project(data) is None


def test_parse_project_defaults():
    info = w.parse_project({"type": "something-new", "contentrating": {"odd": 1}})
    assert info == w.ProjectInfo(title="Untitled", kind="unknown", preview="", rating="")


@pytest.mark.parametrize(
    ("name", "safe"),
    [
        ("preview.jpg", "preview.jpg"),
        ("Preview Image.PNG", "Preview Image.PNG"),
        ("../preview.jpg", ""),
        ("..", ""),
        (".", ""),
        ("sub/preview.jpg", ""),
        ("sub\\preview.jpg", ""),
        ("C:preview.jpg", ""),
        ("pre\x00view.jpg", ""),
        ("x" * 256, ""),
        ("", ""),
        (None, ""),
        (7, ""),
    ],
)
def test_preview_names_must_be_bare_file_names(name, safe):
    assert w.safe_file_name(name) == safe


def test_keys_ratings_and_workshop_pages():
    paper = make()
    assert paper.everyone and paper.workshop_url == "https://steamcommunity.com/sharedfiles/filedetails/?id=2000000001"
    assert not make(rating="").everyone and not make(rating="Mature").everyone
    assert make(source=w.BUNDLED, workshop_id="", key="bundled/x").workshop_url is None
    assert make(workshop_id="12a").workshop_url is None
    assert w.wallpaper_key(w.WORKSHOP, "2000000001") == "workshop/2000000001"
    assert w.workshop_id(w.WORKSHOP, "2000000001") == "2000000001"
    assert w.workshop_id(w.WORKSHOP, "not-a-number") == "" and w.workshop_id(w.OWN, "123") == ""


def test_folders_compare_without_case_or_slash_style():
    assert w.normalise_folder("C:\\Steam\\Items\\123\\") == "c:/steam/items/123"
    assert w.folder_of("C:/Steam/Items/123/scene.pkg") == "c:/steam/items/123"
    assert w.folder_of("scene.pkg") == ""
    assert make().folder_id == w.normalise_folder(FOLDER)


def test_the_library_is_sorted_by_title_then_key():
    a, b, c = make(title="beta", key="k2"), make(title="Alpha", key="k3"), make(title="beta", key="k1")
    assert w.sorted_library([a, b, c]) == (b, c, a)


def test_find_by_key_and_folder():
    a, b = make(key="workshop/1", folder=r"C:\x\1"), make(key="own/2", folder=r"C:\x\2")
    assert w.find([a, b], "own/2") is b and w.find([a, b], "nope") is None and w.find([a, b], "") is None
    assert w.find_by_folder([a, b], "c:/x/1") is a and w.find_by_folder([a, b], None) is None
