# name=SMC-Mixer CC Relative Encoders

import channels
import device
import general
import midi

from SMCMixerRelativeSettings import ENCODERS, LOG_RAW_CC, LOG_STEPS, STEP_RESOLUTION


# Skip links with mapping formulas. FL Studio handles those links itself.
SKIP_FORMULA_LINKS = 1
INVALID_EVENT_ID = getattr(midi, 'REC_InvalidID', 0x7FFFFFFF)
REC_CONTROL = getattr(midi, 'REC_Control', 1 | 4 | 32 | 128 | 256 | 512 | 1024)
REC_FLAGS = REC_CONTROL | getattr(midi, 'REC_UpdateControl', 32)

_encode_control_id = getattr(midi, 'EncodeRemoteControlID', None)
_required_api = (
    (device, 'findEventID'), (device, 'getLinkedValue'),
    (channels, 'incEventValue'), (general, 'processRECEvent'),
)
_missing_api = [name for module, name in _required_api
                if not callable(getattr(module, name, None))]

try:
    from _minilab3_mouse import primary_button_down as _primary_button_down
    _mouse_guard_status = 'win32'
except (ImportError, OSError) as error:
    _primary_button_down = None
    _mouse_guard_status = 'unavailable: {}'.format(error)


def OnInit():
    print('SMCREL init input={!r} port={} encoders={} mouse_guard={!r} missing_api={}'.format(
        device.getName(), device.getPortNumber(), ENCODERS, _mouse_guard_status, _missing_api,
    ))


def OnControlChange(event):
    midi_channel = event.status & 0x0F
    channel = midi_channel + 1
    cc = event.data1
    value = event.data2
    if LOG_RAW_CC:
        print('SMCREL raw ch={} cc={} value={}'.format(channel, cc, value))

    directions = ENCODERS.get((channel, cc))
    if directions is None:
        return
    left, right = directions
    if left == right or value not in (left, right):
        return

    port = device.getPortNumber()
    if _missing_api or port < 0:
        return
    if callable(_encode_control_id):
        control_id = _encode_control_id(port, midi_channel, cc)
    else:
        control_id = ((port + 1) << 22) | (midi_channel << 16) | cc

    event_id = device.findEventID(control_id, SKIP_FORMULA_LINKS)
    if event_id in (-1, INVALID_EVENT_ID):
        if LOG_STEPS:
            print('SMCREL no link port={} ch={} cc={}'.format(port, channel, cc))
        return  # Keep Link to controller's Auto Detect available.

    current = device.getLinkedValue(event_id)
    if not 0 <= current <= 1:
        if LOG_STEPS:
            print('SMCREL unavailable ch={} cc={} event_id={}'.format(channel, cc, event_id))
        return

    event.handled = True
    if _primary_button_down is not None and _primary_button_down():
        if LOG_STEPS:
            print('SMCREL ch={} cc={} skipped=mouse-held'.format(channel, cc))
        return

    delta = -1 if value == left else 1
    at_limit = (current == 0 and delta < 0) or (current == 1 and delta > 0)
    if not at_limit:
        new_value = channels.incEventValue(event_id, delta, STEP_RESOLUTION)
        general.processRECEvent(event_id, new_value, REC_FLAGS)

    if LOG_STEPS:
        after = current if at_limit else device.getLinkedValue(event_id)
        print('SMCREL step ch={} cc={} event_id={} delta={:+d} before={:.6f} after={:.6f} limit={}'.format(
            channel, cc, event_id, delta, current, after, at_limit,
        ))
