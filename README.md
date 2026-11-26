# Christmas Cats

A Circuit Playground Bluefruit and TFT Gizmo snow globe. The preserved 2019 project is in `original/`; the CircuitPython 10 port is in `src/`. The port shows Gus and Lucky behind 50 drifting snowflakes, accumulates snow, and clears it when shaken or when the accumulated snow covers 20% of the screen. Press button A to cycle through the six portraits; the existing snowfall continues. Tilt the board left or right to influence the flakes; shaking clears the snow and advances the portrait; the 20% accumulation threshold also advances it. Tilt sensitivity and direction can be adjusted in `src/code.py`.

## Dependencies

Download the **10.x** Adafruit CircuitPython library bundle from [circuitpython.org/libraries](https://circuitpython.org/libraries). From its `lib` directory, the port needs:

- `adafruit_st7789.mpy`
- `adafruit_lis3dh.mpy`
- `adafruit_bus_device/` (used by the accelerometer driver)
- `adafruit_imageload/` (including its `bmp/` package)

Use the complete folders from the same bundle. `board`, `busio`, `displayio`, `fourwire`, and `busdisplay` are provided by the firmware; do not copy the old compiled libraries from `original/`. Copies from the 2026-11-21 10.x bundle are prepared in `src/lib/`.

## Board installation (after approval)

Back up the existing CIRCUITPY drive first. After approving the board changes, copy `src/code.py`, `src/xmasgus.bmp`, `src/xmaslucky.bmp`, `src/lucky-santa.bmp`, `src/cats-together.bmp`, `src/lucky-lights.bmp`, and `src/gus-tree.bmp` to the root of CIRCUITPY, and copy the contents of `src/lib/` into CIRCUITPY's `lib/` directory. These files may replace files already on the drive; inspect it first. Eject the drive safely and restart the board.

Check that Gus appears right-side up with correct colors, snow falls and accumulates, shaking clears the snow, and the snow resets at approximately 20% screen coverage. If there is an error, capture the serial console traceback. The port retains the original TFT pin assignments, rotation, row offset, and shake threshold. Snow speed, accumulation, and portrait switching have been updated for the new version. A missing image falls back to black as in the original.

## Migration notes

CircuitPython 10 provides `FourWire` in the `fourwire` module. Display content is assigned with `display.root_group`, and `displayio.Group` no longer takes `max_size`. Current ST7789 uses the built-in `busdisplay` module. The original `adafruit_imageload` approach and `LIS3DH_I2C` shake detection are retained to minimize behavioral changes. Button A switches the portrait while keeping the current snowfield. Lucky is a 240 × 240 indexed-color crop of the supplied photograph.
