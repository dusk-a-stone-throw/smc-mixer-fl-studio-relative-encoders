# (MIDI channel 1–16, CC 0–127): (left value, right value).
# Match the hardware profile. Give every CW encoder its own channel/CC pair.
ENCODERS = {(1, cc): (63, 65) for cc in range(102, 110)}

# FL Studio's increment resolution. Lower values give finer steps.
STEP_RESOLUTION = 1 / 127

LOG_RAW_CC = False
LOG_STEPS = False
