# Contract: Wallpaper Engine Controls -> Windows audio (per-app volume)

The volume knob (US8) reads and changes the volume and mute of Wallpaper Engine's own audio sessions in Windows,
never the system volume or another app's.

## Sources

| Source | What it covers | Checked |
|---|---|---|
| [Core Audio APIs: audio sessions](https://learn.microsoft.com/en-us/windows/win32/coreaudio/audio-sessions) | sessions per process, `IAudioSessionManager2`, `IAudioSessionControl2`, `ISimpleAudioVolume` | upstream (Microsoft documentation) |
| MiraBox-Corsair-Headset-Plugin `adapters/audio/windows_api.py` | the comtypes pattern (static interface definitions, a worker thread) used on a real PC | verified there for the endpoint volume |

## Calls used (`src/wallpaper_controls/adapters/audio/`)

| Name | Direction | Call | Used by | Verified |
|---|---|---|---|---|
| list endpoints | read | `IMMDeviceEnumerator::EnumAudioEndpoints(eRender, ACTIVE)` | finding sessions | upstream |
| list sessions | read | `IMMDevice::Activate(IAudioSessionManager2)`, `GetSessionEnumerator`, `GetCount`, `GetSession` | finding sessions | upstream |
| session process | read | `IAudioSessionControl2::GetProcessId`, then the process's executable path (psutil) | matching Wallpaper Engine | upstream |
| read volume | read | `ISimpleAudioVolume::GetMasterVolume`, `GetMute` | the knob's picture | upstream |
| set volume | write | `ISimpleAudioVolume::SetMasterVolume(level / 100, NULL)` | knob turn | upstream |
| set mute | write | `ISimpleAudioVolume::SetMute(bool, NULL)` | knob press | upstream |

A session belongs to Wallpaper Engine when its process's executable lies inside Wallpaper Engine's folder. A
change goes to every such session; the first one's volume is shown.

## Safety rules

- Only sessions of processes inside Wallpaper Engine's folder are changed; the system volume and other apps are
  never touched.
- Tests use fake COM objects; the real sessions are listed (read-only) and changed only with the user present.
- Every COM call runs on one worker thread (multithreaded apartment).

## Untested

- Whether Wallpaper Engine has an audio session at all, which process owns it (web wallpapers may play through
  a helper), and whether Wallpaper Engine's own mute shows in it.
