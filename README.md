# Instinct Digital

A digital Garmin Connect IQ watch face for the Instinct 3 AMOLED (50mm and 45mm).

<p align="center">
  <img src="docs/screenshot.jpg" alt="Instinct Digital in the Connect IQ simulator on an Instinct 3 AMOLED 50mm: partly cloudy icon, 14c, 10:52, mon 7 dec, steps and battery at 78" width="340">
</p>

Shows the weather (°C), 24-hour time, date, steps and battery. Steps and battery also appear as arcs on the left and right edges. The battery arc and number turn red at 25% or lower. When the wrist is down (always-on mode), only a dim time and date are shown, shifted slightly each minute to protect the AMOLED screen.

Text uses our own lettering in the style of 1980s CNC-engraved camera markings: straight lines, rounded corners and one round-ended stroke width. Each glyph is a stroke path in `tools/stroke_font.py`, and all text is lowercase. The face used [F5.6](https://github.com/ssagano/F5.6) by Sora Sagano before; it's still in `third_party/f5.6/` but no longer used.

## Build

Needs the Connect IQ SDK (via the SDK Manager), the Instinct 3 AMOLED device profiles, Java 17 or newer, and a developer key at `~/.garmin/developer_key.der`.

```powershell
$sdk = (Get-Content "$env:APPDATA\Garmin\ConnectIQ\current-sdk.cfg").Trim()
& "$sdk\bin\monkeyc.bat" -f monkey.jungle -o bin\InstinctDigital.prg -d instinct3amoled50mm -y "$env:USERPROFILE\.garmin\developer_key.der" -l 2 -w
```

Run in the simulator: start `simulator.exe` from the SDK's `bin` folder, then run `monkeydo.bat bin\InstinctDigital.prg instinct3amoled50mm`.

## Fonts and icons

The bitmap fonts in `resources/fonts/` are generated from the stroke paths in `tools/stroke_font.py`, and the weather icons in `resources/drawables/weather/` are drawn by a script. After changing either generator, run:

```powershell
python tools/make_fonts.py
python tools/make_icons.py
```

This needs Pillow (`pip install pillow`). The lettering has digits, lowercase a–z and `: . -` only. `docs/stroke-font-specimen.png` shows the full set.

## Install on the watch

Connect the watch over USB, copy `bin\InstinctDigital.prg` into `GARMIN\APPS`, unplug, and choose **Instinct Digital** as your watch face.
