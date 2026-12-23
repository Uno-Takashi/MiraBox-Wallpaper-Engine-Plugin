"""Windows Core Audio sessions through comtypes, with static interface definitions (Windows only).

The interfaces are declared here by hand in their vtable order (IMMDeviceEnumerator, IMMDeviceCollection,
IMMDevice, IAudioSessionManager2, IAudioSessionEnumerator, IAudioSessionControl2, ISimpleAudioVolume; from
Microsoft's audiopolicy.h and mmdeviceapi.h), so nothing is generated from a type library at run time and the
frozen binary needs nothing but comtypes. `adapters/audio/windows.py` holds the logic on top of `sessions()` and
is tested with fake objects; this module is left out of coverage and is exercised only on Windows: by
tests/adapters/audio/test_windows_live.py (read-only, opt-in) and by loading in the frozen binary.

Import this module only from the audio worker thread: importing comtypes initialises COM for the importing thread
(multithreaded apartment, see `sys.coinit_flags`).
"""

from __future__ import annotations

import sys
from ctypes import POINTER, c_float, c_int, c_uint, c_void_p, c_wchar_p
from ctypes.wintypes import BOOL, DWORD

COINIT_MULTITHREADED = 0x0
sys.coinit_flags = COINIT_MULTITHREADED  # read by comtypes when it initialises COM on import

import comtypes  # noqa: E402
from comtypes import CLSCTX_ALL, COMMETHOD, GUID, HRESULT, IUnknown  # noqa: E402

E_RENDER = 0  # EDataFlow eRender
DEVICE_STATE_ACTIVE = 0x1


class ISimpleAudioVolume(IUnknown):
    _iid_ = GUID("{87CE5498-68D6-44E5-9215-6DA47EF883D8}")
    _methods_ = [
        COMMETHOD([], HRESULT, "SetMasterVolume", (["in"], c_float, "fLevel"), (["in"], POINTER(GUID), "ctx")),
        COMMETHOD([], HRESULT, "GetMasterVolume", (["out"], POINTER(c_float), "pfLevel")),
        COMMETHOD([], HRESULT, "SetMute", (["in"], BOOL, "bMute"), (["in"], POINTER(GUID), "ctx")),
        COMMETHOD([], HRESULT, "GetMute", (["out"], POINTER(BOOL), "pbMute")),
    ]


class IAudioSessionControl(IUnknown):
    _iid_ = GUID("{F4B1A599-7266-4319-A8CA-E70ACB11E8CD}")
    _methods_ = [
        COMMETHOD([], HRESULT, "GetState", (["out"], POINTER(c_int), "pRetVal")),
        COMMETHOD([], HRESULT, "GetDisplayName", (["in"], POINTER(c_void_p), "pRetVal")),
        COMMETHOD([], HRESULT, "SetDisplayName", (["in"], c_wchar_p, "Value"), (["in"], POINTER(GUID), "ctx")),
        COMMETHOD([], HRESULT, "GetIconPath", (["in"], POINTER(c_void_p), "pRetVal")),
        COMMETHOD([], HRESULT, "SetIconPath", (["in"], c_wchar_p, "Value"), (["in"], POINTER(GUID), "ctx")),
        COMMETHOD([], HRESULT, "GetGroupingParam", (["out"], POINTER(GUID), "pRetVal")),
        COMMETHOD([], HRESULT, "SetGroupingParam", (["in"], POINTER(GUID), "Override"), (["in"], POINTER(GUID), "ctx")),
        COMMETHOD([], HRESULT, "RegisterAudioSessionNotification", (["in"], c_void_p, "NewNotifications")),
        COMMETHOD([], HRESULT, "UnregisterAudioSessionNotification", (["in"], c_void_p, "NewNotifications")),
    ]


class IAudioSessionControl2(IAudioSessionControl):
    _iid_ = GUID("{BFB7FF88-7239-4FC9-8FA2-07C950BE9C6D}")
    _methods_ = [
        COMMETHOD([], HRESULT, "GetSessionIdentifier", (["in"], POINTER(c_void_p), "pRetVal")),
        COMMETHOD([], HRESULT, "GetSessionInstanceIdentifier", (["in"], POINTER(c_void_p), "pRetVal")),
        COMMETHOD([], HRESULT, "GetProcessId", (["out"], POINTER(DWORD), "pRetVal")),
        COMMETHOD([], HRESULT, "IsSystemSoundsSession"),
        COMMETHOD([], HRESULT, "SetDuckingPreference", (["in"], BOOL, "optOut")),
    ]


class IAudioSessionEnumerator(IUnknown):
    _iid_ = GUID("{E2F5BB11-0570-40CA-ACDD-3AA01277DEE8}")
    _methods_ = [
        COMMETHOD([], HRESULT, "GetCount", (["out"], POINTER(c_int), "SessionCount")),
        COMMETHOD(
            [],
            HRESULT,
            "GetSession",
            (["in"], c_int, "SessionCount"),
            (["out"], POINTER(POINTER(IAudioSessionControl)), "Session"),
        ),  # fmt: skip
    ]


class IAudioSessionManager(IUnknown):
    _iid_ = GUID("{BFA971F1-4D5E-40BB-935E-967039BFBEE4}")
    _methods_ = [
        COMMETHOD(
            [],
            HRESULT,
            "GetAudioSessionControl",
            (["in"], POINTER(GUID), "AudioSessionGuid"),
            (["in"], DWORD, "StreamFlags"),
            (["out"], POINTER(POINTER(IAudioSessionControl)), "SessionControl"),
        ),  # fmt: skip
        COMMETHOD(
            [],
            HRESULT,
            "GetSimpleAudioVolume",
            (["in"], POINTER(GUID), "AudioSessionGuid"),
            (["in"], DWORD, "StreamFlags"),
            (["out"], POINTER(POINTER(ISimpleAudioVolume)), "AudioVolume"),
        ),  # fmt: skip
    ]


class IAudioSessionManager2(IAudioSessionManager):
    _iid_ = GUID("{77AA99A0-1BD6-484F-8BC7-2C654C9A9B6F}")
    _methods_ = [
        COMMETHOD(
            [], HRESULT, "GetSessionEnumerator", (["out"], POINTER(POINTER(IAudioSessionEnumerator)), "SessionEnum")
        ),
        COMMETHOD([], HRESULT, "RegisterSessionNotification", (["in"], c_void_p, "SessionNotification")),
        COMMETHOD([], HRESULT, "UnregisterSessionNotification", (["in"], c_void_p, "SessionNotification")),
        COMMETHOD(
            [],
            HRESULT,
            "RegisterDuckNotification",
            (["in"], c_wchar_p, "sessionID"),
            (["in"], c_void_p, "duckNotification"),
        ),
        COMMETHOD([], HRESULT, "UnregisterDuckNotification", (["in"], c_void_p, "duckNotification")),
    ]


class IMMDevice(IUnknown):
    _iid_ = GUID("{D666063F-1587-4E43-81F1-B948E807363F}")
    _methods_ = [
        COMMETHOD(
            [],
            HRESULT,
            "Activate",
            (["in"], POINTER(GUID), "iid"),
            (["in"], DWORD, "dwClsCtx"),
            (["in"], c_void_p, "pActivationParams"),
            (["out"], POINTER(POINTER(IUnknown)), "ppInterface"),
        ),  # fmt: skip
        COMMETHOD([], HRESULT, "OpenPropertyStore", (["in"], DWORD, "stgmAccess"), (["in"], c_void_p, "ppProperties")),
        COMMETHOD([], HRESULT, "GetId", (["in"], POINTER(c_void_p), "ppstrId")),
        COMMETHOD([], HRESULT, "GetState", (["out"], POINTER(DWORD), "pdwState")),
    ]


class IMMDeviceCollection(IUnknown):
    _iid_ = GUID("{0BD7A1BE-7A1A-44DB-8397-CC5392387B5E}")
    _methods_ = [
        COMMETHOD([], HRESULT, "GetCount", (["out"], POINTER(c_uint), "pcDevices")),
        COMMETHOD([], HRESULT, "Item", (["in"], c_uint, "nDevice"), (["out"], POINTER(POINTER(IMMDevice)), "ppDevice")),
    ]


class IMMDeviceEnumerator(IUnknown):
    _iid_ = GUID("{A95664D2-9614-4F35-A746-DE8DB63617E6}")
    _methods_ = [
        COMMETHOD(
            [],
            HRESULT,
            "EnumAudioEndpoints",
            (["in"], c_uint, "dataFlow"),
            (["in"], DWORD, "dwStateMask"),
            (["out"], POINTER(POINTER(IMMDeviceCollection)), "ppDevices"),
        ),  # fmt: skip
        COMMETHOD(
            [],
            HRESULT,
            "GetDefaultAudioEndpoint",
            (["in"], c_uint, "dataFlow"),
            (["in"], c_uint, "role"),
            (["out"], POINTER(POINTER(IMMDevice)), "ppEndpoint"),
        ),  # fmt: skip
        COMMETHOD(
            [], HRESULT, "GetDevice", (["in"], c_wchar_p, "pwstrId"), (["out"], POINTER(POINTER(IMMDevice)), "ppDevice")
        ),
    ]


CLSID_MMDeviceEnumerator = GUID("{BCDE0395-E52F-467C-8E3D-C4579291692E}")


def initialize_thread() -> None:
    """COM for the calling thread (the audio worker), multithreaded apartment."""
    comtypes.CoInitializeEx(COINIT_MULTITHREADED)


def create_enumerator():
    return comtypes.CoCreateInstance(CLSID_MMDeviceEnumerator, IMMDeviceEnumerator, CLSCTX_ALL)


def sessions(enumerator) -> list[tuple[int, object]]:
    """(process id, ISimpleAudioVolume) of every audio session on every active output."""
    found = []
    collection = enumerator.EnumAudioEndpoints(E_RENDER, DEVICE_STATE_ACTIVE)
    for i in range(collection.GetCount()):
        device = collection.Item(i)
        manager = device.Activate(IAudioSessionManager2._iid_, CLSCTX_ALL, None).QueryInterface(IAudioSessionManager2)
        listing = manager.GetSessionEnumerator()
        for j in range(listing.GetCount()):
            control = listing.GetSession(j)
            pid = int(control.QueryInterface(IAudioSessionControl2).GetProcessId())
            found.append((pid, control.QueryInterface(ISimpleAudioVolume)))
    return found
