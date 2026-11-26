from random import randrange
import board
import digitalio
import time
import busio
import displayio
from fourwire import FourWire
from adafruit_st7789 import ST7789
import adafruit_imageload
import adafruit_lis3dh

# ---| User Config |---------------
BACKGROUND = "/xmasgus.bmp"  # 0x191970 specify color or background BMP file
NUM_FLAKES = 50                    # total number of snowflakes
SNOW_COLOR = 0xFFFFFF              # snow color
SHAKE_THRESHOLD = 27               # shake sensitivity, lower=more sensitive
WIND = -1                          # baseline drift when held level
TILT_STRENGTH = 0.7                # horizontal drift per m/s² of tilt
TILT_DIRECTION = 1                 # change to -1 to reverse tilt response
TILT_SMOOTHING = 0.12              # smaller values smooth movement more
MAX_TILT_DRIFT = 4.0
WIND_RESPONSE = (1.0, 1.4, 1.8)  # larger sprites drift faster
SNOW_SPREAD = 8                    # pixels to either side of a landing
SNOW_BUILD = 2                     # maximum pixels added per column per landing
SNOW_RESET_PERCENT = 20            # reset when this much of the screen is covered
# ---| User Config |---------------

SCENES = ("/xmasgus.bmp", "/xmaslucky.bmp", "/lucky-santa.bmp", "/cats-together.bmp", "/lucky-lights.bmp", "/gus-tree.bmp")
scene_index = 0
button = digitalio.DigitalInOut(board.BUTTON_A)
button.switch_to_input(pull=digitalio.Pull.DOWN)
button_was_pressed = False
last_button_change = time.monotonic()

# Accelerometer setup
accelo_i2c = busio.I2C(board.ACCELEROMETER_SCL, board.ACCELEROMETER_SDA)
accelo = adafruit_lis3dh.LIS3DH_I2C(accelo_i2c, address=0x19)

# Display setup
WIDTH = 240
HEIGHT = 240
displayio.release_displays()

spi = busio.SPI(board.SCL, MOSI=board.SDA)
tft_cs = board.RX
tft_dc = board.TX
tft_backlight = board.A3

display_bus = FourWire(spi, command=tft_dc, chip_select=tft_cs)

display = ST7789(display_bus, width=WIDTH, height=HEIGHT, rowstart=80,
                 backlight_pin=tft_backlight, rotation=180)

# Load background image
try:
    bg_bitmap, bg_palette = adafruit_imageload.load(BACKGROUND,
                                                    bitmap=displayio.Bitmap,
                                                    palette=displayio.Palette)
# Or just use solid color
except (OSError, TypeError):
    BACKGROUND = BACKGROUND if isinstance(BACKGROUND, int) else 0x000000
    bg_bitmap = displayio.Bitmap(WIDTH, HEIGHT, 256)
    bg_palette = displayio.Palette(256)
    bg_palette[0] = BACKGROUND
background = displayio.TileGrid(bg_bitmap, pixel_shader=bg_palette)

# Shared palette for snow bitmaps
palette = displayio.Palette(2)
palette[0] = 0xADAF00    # transparent color
palette[1] = SNOW_COLOR  # snow color
palette.make_transparent(0)

# Snowflake setup
FLAKES = (
    0, 0, 0, 0,    0, 0, 0, 0,    1, 0, 1, 1,
    0, 0, 0, 0,    1, 0, 1, 0,    1, 0, 1, 0,
    0, 1, 1, 0,    0, 1, 0, 0,    0, 1, 0, 1,
    0, 1, 1, 0,    1, 0, 1, 0,    1, 1, 0, 1,
)
flake_sheet = displayio.Bitmap(12, 4, len(palette))
for i, value in enumerate(FLAKES):
    flake_sheet[i] = value
flake_pos  = [0.0] * NUM_FLAKES
flake_x = [0.0] * NUM_FLAKES
filtered_tilt = 0.0
flakes = displayio.Group()
for _ in range(NUM_FLAKES):
    flakes.append(displayio.TileGrid(flake_sheet, pixel_shader=palette,
                                     width=1,
                                     height=1,
                                     tile_width=4,
                                     tile_height=4))

# Snowfield setup
snow_depth = [HEIGHT] * WIDTH
snow_bmp = displayio.Bitmap(WIDTH, HEIGHT, len(palette))
snow = displayio.TileGrid(snow_bmp, pixel_shader=palette)

# Add everything to display
splash = displayio.Group()
splash.append(background)
splash.append(flakes)
splash.append(snow)
display.root_group = splash

def reuse_background_bitmap(width, height, colors):
    if width != WIDTH or height != HEIGHT or colors > 256:
        raise ValueError("Scene must be a 240x240 indexed bitmap")
    return bg_bitmap


def reuse_background_palette(colors):
    if colors > 256:
        raise ValueError("Scene palette has too many colors")
    return bg_palette


def advance_scene():
    global scene_index
    scene_index = (scene_index + 1) % len(SCENES)
    display.auto_refresh = False
    try:
        # Reuse the 240x240 bitmap and palette to avoid exhausting memory.
        adafruit_imageload.load(
            SCENES[scene_index], bitmap=reuse_background_bitmap,
            palette=reuse_background_palette)
    except (OSError, TypeError):
        print("Could not load scene:", SCENES[scene_index])
    finally:
        display.auto_refresh = True


def clear_the_snow():
    # pylint: disable=global-statement, redefined-outer-name
    global flakes, flake_pos, flake_x, snow_depth
    display.auto_refresh = False
    for i, flake in enumerate(flakes):
        # Select sprites 0, 1, and 2 with 70%, 20%, and 10% probability.
        choice = randrange(100)
        flake[0] = 0 if choice < 70 else 1 if choice < 90 else 2
        # set to a random x location
        flake.x = randrange(0, WIDTH)
        flake_x[i] = float(flake.x)
    # set random y locations, off screen to start
    flake_pos  = [-1.0*randrange(0, HEIGHT) for _ in range(NUM_FLAKES)]
    # reset snow level
    snow_depth = [HEIGHT] * WIDTH
    # and snow bitmap
    for i in range(WIDTH*HEIGHT):
        snow_bmp[i] = 0
    display.auto_refresh = True

def add_snow(index):
    # Fill low spots across a wide area, instead of building steep peaks.
    start = max(0, index - SNOW_SPREAD)
    end = min(WIDTH, index + SNOW_SPREAD + 1)
    lowest = max(snow_depth[start:end])
    target = max(0, lowest - SNOW_BUILD)
    for x in range(start, end):
        while snow_depth[x] > target:
            snow_depth[x] -= 1
            snow_bmp[x, snow_depth[x]] = 1


while True:
    clear_the_snow()
    # Reset after the snowbank covers the configured fraction of the display.
    while sum(HEIGHT - depth for depth in snow_depth) < WIDTH * HEIGHT * SNOW_RESET_PERCENT // 100:
        # Switch once per button press, with a short debounce interval.
        pressed = button.value
        now = time.monotonic()
        if pressed != button_was_pressed and now - last_button_change >= 0.05:
            button_was_pressed = pressed
            last_button_change = now
            if pressed:
                advance_scene()
        # check for shake
        if accelo.shake(SHAKE_THRESHOLD, 5, 0):
            break
        # Smooth the horizontal acceleration so small movements do not jitter.
        tilt_x = accelo.acceleration[0]
        filtered_tilt += (tilt_x - filtered_tilt) * TILT_SMOOTHING
        tilt_drift = max(-MAX_TILT_DRIFT, min(MAX_TILT_DRIFT,
                         TILT_DIRECTION * filtered_tilt * TILT_STRENGTH))
        # update snowflakes
        for i, flake in enumerate(flakes):
            # speed based on sprite index
            flake_pos[i] += 1 - flake[0] / 3
            flake_x[i] = (flake_x[i] + (WIND + tilt_drift) * WIND_RESPONSE[flake[0]]) % WIDTH
            flake.x = int(flake_x[i])
            # check if snowflake has hit the ground
            if int(flake_pos[i]) >= snow_depth[flake.x]:
                # add snow where it fell
                add_snow(flake.x)
                # reset flake to top
                flake_pos[i] = 0
                # at a new x location
                flake.x = randrange(0, WIDTH)
                flake_x[i] = float(flake.x)
            flake.y = int(flake_pos[i])
        display.refresh()
    # Both a shake and the accumulation threshold end the inner loop.
    advance_scene()
