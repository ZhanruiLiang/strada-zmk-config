# Strada rev1 ZMK configuration

Custom BLE split shield for a SuperMini nRF52840 (nice!nano v2-compatible), left central and right peripheral. The two halves are assumed to use the same reversible PCB wiring.

The two exported files describe 68 switches (34 per half), two layers, and the original physical coordinates. Their matrix uses five rows and seven columns per half. The combined transform is 10 rows by 7 columns; the right overlay adds five rows. Physical geometry and base-layer key assignments are preserved.

## Quick start

[Quick-start manual (PDF)](docs/Strada-Quick-Start.pdf) - Bluetooth pairing, shortcuts, and both key layouts in a one-page US Letter, black-and-white printable guide.

Regenerate the PDF after keymap changes with `python scripts/render_manual.py` (requires ReportLab).

## Key layout

### Base layer

![Strada base layer with physical key positions](docs/keymap-base.svg)

Blue keys have tap/hold or layer-switch behavior. Tap either Shift for a parenthesis, or hold it for Shift. Hold Esc or the right Fn key to access the Fn layer.

### Fn layer

![Strada Fn layer with function keys, Bluetooth profiles and bootloader shortcuts](docs/keymap-fn.svg)

Gray keys inherit their Base layer binding. Blue keys select or clear Bluetooth profiles, orange keys enter the bootloader, and purple unlocks ZMK Studio. BT 1–5 correspond to ZMK profiles 0–4.

Regenerate these diagrams after editing the keymap or physical layout using `python scripts/render_keymap.py`.

## GPIO assignments

The reversible PCB uses the same five row and seven column connections on each half. The table below shows the **effective ZMK scan indices**, after applying the half-specific overlays. GPIO names refer to the nRF52840 ports, not Pro Micro header pin numbers.

| ZMK scan index | Left (central) | Right (peripheral) |
| --- | --- | --- |
| ROW0 | P0.02 | P0.02 |
| ROW1 | P1.15 | P1.15 |
| ROW2 | P1.13 | P1.13 |
| ROW3 | P1.11 | P1.11 |
| ROW4 | P0.10 | P0.10 |
| COL0 | P1.04 | P1.04 |
| COL1 | P0.11 | P0.11 |
| COL2 | P1.00 | P1.00 |
| COL3 | P0.24 | P0.24 |
| COL4 | P0.22 | P0.22 |
| COL5 | P0.20 | P0.20 |
| COL6 | P0.17 | P0.17 |

- Rows: active high with internal pull-downs on both halves.
- Columns: active high; both halves use the same reversed order of the seven column GPIOs relative to the exported matrix. This changes the firmware scan indices, not the physical wiring.
- Diode direction: `col2row` (cathodes toward rows).
- The right matrix transform adds a row offset of 5, so its local rows 0–4 become combined rows 5–9.

GPIO configuration files:

- [`strada_rev1.dtsi`](boards/shields/strada_rev1/strada_rev1.dtsi): shared row and corrected column GPIOs for both halves.
- [`strada_rev1_left.overlay`](boards/shields/strada_rev1/strada_rev1_left.overlay): includes the shared matrix configuration.
- [`strada_rev1_right.overlay`](boards/shields/strada_rev1/strada_rev1_right.overlay): right-side row offset.

The shared pin assignments were derived from the Strada KiCad schematic (SuperMini U2). Verify the PCB wiring against the schematic before flashing.

## Build with GitHub Actions

Push this repository to GitHub with Actions enabled. The workflow in [`.github/workflows/build.yml`](.github/workflows/build.yml) calls ZMK's reusable build workflow on push, pull request, or manual dispatch. The root [`build.yaml`](build.yaml) builds both Strada rev1 halves for `nice_nano//zmk`, with ZMK Studio and its USB RPC snippet enabled only on the left central half.

1. Open the repository's Actions tab and select **Build ZMK firmware**.
2. Select a completed run and download the `firmware` artifact.
3. Extract `strada_rev1_left.uf2` and `strada_rev1_right.uf2` and flash the corresponding halves.

The reusable workflow recognizes `zephyr/module.yml` and automatically supplies this repository as an extra ZMK module, so the custom shields under `boards/shields/` do not need to be copied into the ZMK source tree. The workflow and `config/west.yml` currently track ZMK `main`; pin both to a tested revision if reproducible builds are needed.

## Build locally

Use a current ZMK west workspace with Zephyr dependencies and SDK installed. If you already ran `west update` successfully, reuse that workspace. From its root, run in Bash (e.g. dev container):

```sh
CONFIG=/absolute/path/to/strada-zmk-config
west build -p always -s zmk/app -d build/strada-left -b nice_nano//zmk -S studio-rpc-usb-uart -- -DSHIELD=strada_rev1_left -DCONFIG_ZMK_STUDIO=y -DZMK_CONFIG="$CONFIG/config" -DZMK_EXTRA_MODULES="$CONFIG"
west build -p always -s zmk/app -d build/strada-right -b nice_nano//zmk -- -DSHIELD=strada_rev1_right -DZMK_CONFIG="$CONFIG/config" -DZMK_EXTRA_MODULES="$CONFIG"
```

If starting fresh, make a separate empty west workspace and copy only this project's `config` directory into it. Run `west init -l config`, `west update`, and `west zephyr-export` from there, then execute the build commands above with `CONFIG` pointing to this module's actual location. Do not initialize west in the shield module itself: its `zephyr/module.yml` directory would collide with the Zephyr checkout.

The UF2 outputs are `build/strada-left/zephyr/zmk.uf2` and `build/strada-right/zephyr/zmk.uf2`. Flash each half with its respective UF2. Only the central advertises to the host. This uses ZMK main (Zephyr 4.1-style board name); pin a known-good revision after a successful build for reproducibility.

Edit `boards/shields/strada_rev1/strada_rev1.keymap` to change bindings. Tap Esc to send Escape, or hold it to activate the Fn layer. Tap Left Shift for `(` or Right Shift for `)`; hold either for its normal Shift modifier. The right thumb Fn key also activates this layer. Fn + Q/W/E/R/T select Bluetooth profiles 0/1/2/3/4 respectively. Fn + Grave or Fn + Left Arrow (bottom-left corner) enters the left bootloader; Fn + End (bottom-right corner) enters the right bootloader. Fn + 7/8/9/0/Minus/Equal send F7/F8/F9/F10/F11/F12 respectively. Fn + P sends Print Screen. Fn + N sends keypad 0. Fn + Left Bracket clears the active Bluetooth profile pairing. The original layout coordinates are used by ZMK Studio.

## ZMK Studio

Studio is enabled on the left (central) side only. Use the left build command above, including the USB RPC snippet. The right build is unchanged.

1. Flash the left UF2 (and the right UF2 if not already running the matching split firmware).
2. Connect the left half by USB and open https://zmk.studio/ in Chrome or Edge, or use the native app for USB/Bluetooth.
3. Hold the right thumb Fn key (R45) and press Esc (L304) to unlock Studio.
4. Edit and save the keymap. The Base and Fn layers are named, and two reserved layers are available for additional mappings.

Studio-saved mappings override the compiled defaults. To apply later edits to the source keymap, rebuild and flash, then choose Restore Stock Settings in Studio. This discards your Studio-saved keymap edits.

No firmware compilation or physical keyboard testing has been performed yet.
