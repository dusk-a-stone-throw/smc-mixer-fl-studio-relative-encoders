**English** · [Русский](README.ru.md)

# M-VAVE SMC-Mixer relative encoders in FL Studio

Use all eight SMC-Mixer encoders in **CC Mode** with FL Studio’s **Link to controller**. Each detent adjusts the linked parameter from its current value. If you move the parameter with the mouse between turns, the next detent starts from the new position.

## Install and link

1. Download the [Python-only ZIP](install/SMC-Mixer-CC-Relative-Encoders.zip) or the [Windows x64 ZIP with mouse-drag protection](install/SMC-Mixer-CC-Relative-Encoders-Win64.zip). On the GitHub file page, select **Download raw file**.
2. In FL Studio, find **User data folder** under **Options → File settings**. Extract the entire `SMC-Mixer CC Relative Encoders` folder into `Settings/Hardware` inside that folder. Place `device_SMCMixerRelative.py` directly inside the profile folder. When switching builds, move the previous folder out of `Settings/Hardware` first to preserve your settings and avoid loading a leftover module.
3. Put the SMC-Mixer in **CC Mode**. Set K1–K8 to **CW** on MIDI channel **1**, with CC numbers **110–117** in order. Set the value sent when turning left to **63** and the value sent when turning right to **65**.
4. Restart FL Studio. Under **Options → MIDI settings** (F10), enable the SMC-Mixer input and select **SMC-Mixer CC Relative Encoders (user)** as the controller type. Keep its assigned MIDI port or choose an unused port from 0 to 255.
5. For a quick test, add **Fruity Balance**, right-click **Volume**, and choose **Link to controller**. Keep the **Default** mapping formula, enable **Auto Detect**, and turn K1. You can also enter **Port**, **Chan**, and **Ctrl** manually. Move Volume to about 25% with the mouse and turn the encoder one step right. Then move it to about 75% and turn one step left. For a VST parameter, move it with the mouse and choose **Tools → Last tweaked → Link to controller**.

To return to mixer control, switch the hardware to Mackie Mode and select the factory **Mackie Control Universal** controller type in FL Studio.

[FL Studio MIDI script installation](https://www.image-line.com/fl-studio-learning-content/fl-studio-online-manual/html/midi_scripting.htm#script_files) · [Linking MIDI controls and VST parameters](https://www.image-line.com/fl-studio-learning-content/fl-studio-online-manual/html/automation_linking.htm)

## Custom mappings and diagnostics

Edit `ENCODERS` in `SMCMixerRelativeSettings.py`. Each `(channel, CC)` key maps to two distinct MIDI values in `(left, right)` order. For example, use `(2, 21): (127, 0)` for channel 2, CC 21, with 127 sent left and 0 sent right. Give every encoder its own channel/CC pair and keep faders and buttons off those pairs.

- Reduce `STEP_RESOLUTION` from its default of `1 / 127` for smaller steps.
- Enable `LOG_RAW_CC` to see the MIDI channel, CC number, and value in **View → Script output**. Enable `LOG_STEPS` to see step direction and parameter values before and after each step. Reload the MIDI script or restart FL Studio after editing the settings.
- Look for `SMCREL init` to confirm that the script loaded. If the step log says `no link`, verify the input port, channel, CC, and **Default** mapping in **Link to controller**.

## Mouse-drag protection

With the Python-only build, a parameter can jump when you release the mouse after turning its linked encoder during a drag. In the Windows x64 build, the bundled module discards steps while the primary mouse button is held. The first step after release uses the current value. The startup line shows `mouse_guard='win32'` when the module loads. It supports 64-bit CPython 3.12–3.15 and comes from the MiniLab 3 project. [Windows module source](https://github.com/dusk-a-stone-throw/minilab-3-fl-studio-relative-encoders/tree/547a95b525d5e2a064970b29ac5e9fd062138a85/native)

## How it works

The factory Mackie script decodes CC 16–23 on channel 1 as V-Pot messages. In that format, 63 means a step of +63 and 65 means −1. With an ordinary absolute link, CC values of 63 and 65 both place a parameter near the middle of its range.

This script maps the two configured values to steps of −1 and +1. It looks up the parameter by port, channel, and CC, then applies the step to the current value through FL Studio’s MIDI Scripting API. Unlinked encoders remain available for Auto Detect. Other MIDI messages follow FL Studio’s usual handling. [MiniLab 3 implementation](https://github.com/dusk-a-stone-throw/minilab-3-fl-studio-relative-encoders) · [MIDI Scripting API](https://www.image-line.com/fl-studio-learning-content/fl-studio-online-manual/html/midi_scripting.htm#controlEvents)

Encoder operation and the Windows mouse-drag fix were confirmed on an SMC-Mixer. Global links and automation recording still need testing in FL Studio. Run the tests against a mocked FL Studio API with `python -m unittest discover -s tests -v`.
