"""Finding the running Wallpaper Engine with psutil (fake process objects)."""

from wallpaper_controls.adapters.wallpaper_engine import processes as p
from wallpaper_controls.application.ports import EngineProcess


class FakeError(Exception):
    pass


class Proc:
    def __init__(self, pid, name, username, exe, broken=False, created=1000.0):
        self.info = {"pid": pid, "name": name, "username": username, "exe": exe, "create_time": created}
        self.pid, self._exe, self.broken, self.created, self.alive = pid, exe, broken, created, True

    def create_time(self):
        if self.broken:
            raise FakeError("gone")
        return self.created

    def is_running(self):
        return self.alive

    def exe(self):
        if self.broken:
            raise FakeError("gone")
        return self._exe


class FakePsutil:
    """process_iter keeps the Process objects of earlier calls, as psutil 7 does, until cache_clear()."""

    Error = FakeError

    def __init__(self, procs):
        self.procs = procs
        self._cache: dict[int, Proc] = {}

        def process_iter(attrs):
            assert attrs == ["pid", "name", "username", "exe", "create_time"]
            for proc in self.procs:
                yield self._cache.setdefault(proc.pid, proc)  # a reused pid keeps the stale object

        process_iter.cache_clear = self._cache.clear
        self.process_iter = process_iter

    def Process(self, pid):  # noqa: N802 (psutil's name)
        for proc in self.procs:
            if proc.pid == pid:
                return proc
        raise FakeError("no such process")


def finder(*procs, user="someone"):
    return p.PsutilProcesses(FakePsutil(list(procs)), user=user)


def test_wallpaper64_of_this_user_is_preferred():
    found = finder(
        Proc(1, "explorer.exe", "PC\\someone", "C:\\Windows\\explorer.exe"),
        Proc(2, "wallpaper32.exe", "PC\\someone", "C:\\WE\\wallpaper32.exe"),
        Proc(3, "Wallpaper64.exe", "PC\\Someone", "C:\\WE\\wallpaper64.exe"),
    ).find_engine()
    assert found == EngineProcess(3, "C:\\WE\\wallpaper64.exe", 1000.0)


def test_32_bit_is_used_alone():
    assert finder(Proc(2, "wallpaper32.exe", "someone", "C:\\WE\\wallpaper32.exe")).find_engine().pid == 2


def test_other_users_service_and_unreadable_processes_do_not_count():
    assert (
        finder(
            Proc(1, "wallpaper64.exe", "NT AUTHORITY\\SYSTEM", "C:\\WE\\wallpaper64.exe"),
            Proc(2, "wallpaper64.exe", None, None),
            Proc(3, "wallpaper64.exe", "PC\\someone", ""),
            Proc(4, "wallpaperservice32.exe", "PC\\someone", "C:\\WE\\wallpaperservice32.exe"),
            Proc(5, None, "PC\\someone", "C:\\x.exe"),
        ).find_engine()
        is None
    )


def test_still_running_means_the_same_process():
    proc = Proc(3, "wallpaper64.exe", "someone", "C:\\WE\\wallpaper64.exe")
    f = finder(proc)
    found = f.find_engine()
    assert f.still_running(found)
    proc.created = 2000.0  # the pid was reused by another process
    assert not f.still_running(found)
    proc.created, proc.alive = 1000.0, False
    assert not f.still_running(found)
    proc.broken = True
    assert not f.still_running(found)
    assert not f.still_running(EngineProcess(99, "x", 1.0))  # no such process


def test_a_restarted_wallpaper_engine_that_reuses_the_pid_is_found():
    """psutil 7 caches the Process objects of process_iter and never checks a reused pid: the cache is cleared."""
    old = Proc(7, "wallpaper64.exe", "someone", "C:\\WE\\wallpaper64.exe", created=1000.0)
    fake = FakePsutil([old])
    f = p.PsutilProcesses(fake, user="someone")
    assert f.find_engine().create_time == 1000.0
    new = Proc(7, "wallpaper64.exe", "someone", "C:\\WE\\wallpaper64.exe", created=2000.0)
    fake.procs = [new]  # Wallpaper Engine restarted with the same pid
    found = f.find_engine()
    assert found.create_time == 2000.0 and f.still_running(found)


def test_executable_of_a_process():
    f = finder(Proc(7, "x.exe", "someone", "C:\\WE\\bin\\helper.exe"), Proc(8, "y.exe", "someone", "", broken=True))
    assert f.executable(7) == "C:\\WE\\bin\\helper.exe"
    assert f.executable(8) is None and f.executable(99) is None


def test_same_user():
    assert p.same_user("PC\\Someone", "someone") and p.same_user("someone", "SOMEONE")
    assert not p.same_user("PC\\other", "someone") and not p.same_user(None, "someone") and not p.same_user("x", "")


def test_the_real_psutil_module_is_used_by_default():
    import psutil

    assert p.PsutilProcesses(user="x")._psutil is psutil  # the real process list is never read in tests
