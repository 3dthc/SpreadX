# Testing SpreadX

## Offline (Ubuntu, before the device)

From `~/SpreadX`, with the toolchain checked out next to it in `~/mpc-vst-plugins`:

```bash
MV=~/mpc-vst-plugins
# wrapper host test (two instances, stepping, presets, save/restore, threads) -- must print PASSED
$MV/tools/test_port.sh vst/vst.json
$MV/tools/test_port.sh vst/vst.json aarch64

# DSP: dry at Mix 0, exact Channel Delay, width from Intensity, automation stability, pitch cap -- must end "ALL PASSED"
g++ -std=c++17 -O2 -Wall -Wextra -fsanitize=address,undefined tests/dsp_test.cpp -o /tmp/spreadx_dsp && /tmp/spreadx_dsp
```

Results on 2026-12-11 (offline, x86 and arm64 container): host test PASSED on both (16 presets named, picked and applied;
chunk round trip; 3000 screen-side sets while rendering), DSP test 5/5.

## CPU (on the device)

`$MV/tools/bench.sh vst/build/spreadx.so <ip>` on an MPC Live II (2026-12-11): worst p99 2.4 %, worst block 3.5 % of the
2902 us block -> PASS.

## On the MPC (numbered so results can be reported back)

| # | Do | Expect |
|---|----|--------|
| 1 | Insert SpreadX on an audio track with a vocal | Listed under External VST Plugins; one page; header reads SPREADX |
| 2 | Turn each knob | Arc and pointer follow; values read e.g. "0.501 Hz", "50 %", "80 sam", "50 %" |
| 3 | Mix to 0 % | Dry vocal, no change |
| 4 | Intensity up, Channel Delay up, Mix 50 % | The vocal widens; no clicks while turning |
| 5 | Tap the power button | Bypass: icon dims, dry sound, no click; tap again to return |
| 6 | PRESET menu | 16 presets, Default first; picking one moves the knobs |
| 7 | Q-Links | Rate, Intensity, Channel Delay, Mix and Bypass on the first knobs |
| 8 | Save the project, reload it | Settings come back |

Tested 2026-12-11 on an MPC Live II, MPC OS 3.10.1, with the 1.0.0 release zip: steps 1 and 6 (listed, loads, presets work).

Tested 2026-12-14 on an MPC Live II, MPC OS 3.10.1, with the 1.0.1 release zip: loads, presets change the knobs, and settings come back after a project save and reload. The plugin folder was copied into `VST2 Plugins` by hand. The final 1.0.1 zip was repackaged afterwards with the same `spreadx.so` (byte for byte).

`install.sh` from the published 1.0.1 zip, same device and day, as a fresh install without options: it chose `/sdcard/VST2 Plugins`, all 13 files match the zip, and SpreadX opens on a track. An earlier run chose `/media/az01-internal/VST2 Plugins`, because an empty folder with that name was on the settings drive; SpreadX could not be added to a track from there. If that happens, remove that folder if it is empty, or run `install.sh -t "/sdcard/VST2 Plugins"`.
