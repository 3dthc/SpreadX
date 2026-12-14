# SpreadX

[![Support me on Ko-fi](https://img.shields.io/badge/Support%20me%20on-Ko--fi-FF5E5B?logo=ko-fi&logoColor=white)](https://ko-fi.com/3dthc)

A simple stereo spreader for layering vocals on Akai MPC OS standalone devices, as a native VST2 audio effect built with
[mpc-vst-plugins](https://github.com/open-mpc/mpc-vst-plugins). Four knobs, one page, nothing else going on.

![SpreadX](docs/spreadx.png)

## What it does
SpreadX widens a vocal by running each side through a short, slowly moving delay. An LFO sweeps the left and right
delays in opposite directions and one side sits a few samples behind the other, so doubles and stacks open up across the
stereo field. Blended with the dry signal, it gives the classic "stereo phasing" width.

- **Rate** (0.25 to 25 Hz): how fast the two sides drift.
- **Intensity** (0 to 100 %): how far they drift. The pitch wobble is capped at about a third of a semitone, so fast
  rates shimmer instead of sounding seasick.
- **Channel Delay** (0 to 250 samples, up to 5.7 ms): how far the right side sits behind the left.
- **Mix** (0 to 100 %): dry to wet.
- **Bypass**: the power button, a 10 ms crossfade.

16 presets in MPC's own PRESET menu: lead vocal (subtle, air, wide), Double Tracker, Backing Stack Wide, Harmony Spread,
Ad-lib Spread, Haas Widener, Chorus Vox, Slow Stereo Phase, Phasing Wide, Fast Shimmer, Vibrato Wobble, Mono-Safe Light
and Wet Only Spread. Zero latency; about 2 % of the audio budget on an MPC Live II.

**Mono:** like any delay-based widener, a high Channel Delay can thin or colour the vocal when the mix is summed to mono.
Keep the lead subtle ("Lead Vocal - Subtle", "Mono-Safe Light") and spread the doubles and stacks.

## Install
Install it from the [Open MPC catalog](https://open-mpc.github.io/) with the Plugin Manager or the installer app, or
download `SpreadX-<version>-mpc-armv7.zip` (Gen1: MPC Live/Live II/One/X/Key 61/Force) or `SpreadX-<version>-mpc-aarch64.zip`
(Gen2: Live III, One G2, Key G2) from [Releases](../../releases). The zip's `INSTALL.md` has the steps. On MPC OS 3.10.1 and
later, the plugin folder goes in `VST2 Plugins` at the root of a drive (turn on Preferences > Enhancements > External
Plugin Support). SpreadX needs MPC OS 3.x. Tested on an MPC Live II.

## On a computer (MPC Desktop, Logic Pro, DAWs)
Each release also has SpreadX for a computer, with the same sound and skin: `SpreadX-<version>-macos-au.zip` (Logic Pro,
GarageBand), `SpreadX-<version>-macos-vst3.zip` and `SpreadX-<version>-windows-vst3.zip` (MPC Desktop and other VST3 hosts).

**macOS:** leave the zip(s) in Downloads, then paste this in Terminal (it installs them and clears the "can't be verified" block):
```
curl -fsSL https://raw.githubusercontent.com/3dthc/mpc-vst-plugins/desktop-vst3-openmpc/tools/install_mac_vst3.sh | bash
```
Restart Logic Pro, or rescan plugins in MPC Desktop.

**Windows (64-bit):** copy the `.vst3` from the zip into `C:\Program Files\Common Files\VST3`, then rescan plugins.

## Build
Needs a checkout of [mpc-vst-plugins](https://github.com/open-mpc/mpc-vst-plugins) next to this one (`~/mpc-vst-plugins`), and Docker.
```bash
~/mpc-vst-plugins/tools/test_port.sh vst/vst.json        # host test, must print PASSED
~/mpc-vst-plugins/tools/build_port.sh vst/vst.json all   # armv7 + aarch64 .so and the skin, in vst/build/
```
The skin art is pre-drawn in `vst/art/`. `tools/skin.sh` redraws it from `tools/make_skin.py` (which also writes
`vst/layout.conf`) and rebuilds. Testing details: [TESTING.md](TESTING.md).

## License
MIT. See [LICENSE](LICENSE). Titillium Web (used in the skin art) is under the SIL Open Font License.
