# Charybdis · отдельные сборки

Скрипт собирает обе стороны вне исходного репозитория и не копирует UF2 на клавиатуру. Обычная сборка GitHub Actions по-прежнему использует config/charybdis.keymap. В Work файлы work.keymap и work-right.overlay применяются только вместе. В этой версии слой 7 используется для редактирования промпта, поэтому движение трекбола больше не включает его автоматически.

Для повторения нужен checkout проекта 2173a18 с каталогом experiments/charybdis и подготовленный рабочий каталог ZMK. Передай ему первым аргументом корень, где находятся zephyr, zmk, оба внешних драйвера и modules. Второй аргумент выбирает вариант, третий задаёт новый каталог. Запускай из корня проекта с активными Python, CMake, Ninja, dtc и Zephyr SDK в окружении.

```sh
python3 experiments/charybdis/build.py "$ZMK_WORKSPACE" base /private/tmp/Charybdis-Control
python3 experiments/charybdis/build.py "$ZMK_WORKSPACE" A /private/tmp/Charybdis-A
python3 experiments/charybdis/build.py "$ZMK_WORKSPACE" B /private/tmp/Charybdis-B
python3 experiments/charybdis/build.py "$ZMK_WORKSPACE" work /private/tmp/Charybdis-Work
```

| Источник в рабочем каталоге | Репозиторий GitHub | Ревизия |
| --- | --- | --- |
| zmk | petejohanson/zmk | 116e2ea48f6ceb97f9bae5c2fa6b3ccaf12aac1c |
| zephyr | zmkfirmware/zephyr | dacab4875df72109b96cc8977547a0dc04875bcd |
| zmk-pmw3610-driver | badjeff/zmk-pmw3610-driver | 44b4a76b74d293a93cec4ccb7e04cb8d29c10f93 |
| zmk-input-behavior-listener | badjeff/zmk-input-behavior-listener | 80fc27026a28b99b6d3301898bcd894675e4e8a3 |
| modules/lib/nanopb | zmkfirmware/nanopb | 8c60555d6277a0360c876bd85d491fc4fb0cd74a |
| modules/msgs/zmk-studio-messages | zmkfirmware/zmk-studio-messages | 6cb4c283e76209d59c45fbcb218800cd19e9339d |

Версии cmsis, hal_nordic, tinycrypt, segger, zcbor и lvgl взяты из zephyr/west.yml по указанной ревизии без обновления веток. Локальная сборка на macOS arm64 использовала Zephyr SDK 0.16.8, GCC 12.2, CMake 3.31.10, dtc 1.7.2, Ninja 1.13.2 и west 1.5.0. Перед сборкой выбери именно указанный Zephyr, его идентификатор включается в образ. Для проверки базы сравни SHA-256 с Rollback-April.

Патч B относится к исходникам зависимости ZMK. Он проверяет наличие периферийной половины у отключённого соединения и проверяет индекс источника события батареи до записи. Сервисы Bluetooth и обе батареи сохранены. Связанные материалы — [ZMK #3522](https://github.com/zmkfirmware/zmk/issues/3522) и [PR #3594](https://github.com/zmkfirmware/zmk/pull/3594). Патч не включает отдельное изменение повторного поиска GATT-характеристик из этого PR.

## Aim и Work 2

Сохраняются отдельные варианты для точного сравнения с апрельскими файлами. Инструменты и ревизии из таблицы выше остаются прежними. Только для work2 дополнительно нужен чистый каталог [zmkfirmware/zmk v0.3.0](https://github.com/zmkfirmware/zmk/releases/tag/v0.3.0), ревизия edf5c0814fd3ea202e43aad2d68fd32e882a518c. Переменная ZMK_STABLE указывает на его корень. Зависимость zmk-input-behavior-listener в этом варианте исключена. Патч next/zmk-v0.3.0.patch применяется к копии исходников в каталоге результата. Исходный work и диагностика A/B остаются на старой ветке.

```sh
python3 experiments/charybdis/build.py "$ZMK_WORKSPACE" aim /private/tmp/Charybdis-Aim
python3 experiments/charybdis/build.py "$ZMK_WORKSPACE" work2 /private/tmp/Charybdis-Work2 --stable "$ZMK_STABLE"
python3 experiments/charybdis/next/verify.py /private/tmp/Charybdis-Control /private/tmp/Charybdis-Aim /private/tmp/Charybdis-Work2
```

Контрольную пару создай первой командой из раздела выше. Проверка рассчитана на Python с включёнными assert. Она сверяет блоки UF2 с бинарными файлами, раскладки в сгенерированных деревьях устройств, роли и параметры. Слой 7 в Work 2 включает точное движение, 8 отвечает за быстрое перемещение, 9 и 10 разделяют оси прокрутки. Использовать next/work2.keymap только вместе с next/work2.overlay. Порядок дочерних узлов задаёт приоритет обработки. Первая подходящая настройка завершает обработку, поэтому базовый коэффициент не применяется дважды.

## Aim с постоянными кнопками мыши

Для уже установленной пары Aim или исходных апрельских UF2. Вариант aim-click сохраняет 800 CPI и временный слой MOUSE на 500 мс. Позиции 53 и 54 на нём теперь дают ЛКМ и ПКМ, как на BASE. Они больше не дублируют NAV и не переключают фиксацию MOUSE. Штатный NAV справа остаётся на позиции 55.

```sh
python3 experiments/charybdis/build.py "$ZMK_WORKSPACE" aim-click /private/tmp/Charybdis-AimClick
```

По сравнению с Aim заменяется только RIGHT. LEFT совпадает с исходной прошивкой.

## Linear 1600

Для основной раскладки Aim с исправленными кликами и линейным режимом мыши macOS 1.0.

```sh
python3 experiments/charybdis/build.py "$ZMK_WORKSPACE" linear1600 /private/tmp/Charybdis-Linear1600
```

Датчик выдаёт 1600 CPI. Обычный ход не масштабируется программно. Удвоение разрешения относительно Aim 800 увеличивает расстояние хода при том же угле поворота шарика. Скорость вращения не выбирает коэффициент. Обе оси симметричны. Мышиный слой и исправления кликов сохранены.

Режим X использует 1/6 отсчётов вместо 1/3 у Aim 800. В режиме Z перед переводом в колесо применяется 1/2. Когда включены оба, применяется ещё 1/3 по осям колеса. Остатки накапливаются. Для перехода с Aim 800 Click достаточно RIGHT. Откат — Aim-800-Click_RIGHT.uf2.

## Linear 1600 Hold

```sh
python3 experiments/charybdis/build.py "$ZMK_WORKSPACE" linear-hold /private/tmp/Charybdis-LinearHold
```

Эта версия добавляет к linear1600 патч next/precision-hold.patch. Клавиша X (Ч, позиция 38) в течение 500 мс после движения шарика включает слой SNIPER на время удержания. Для старта из покоя на основном слое QWERTY действует hold-tap с порогом 180 мс. Слой включается на время определения удержания. Левый или правый клик (позиции 53 и 54) подтверждает удержание, даже если нажатие короткое. Отпускание возвращает обычную скорость. Короткое одиночное нажатие при наборе текста на основном слое вводит букву. Удержание не повторяет букву автоматически.

При переходе с Linear 1600 меняется только RIGHT. Коэффициенты движения, прокрутка Z, кнопки мыши и профили Bluetooth прежние. Возврат к переключателю X — файл Linear-1600_RIGHT.uf2 из папки Linear-1600.

## Linear 1200 Hold

```sh
python3 experiments/charybdis/build.py "$ZMK_WORKSPACE" linear-hold-1200 /private/tmp/Charybdis-Linear1200Hold
```

Поверх linear-hold применяется next/linear1200.overlay. В режиме без X ход на 25% короче при той же линейной настройке macOS 1.0. Для удержания X коэффициент 2/9 даёт около 267 CPI, прокрутка Z даёт 1200 × 2/3 = 800 отсчётов на дюйм перед преобразованием, X вместе с Z ещё делит прокрутку на 3. Изменения не зависят от скорости движения. Позиции и назначения клавиш прежние. Для перехода с Linear 1600 Hold достаточно правой половины.
