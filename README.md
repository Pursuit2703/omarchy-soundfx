# omar.soundfx

An Omarchy bar widget that toggles virtual 7.1 surround on headphones, Razer Surround
style. An orb in the panel switches it on and off. Right-click the bar icon to toggle without opening the panel.

Controls in the panel:

- **Bass**: Soft / Normal / Deep (0 / +5 / +10 dB below 100 Hz).
- **Room**: Off, Room, Hall or Church. Adds a soft, dark reverb (synthetic impulse responses in `rooms/`,
  made by `tools/make-rooms.py`) so the sound sits in a space instead of inside your head.
- **Rear**: Off / Behind / Spread. Behind (gentle) and Spread (strong) split a sound that is right behind you into rear-left and
  rear-right: the part shared by both rear channels is partly cancelled and fed to the side channels.

## How it works

- `BarWidget.qml` is the UI. It only asks for on/off and reads
  `~/.local/state/soundfx/status.json`.
- `bin/soundfx` is a CLI and daemon (`soundfx.service`, a systemd user unit). It watches
  PipeWire and keeps every app stream on the right sink, so new apps and browser tabs
  follow the toggle.
- `pipewire/virtual-surround-razer.conf` is a PipeWire filter chain: 8 channels through an
  HRIR convolver to stereo, plus live-adjustable room reverb, rear spread and low-shelf bass stages. It adds a second
  sink named "Razer Surround 7.1" and does not change your default sink.

## Requirements

`python3`, PipeWire with `pipewire-pulse`, `pactl`, `pw-dump`, `pw-cli`, systemd user
services, and a `filter-chain.service` user unit (shipped with PipeWire).

**HRIR file.** `hrir/razer.wav` is a Razer Surround HRIR from the
[HeSuVi](https://sourceforge.net/projects/hesuvi/) set. The installer copies it to
`~/.config/pipewire/hrir/razer.wav` unless a file is already there. Use your own by
putting it at that path or setting `SOUNDFX_HRIR`.

## Install

```bash
omarchy plugin add https://github.com/Pursuit2703/omarchy-soundfx.git --enable
```

On first load the widget runs `install.sh`, which does the following, and nothing else:

- copies `bin/soundfx` to `~/.local/bin/soundfx`
- copies `soundfx.service` to `~/.config/systemd/user/` and enables it
- writes the filter chain to `~/.config/pipewire/filter-chain.conf.d/` (with your HRIR path)
- enables and restarts `filter-chain.service` (PipeWire itself is not restarted)

It runs as your user, with no sudo and no sandbox. Read `install.sh` before enabling. If setup
fails, the reason is in `~/.local/state/soundfx/install.log`.

## Uninstall

```bash
./uninstall.sh
omarchy plugin remove omar.soundfx
```

## Control from a keybind

`omarchy-shell omar.soundfx on|off|toggle|open|close`, or `soundfx toggle|on|off|bass 0|1|2|room 0|1|2|3|wide on|off|toggle|status`.

## Licence

MIT for the code. `hrir/razer.wav` is third-party data from the HeSuVi set and is not covered by it.
