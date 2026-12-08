**Русский** · [English](README.md)

# M-VAVE SMC-Mixer в FL Studio — относительные энкодеры в CC Mode

Профиль **SMC-Mixer CC Relative Encoders** позволяет привязать восемь ручек SMC-Mixer через **Link to controller**. Каждый щелчок CW-энкодера меняет текущее значение параметра на один шаг. Если между поворотами изменить значение мышью, следующий шаг начнётся с нового положения.

## Установка

1. Скачайте [ZIP с двумя `.py`](install/SMC-Mixer-CC-Relative-Encoders.zip). Для Windows x64 доступен [ZIP с защитой от одновременного ввода мышью и энкодером](install/SMC-Mixer-CC-Relative-Encoders-Win64.zip). На странице архива в GitHub нажмите **Download raw file**.
2. В FL Studio откройте **Options → File settings** и посмотрите **User data folder**. Распакуйте папку `SMC-Mixer CC Relative Encoders` из ZIP в `<User data folder>\Settings\Hardware`. Файл `device_SMCMixerRelative.py` должен лежать непосредственно в папке профиля. При смене сборки предварительно вынесите старую папку из `Settings\Hardware`, чтобы сохранить настройки и исключить загрузку старого `.pyd`.
3. Переведите SMC-Mixer в **CC Mode**. В редакторе SMC-Mixer установите для восьми ручек режим **CW**, значение влево `63` и вправо `65`. Скрипт ожидает MIDI-канал **1** и CC **110–117** по порядку от K1 до K8. Свою карту можно задать в `SMCMixerRelativeSettings.py`.
4. Перезапустите FL Studio. В **Options → MIDI settings** (`F10`) выберите вход SMC-Mixer, включите **Enable** и установите **Controller type → SMC-Mixer CC Relative Encoders (user)**. Сохраните прежний номер **Port**, если он уже назначен, или задайте свободный порт (`0–255`).
5. Для первого прогона добавьте **Fruity Balance**. Щёлкните правой кнопкой по **Volume → Link to controller**, оставьте **Mapping formula → Default**, включите **Auto Detect** и поверните K1. Если потребуется, задайте **Port**, **Chan** и **Ctrl** вручную. Поставьте Volume мышью примерно на четверть, сделайте шаг вправо, затем поставьте примерно на три четверти и сделайте шаг влево. Потом привяжите остальные ручки. Для VST можно подвигать параметр и выбрать **Tools → Last tweaked → Link to controller**.

Для возврата к управлению микшером переключите SMC-Mixer в Mackie Mode и выберите штатный **Mackie Control Universal** в **Controller type**. Профиль выбирается в FL Studio отдельно от режима на SMC-Mixer.

[Установка MIDI-скриптов FL Studio](https://www.image-line.com/fl-studio-learning-content/fl-studio-online-manual/html/midi_scripting.htm#script_files) · [Привязка параметров, включая VST](https://www.image-line.com/fl-studio-learning-content/fl-studio-online-manual/html/automation_linking.htm)

## Своя карта CC и диагностика

В `SMCMixerRelativeSettings.py` ключ `(канал, CC)` использует номера каналов от 1 до 16. Значение `(влево, вправо)` содержит два разных числа от 0 до 127 в порядке вращения. Например, для ручки на канале 2 с CC 21, которая посылает `127` влево и `0` вправо, добавьте `(2, 21): (127, 0)` в `ENCODERS`. Для каждой ручки выделите свою пару канал/CC. Фейдерам и кнопкам на том же канале назначьте другие номера CC.

- `STEP_RESOLUTION` задаёт чувствительность. Уменьшите `1 / 127`, если нужен более мелкий шаг.
- `LOG_RAW_CC = True` печатает входные `ch`, `cc` и `value` в **View → Script output**. Поверните каждую ручку в обе стороны, чтобы снять её карту. `LOG_STEPS = True` показывает найденную привязку, направление и значения до и после шага. После правок перезагрузите MIDI-скрипт или FL Studio.
- При успешной загрузке появится `SMCREL init`. Строка `no link` при включённом `LOG_STEPS` означает, что FL Studio не вернула проектную привязку с формулой Default для этой комбинации порт/канал/CC. Проверьте номер порта и настройки в **Link to controller**.
- В сборке Windows строка `mouse_guard='win32'` подтверждает загрузку модуля для 64-битного CPython 3.12–3.15. Пока основная кнопка мыши нажата, скрипт пропускает шаги уже привязанных энкодеров. Следующий шаг после отпускания применяется сразу. В сборке с двумя `.py` параметр может перескочить после отпускания мыши, если вращать энкодер во время перетаскивания. MIDI Scripting API не передаёт состояние кнопки мыши. Модуль взят без изменений из проекта MiniLab 3. [Исходник модуля и проверенная версия](https://github.com/dusk-a-stone-throw/minilab-3-fl-studio-relative-encoders/tree/547a95b525d5e2a064970b29ac5e9fd062138a85/native)

## Как работает исправление

Штатный MackieCU читает CC 16–23 на MIDI-канале 1 как V-Pot. В его кодировке `63` даёт шаг `+63`, а `65` даёт `−1`. Свободные CC, например 110–117, проходят в обычную обработку FL Studio. При абсолютной привязке значения `63` и `65` попадают примерно в середину диапазона параметра.

Профиль SMC-Mixer сопоставляет два заданных байта с шагами `−1` и `+1`. Он ищет привязку по порту, каналу и CC, читает текущее значение и применяет шаг через MIDI Scripting API. Флаг `REC_UpdateControl` обновляет положение ручки на экране. Непривязанные энкодеры остаются доступны для Auto Detect, а остальные CC и сообщения обрабатывает FL Studio. Этот путь ранее проверили на MiniLab 3 с **Fruity Balance Volume** и **Vital Oscillator 1 Pan**. Работу энкодеров и устранение скачка в Windows-сборке подтвердили на физическом SMC-Mixer. Автоматические тесты используют имитацию API FL Studio. Глобальные привязки и запись автоматизации требуют проверки в FL Studio.

[Реализация MiniLab 3](https://github.com/dusk-a-stone-throw/minilab-3-fl-studio-relative-encoders) · [Справочник MIDI Scripting API](https://www.image-line.com/fl-studio-learning-content/fl-studio-online-manual/html/midi_scripting.htm#controlEvents)

Тесты запускаются командой `python -m unittest discover -s tests -v`.
