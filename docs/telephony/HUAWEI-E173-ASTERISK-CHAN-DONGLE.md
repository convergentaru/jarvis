# Asterisk + Huawei E173: входящие голосовые вызовы через chan_dongle

Практическая инструкция по настройке USB GSM-модема в Asterisk, диагностике входящих вызовов и поиску правильных последовательных портов.

> **Проверенный результат:** 10 декабря 2026 года на Ubuntu 26.04.1 LTS входящий вызов на Huawei E173 был принят Asterisk, после чего абонент услышал **Hello World**. В статистике драйвера зафиксированы **Incoming calls: 1**, **Answered incoming calls: 1**, **Fails to PBX run: 0**, а счётчики чтения и записи аудио увеличились.

## 1. Что было установлено и что в итоге заработало

Проверенная связка:

| Компонент | Проверенная конфигурация |
|---|---|
| ОС | Ubuntu 26.04.1 LTS |
| PBX | Asterisk |
| GSM-драйвер | chan_dongle v1.1, Revision 43gh=47cg |
| Модем | Huawei E173 |
| Прошивка модема | 11.126.85.00.209 |
| Голос | Voice: Yes |
| Регистрация SIM | зарегистрирована в роуминге |
| Порт управления и событий | USB interface 00 |
| Порт аудио | USB interface 03 |

**Важное замечание:** соответствие **if00 → data** и **if03 → audio** относится к проверенному экземпляру E173 и его прошивке. Это не универсальная таблица портов Huawei. На другом модеме, ревизии или компьютере назначение интерфейсов может отличаться. Порты нужно определять экспериментально.

В Linux для этого модема обнаружились устройства:

| Последовательное устройство | USB-интерфейс | Роль в нашей настройке |
|---|---:|---|
| /dev/ttyUSB0 | 00 | **data** — AT-команды и события вызова |
| /dev/ttyUSB1 | 03 | **audio** — голосовой тракт |
| /dev/ttyUSB2 | 04 | не использовали для входящих событий |

Итоговые постоянные имена устройств:

~~~text
/dev/serial/by-id/usb-HUAWEI_Technology_HUAWEI_Mobile-if00-port0
/dev/serial/by-id/usb-HUAWEI_Technology_HUAWEI_Mobile-if03-port0
~~~

В конфигурации Asterisk:

- audio указывает на if03;
- data указывает на if00.

## 2. Как устроена связка

~~~text
Входящий звонок на SIM
        |
        v
   Huawei E173
        |
        +-- data port
        |     AT-команды
        |     RING
        |     +CLIP
        |     CLCC
        |          |
        |          v
        |      chan_dongle
        |          |
        |          v
        |       Asterisk
        |          |
        |          v
        |       dialplan
        |       Answer()
        |       Playback()
        |
        +-- audio port
              GSM voice audio
                    |
                    v
               chan_dongle
                    |
                    v
             голосовой канал Asterisk
~~~

Здесь принципиально разделять два назначения:

- **Data port** — канал управления модемом. Именно по нему драйвер должен получать RING и другие уведомления о звонке.
- **Audio port** — канал передачи звука. Правильный data port сам по себе ещё не гарантирует, что голос будет слышен.

Если Asterisk зарегистрировал модем, но не видит RING, сначала проверяйте data port и формат уведомлений. Не меняйте audio port наугад.

## 3. Подготовка модема и системы

### 3.1. Проверить поддержку голоса

Не каждый USB-модем и не каждая прошивка поддерживают голосовые вызовы. До настройки dialplan нужно убедиться, что конкретная модель и firmware способны работать как голосовой GSM-терминал.

Для нашей связки Asterisk показал:

~~~text
Manufacturer: huawei
Model: E173
Firmware: 11.126.85.00.209
Voice: Yes
~~~

Если драйвер показывает Voice: No, одним изменением dialplan голосовую поддержку не добавить.

### 3.2. Проверить SIM

Перед подключением:

1. Убедиться, что SIM активна и зарегистрирована в сети.
2. Для первоначальной настройки лучше отключить PIN-код SIM через телефон.
3. Убедиться, что тариф и оператор разрешают голосовые вызовы.
4. Проверить, что модем действительно зарегистрирован в сети, а не только обнаружен USB.

### 3.3. Проверить Asterisk и chan_dongle

~~~bash
sudo systemctl status asterisk --no-pager
sudo asterisk -C /etc/asterisk/asterisk.conf -rx "module show like dongle"
~~~

В выводе должен быть загруженный chan_dongle.so.

Если драйвер уже загружен, не нужно повторно собирать и устанавливать его. Если модуль отсутствует, используйте совместимую с установленной версией Asterisk сборку.

### 3.4. Если chan_dongle ещё не установлен

Исходный проект драйвера: [wdoekes/asterisk-chan-dongle](https://github.com/wdoekes/asterisk-chan-dongle).

Примерный путь сборки для Ubuntu/Debian:

~~~bash
sudo apt update
sudo apt install -y build-essential git autoconf automake libtool libsqlite3-dev asterisk-dev

git clone https://github.com/wdoekes/asterisk-chan-dongle.git
cd asterisk-chan-dongle

./bootstrap
ASTERISK_VERSION=$(asterisk -V | sed 's/^Asterisk //')
./configure --with-astversion="$ASTERISK_VERSION"
make -j"$(nproc)"
sudo make install
~~~

Перед сборкой проверьте документацию upstream-проекта и доступность development headers именно для вашей версии Asterisk. Не устанавливайте случайный готовый chan_dongle.so от другой версии Asterisk: бинарный модуль должен соответствовать ABI установленной PBX.

После установки:

~~~bash
sudo asterisk -C /etc/asterisk/asterisk.conf -rx "module load chan_dongle.so"
sudo asterisk -C /etc/asterisk/asterisk.conf -rx "module show like dongle"
~~~

Если модуль уже был загружен, повторная команда module load не нужна.

## 4. Определить USB-порты именно своего модема

Это самый важный этап. Не копируйте номера ttyUSB0, ttyUSB1, ttyUSB2 из чужих инструкций.

### 4.1. Найти модем

~~~bash
lsusb -nn
ls -l /dev/serial/by-id/
~~~

Для нашего Huawei в lsusb отображался USB ID 12d1:1436.

Посмотреть, какие интерфейсы соответствуют последовательным устройствам:

~~~bash
for p in /dev/ttyUSB*; do
  [ -e "$p" ] || continue
  echo "===== $p ====="
  udevadm info -q property -n "$p" | grep -E 'ID_VENDOR|ID_MODEL|ID_USB_INTERFACE_NUM|ID_PATH'
done
~~~

Посмотреть, куда ведут постоянные ссылки:

~~~bash
ls -l /dev/serial/by-id/
readlink -f /dev/serial/by-id/usb-HUAWEI_Technology_HUAWEI_Mobile-if00-port0
~~~

Предпочитайте /dev/serial/by-id/..., а не /dev/ttyUSB0: номера ttyUSB могут меняться после переподключения или перезагрузки.

### 4.2. Проверить, кто уже использует порты

~~~bash
sudo fuser -v /dev/ttyUSB*
systemctl is-active ModemManager
~~~

Одним последовательным портом в один момент должен управлять только один процесс. Возможные конкуренты — Asterisk, ModemManager, minicom, picocom, cat или другая программа диагностики.

Не запускайте пассивный монитор порта, пока Asterisk уже использует этот же порт. Он может перехватить ответ на AT-команду и создать ложное впечатление, что модем не отвечает.

Если ModemManager активен, сначала выясните, какие устройства он открыл. Не отключайте его без необходимости на машине, где он нужен другим модемам или сетевым соединениям.

### 4.3. Найти порт, на котором появляются RING и CLIP

Именно этот тест решил проблему на нашем E173.

Один из последовательных интерфейсов может отвечать на AT-команды, но не передавать туда события входящего звонка. Поэтому проверка только AT или AT+CREG? недостаточна.

Для пассивного теста:

1. Временно остановите Asterisk, чтобы он освободил проверяемый порт.
2. Выберите один кандидат, например /dev/ttyUSB0.
3. Запустите чтение порта.
4. Позвоните на SIM-карту модема с другого телефона.
5. Найдите в выводе RING и, если поддерживается, +CLIP.
6. Завершите тест и верните Asterisk в работу.

Пример для одного порта:

~~~bash
sudo systemctl stop asterisk
sudo stty -F /dev/ttyUSB0 115200 raw -echo
sudo timeout 40s cat /dev/ttyUSB0
sudo systemctl start asterisk
~~~

Во время этих 40 секунд позвоните на SIM модема. Повторите тест для других портов, если RING не появился.

**Важно:** не оставляйте Asterisk остановленным после диагностики. Если команда чтения прервалась раньше времени, всё равно проверьте sudo systemctl start asterisk.

На нашем E173 во время звонка на /dev/ttyUSB0 пришёл такой поток:

~~~text
+CREG: 0
+CREG: 5, 2B8B, 2F75B4
RING
+CLIP: "<номер звонящего>",145,,,,0
RING
+CLIP: "<номер звонящего>",145,,,,0
RING
+CLIP: "<номер звонящего>",145,,,,0
~~~

Это было прямое доказательство: звонок доходил до модема, а уведомления RING приходили на USB interface 00.

До этого Asterisk был настроен на if04, поэтому входящие события он не видел. Перенос data port на if00 устранил эту причину.

### 4.4. Почему возникал тайм-аут AT

Во время одного из тестов Asterisk не мог получить OK на начальную команду AT:

~~~text
timedout while waiting 'OK' in response to 'AT'
~~~

Позже выяснилось, что этот же порт параллельно читал отдельный процесс cat /dev/ttyUSB0. Он забирал ответы модема, из-за чего Asterisk их не получал.

Вывод: **тайм-аут ожидания OK не всегда означает неисправность модема или неправильный порт. Сначала исключите конкурирующий процесс.**

## 5. Специальные настройки Huawei E173: PORTSEL и CRC

После обнаружения правильного data port нужно проверить формат и маршрутизацию событий модема.

### 5.1. PORTSEL

Для проверенного E173 использовалось:

~~~text
AT^PORTSEL=1
~~~

Проверка текущего значения:

~~~text
AT^PORTSEL?
~~~

Ожидаемый ответ в нашей конфигурации:

~~~text
^PORTSEL:1
OK
~~~

Для E173 это важная настройка маршрутизации уведомлений: при неподходящем значении события могут уходить на интерфейс, который chan_dongle не слушает. В нашем случае после проверки PORTSEL=1 и привязки data к if00 Asterisk смог получать входящие события.

Команды через работающий Asterisk:

~~~bash
sudo asterisk -C /etc/asterisk/asterisk.conf -rx 'dongle cmd dongle0 AT^PORTSEL=1'
sudo asterisk -C /etc/asterisk/asterisk.conf -rx 'dongle cmd dongle0 AT^PORTSEL?'
~~~

**Это настройка, специфичная для поддерживаемых Huawei/firmware.** Если другая модель возвращает ERROR или не поддерживает AT^PORTSEL, не пытайтесь применять её вслепую.

### 5.2. CRC: добиться обычного RING

На нашей версии chan_dongle обработчик входящего звонка ожидает обычное событие RING. В режиме расширенного уведомления модем может присылать +CRING: VOICE, которое эта версия драйвера не обрабатывает как обычный RING.

Поэтому для проверенной связки применили:

~~~text
AT+CRC=0
~~~

Проверка:

~~~text
AT+CRC?
~~~

Ожидаемый ответ:

~~~text
+CRC: 0
OK
~~~

Через CLI Asterisk:

~~~bash
sudo asterisk -C /etc/asterisk/asterisk.conf -rx 'dongle cmd dongle0 AT+CRC=0'
sudo asterisk -C /etc/asterisk/asterisk.conf -rx 'dongle cmd dongle0 AT+CRC?'
~~~

Для другого модема сначала проверьте, какой формат уведомления он выдаёт. Если используется другая версия chan_dongle, проверьте её обработчик RING/CRING до изменения CRC.

Подробности проблемы: [asterisk-chan-dongle issue #82](https://github.com/wdoekes/asterisk-chan-dongle/issues/82).

### 5.3. Регистрация SIM в сети

Проверить регистрацию:

~~~bash
sudo asterisk -C /etc/asterisk/asterisk.conf -rx 'dongle cmd dongle0 AT+CREG?'
~~~

Коды регистрации:

- 1 — зарегистрирован в домашней сети;
- 5 — зарегистрирован в роуминге;
- 0 или 2 — не зарегистрирован либо идёт поиск сети.

В нашем тесте ответ был вида:

~~~text
+CREG: 2,5, <LAC>, <Cell-ID>
OK
~~~

То есть SIM была зарегистрирована в роуминге.

В статусе dongle show device state поле Mode: No Service могло выглядеть противоречиво. В спорной ситуации ориентируйтесь на результат AT+CREG? и поле GSM Registration Status, а не на одно поле Mode.

## 6. Рабочий dongle.conf

Проверенная конфигурация для нашего E173:

~~~ini
[general]
interval=15
smsdb=/var/lib/asterisk/smsdb

[defaults]
context=from-gsm
resetdongle=no
u2diag=-1
initstate=start
disablesms=yes

[dongle0]
audio=/dev/serial/by-id/usb-HUAWEI_Technology_HUAWEI_Mobile-if03-port0
data=/dev/serial/by-id/usb-HUAWEI_Technology_HUAWEI_Mobile-if00-port0
~~~

Пояснения:

| Параметр | Назначение |
|---|---|
| context=from-gsm | Контекст dialplan для входящих вызовов |
| resetdongle=no | Не выполнять дополнительный сброс модема при инициализации |
| u2diag=-1 | Не менять USB-диагностический режим из этого параметра |
| initstate=start | Запуск устройства в рабочем состоянии |
| disablesms=yes | Отключить SMS-функции в этом тестовом voice-only профиле |
| audio=...if03... | Порт аудио |
| data=...if00... | Порт AT-команд и событий |

Если на другом модеме назначение интерфейсов отличается, замените пути на те, которые доказаны тестом RING. Не копируйте if00/if03 без проверки.

Применить конфигурацию:

~~~bash
sudo asterisk -C /etc/asterisk/asterisk.conf -rx "dongle reload now"
~~~

Проверить устройство:

~~~bash
sudo asterisk -C /etc/asterisk/asterisk.conf -rx "dongle show device state dongle0"
~~~

Нас интересуют:

- State: Free;
- Voice: Yes;
- GSM Registration Status: Registered или Registered, roaming;
- правильные пути Audio и Data.

PORTSEL и CRC следует перепроверять после переподключения или сброса модема. Не рассчитывайте, что драйвер автоматически восстановит эти параметры: в использованной последовательности инициализации chan_dongle они не задавались.

## 7. Минимальный dialplan для теста автоответа

В dongle.conf входящий контекст задан как from-gsm. Убедитесь, что этот контекст существует в Asterisk и подключён из основного extensions.conf.

Например, в /etc/asterisk/extensions.conf:

~~~ini
#include extensions_gsm.conf
~~~

Содержимое /etc/asterisk/extensions_gsm.conf:

~~~ini
[from-gsm]
; Номера с плюсом и без плюса.
exten => _+X.,1,Goto(s,1)
exten => _X.,1,Goto(s,1)

; Тестовый автоответ.
exten => s,1,NoOp(Standalone GSM auto-answer test)
 same => n,Answer()
 same => n,Wait(1)
 same => n,Playback(en/hello-world)
 same => n,Wait(5)
 same => n,Hangup()
~~~

Если ваш драйвер передаёт другой формат входящего extension, добавьте точное правило для номера, который появляется в журнале Asterisk после Executing [...@from-gsm]. Не угадывайте DID: посмотрите реальный extension в консоли.

Применить и проверить dialplan:

~~~bash
sudo asterisk -C /etc/asterisk/asterisk.conf -rx "dialplan reload"
sudo asterisk -C /etc/asterisk/asterisk.conf -rx "dialplan show from-gsm"
~~~

## 8. Полный контрольный тест

Проверка выполняется по цепочке от модема до аудио:

### Шаг 1. Состояние устройства

~~~bash
sudo asterisk -C /etc/asterisk/asterisk.conf -rx "dongle show device state dongle0"
~~~

Устройство должно быть Free, голосовая функция должна быть доступна, SIM зарегистрирована.

### Шаг 2. Входящий звонок

Позвоните на номер SIM-карты модема с другого телефона.

В журнале Asterisk должны появиться:

1. входящее событие;
2. создание канала Dongle/dongle0-...;
3. выполнение контекста from-gsm;
4. выполнение Answer();
5. выполнение Playback(en/hello-world).

Искомые строки выглядят примерно так:

~~~text
Executing [+<номер>@from-gsm:1] Goto(...)
Executing [s@from-gsm:1] NoOp(...)
Executing [s@from-gsm:2] Answer(...)
Executing [s@from-gsm:4] Playback(...)
Playing 'en/hello-world.gsm'
~~~

### Шаг 3. Статистика драйвера

~~~bash
sudo asterisk -C /etc/asterisk/asterisk.conf -rx "dongle show device statistics dongle0"
sudo asterisk -C /etc/asterisk/asterisk.conf -rx "core show channels"
~~~

После успешного контрольного звонка счётчики должны подтвердить обработку вызова. В нашем тесте:

| Счётчик | Результат |
|---|---:|
| Incoming calls | 1 |
| Waiting calls | 0 |
| Handled input calls | 1 |
| Fails to PBX run | 0 |
| Answered incoming calls | 1 |
| Read audio bytes | увеличились |
| Written audio bytes | увеличились |

После завершённого вызова core show channels показал 0 active channels, а 1 call processed. Это штатное состояние после окончания тестового звонка.

**Критерий успеха:** звонящий слышит голосовое сообщение, а Asterisk фиксирует Answered incoming calls: 1. Одного статуса Registered недостаточно.

## 9. Диагностика по симптомам

| Симптом | Что проверить |
|---|---|
| У звонящего идут гудки, но Asterisk не отвечает | На каком USB-интерфейсе реально появляется RING; правильно ли выбран data |
| Модем зарегистрирован, но Incoming calls: 0 | Data port, PORTSEL, формат RING/CRING |
| На порту виден +CRING: VOICE, но не RING | Для этой версии драйвера проверить AT+CRC=0 |
| timedout while waiting 'OK' | Не открыт ли тот же tty другим процессом; проверить fuser и ModemManager |
| RING виден, но канал не создаётся | Проверить ответы CLCC, журнал драйвера и Fails to PBX run |
| Канал создан, но dialplan не выполняется | Проверить context=from-gsm, фактический extension и dialplan show from-gsm |
| Answer() и Playback() выполняются, но звука нет | Проверить отдельный audio port; не менять data port без причины |
| GSM Registration Status противоречит Mode | Выполнить AT+CREG?; код 5 означает регистрацию в роуминге |
| После перезагрузки события снова пропали | Повторно проверить PORTSEL, CRC, USB-интерфейсы и пути /dev/serial/by-id/ |

## 10. Универсальный алгоритм для другого USB-модема

Для нового модема повторяйте именно этот порядок:

1. **Проверить поддержку голоса.** Модель и firmware должны поддерживать voice, SIM должна быть готова к звонкам.
2. **Найти все USB serial interfaces.** Использовать lsusb, udevadm, /dev/serial/by-id.
3. **Освободить порты.** Убедиться, что их не держат Asterisk, ModemManager или диагностические программы.
4. **Найти data port экспериментально.** Получить на нём RING при реальном входящем вызове. Ответ OK на AT сам по себе не доказывает, что это порт событий.
5. **Найти audio port.** Назначить его отдельно и проверить реальный двусторонний аудиотракт.
6. **Настроить формат уведомлений.** Проверить RING/CRING; Huawei-specific команды использовать только при подтверждённой поддержке.
7. **Закрепить постоянные ссылки.** Использовать /dev/serial/by-id/..., не случайные ttyUSBn.
8. **Настроить dongle.conf и dialplan.** Контекст в конфигурации должен совпадать с контекстом входящих вызовов.
9. **Проверить полный цикл.** Вызов → RING → канал → Answer → Playback → счётчики аудио.
10. **Сохранить проверенную конфигурацию.** Только после успешного звонка.

Главный принцип: **не подбирать порты по чужой таблице — наблюдать реальные события конкретного модема.** Мы добились результата именно так: увидели RING и +CLIP на if00, а затем подключили data к этому интерфейсу.

## 11. Резервное копирование

До изменения конфигурации сохраните текущие файлы:

~~~bash
sudo mkdir -p /var/backups/asterisk-gsm
sudo cp -a /etc/asterisk/dongle.conf /var/backups/asterisk-gsm/
sudo cp -a /etc/asterisk/extensions.conf /var/backups/asterisk-gsm/
sudo cp -a /etc/asterisk/extensions_gsm.conf /var/backups/asterisk-gsm/
sudo tar -czf /var/backups/asterisk-gsm-config.tar.gz -C /var/backups asterisk-gsm
~~~

Не публикуйте в GitHub реальные IMEI, IMSI, телефон SIM, PIN/PUK, SMS и другие идентификаторы. В публичной инструкции используйте только демонстрационные значения.

## 12. Полезные источники

- [Upstream: wdoekes/asterisk-chan-dongle](https://github.com/wdoekes/asterisk-chan-dongle) — исходный код, README и сборка драйвера.
- [Issue #82: формат CRING/RING и CRC](https://github.com/wdoekes/asterisk-chan-dongle/issues/82) — проблема расширенного уведомления о входящем звонке.
- [Issue #152: Huawei E173 и PORTSEL](https://github.com/machtudong/asterisk-chan-dongle/issues/152) — маршрутизация событий модема.

---

**Статус этого руководства:** проверено на Huawei E173 с firmware 11.126.85.00.209, Ubuntu 26.04.1 LTS и chan_dongle v1.1 Revision 43gh=47cg. Для другого модема все USB-интерфейсы, AT-команды, формат URC и voice-capability нужно проверить заново.

## 10. Последующий интеграционный тест: Hermes + Piper через GSM

**Дополнение по истории рабочих чатов пользователя от 10 декабря 2026 года.** Этот этап был выполнен после контрольного теста Hello World и должен был попасть в первоначальный протокол, но был пропущен при документировании.

Пользователь подтвердил, что ночью состоялся полноценный голосовой разговор с Hermes через SIM-карту Huawei E173: входящий вызов принимался, Hermes отвечал голосом, пользователь разговаривал с ним. Это был уже не тест проигрывания файла и не только проверка Answer().

Зафиксированная конфигурация голосового приложения на этом этапе:

| Компонент | Рабочая конфигурация |
|---|---|
| GSM-шлюз | Huawei E173 + SIM |
| Телефония | Asterisk + chan_dongle |
| Голосовой агент | Hermes через ARI / Stasis |
| STT | Faster-Whisper, модель `base` |
| TTS | Piper, голос `ru_RU-dmitri-medium` |

В последующей сессии 10 декабря в истории чата также зафиксировано, что цепочка «мобильный телефон → Huawei E173/SIM → Asterisk → Hermes → голос обратно» работала, и пользователь слышал голосовые ответы Hermes. При этом в более позднем состоянии системы появились ошибки захвата последовательного порта ModemManager/chan_dongle (`Device or resource busy`). Эти поздние ошибки не отменяют успешный предыдущий интеграционный тест.

### Значение для дальнейших изменений

Следующий эксперимент — **замена только TTS Piper на Qwen3-TTS**. Не считать GSM-модем, AT-настройки, chan_dongle, Asterisk, автоответ, dialplan или ARI-маршрут заново проектируемыми компонентами.

При регрессии сначала сравнивать текущее состояние с последней рабочей связкой Hermes + Piper. Проверять отдельно:
1. поступает ли входящий RING на data-порт;
2. создаёт ли chan_dongle входящий канал;
3. выполняется ли Answer() и переход в Hermes/Stasis;
4. устанавливается ли двусторонний аудиотракт;
5. только затем проверять TTS Qwen.

**Ограничение точности записи:** история подтверждает факт полноценного разговора и версии STT/TTS, но не содержит в найденном фрагменте полного снимка всех конфигурационных файлов именно на момент разговора. Не подменять отсутствующие значения догадками; восстановить точные параметры по истории команд и локальным backup-файлам.

## 11. Журнал текущего восстановления автоответа — 10 декабря 2026

Этот журнал отделяет **наблюдения**, **выполненные действия** и **ожидающие проверки**. Не отмечать проверку успешной без фактического вывода команды или результата реального звонка.

### Исходное подтверждённое состояние

| Проверка | Наблюдение | Статус |
|---|---|---|
| Asterisk service | `active` | Подтверждено |
| ModemManager | `inactive` | Подтверждено |
| Asterisk process | PID 96486 | Подтверждено |
| Hermes ARI bridge | PID 122983 | Процесс запущен |
| Qwen TTS worker | PID 123072 | Процесс запущен |
| Huawei E173 data port | if00 → `/dev/ttyUSB0` | Устройство присутствует |
| Huawei E173 audio port | if03 → `/dev/ttyUSB1` | Устройство присутствует |
| Huawei E173 if04 | → `/dev/ttyUSB2` | Устройство присутствует, в конфигурации не используется |
| chan_dongle config | data=if00, audio=if03, context=from-gsm | Конфигурация прочитана |
| GSM dialplan | номер SIM → Hermes; extension s → Hello World; wildcard _X. → s | Конфигурация прочитана; требует последующей унификации |
| Asterisk full log | Файл отсутствует | Проверять `messages.log` |
| Asterisk messages.log | Повторялись ошибки открытия audio if03: `Device or resource busy`, примерно с 12:50 до 13:08; Asterisk перезапущен в 12:56:45, после чего ошибка повторилась | Подтверждено журналом |

### Вывод по текущему блокеру

В момент запуска Asterisk процесс `chan_dongle` не мог открыть аудиопорт Huawei E173 if03. В тот период ModemManager работал и конкурировал за последовательный порт. Позже ModemManager был остановлен, но Asterisk не был перезапущен после освобождения порта. Поэтому наличие устройства и состояние службы Asterisk сами по себе ещё не доказывают, что `chan_dongle` успешно открыл аудиопорт.

### Выполненное действие / ожидающий результат

Пользователю передана команда для выполнения в терминале с правами администратора:

```bash
sudo asterisk -C /etc/asterisk/asterisk.conf -rx "dongle reload now" && sleep 3 && sudo asterisk -C /etc/asterisk/asterisk.conf -rx "dongle show devices" && sudo asterisk -C /etc/asterisk/asterisk.conf -rx "dongle show device state dongle0" && sudo asterisk -C /etc/asterisk/asterisk.conf -rx "dongle cmd dongle0 AT^PORTSEL?" && sudo asterisk -C /etc/asterisk/asterisk.conf -rx "dongle cmd dongle0 AT+CRC?"
```

**Статус команды: ожидается выполнение пользователем.** Результат ещё не получен; не считать reload или AT-проверки выполненными.

### Следующий порядок испытаний

1. Получить вывод reload, состояния dongle0 и AT-параметров PORTSEL/CRC.
2. Если устройство не открылось — устранить причину захвата порта и повторить проверку; не менять TTS и Hermes.
3. Подтвердить реальный входящий GSM-вызов: RING → входящий канал Asterisk → Answer(). Записать время, CLI-журнал и статистику dongle.
4. На первом этапе автоответа проверить контрольное аудио без Hermes.
5. Только после подтверждения автоответа проверить переход в Hermes/Stasis.
6. Проверить по отдельности RTP/audio, STT Faster-Whisper, обработку запроса Hermes и TTS Qwen.
7. После каждого шага добавить в этот журнал точные команды, фактический вывод, результат, дату/время и статус: PASS / FAIL / BLOCKED.

**Правило испытаний:** менять по одному компоненту за раз. Существовавшую рабочую конфигурацию Hermes + Piper считать контрольной точкой; текущая цель — восстановить GSM auto-answer, затем пройти цепочку до Qwen без параллельной перестройки компонентов.

## 12. Упрощённый тест автоответа Hello World

**Цель:** временно исключить Hermes, ARI и TTS из входящего GSM маршрута. Проверить только Huawei E173 → chan_dongle → Asterisk → Answer() → Playback(Hello World) → Hangup(). Это диагностический тест; рабочая конфигурация сохраняется в резервной копии.

### Подготовленное изменение

Подготовлен скрипт:
`/home/oleg/projects/pipecat-hermes-skill/scripts/apply_gsm_helloworld_test.py`

При запуске от root он:
1. создаёт timestamped backup текущего `/etc/asterisk/extensions_gsm.conf`;
2. заменяет только этот файл тестовым контекстом `[from-gsm]`;
3. направляет `s`, цифровые и +-номера на один тестовый маршрут;
4. выполняет `dialplan reload`.

Тестовый маршрут:
```ini
[from-gsm]
exten => s,1,NoOp(GSM AUTOANSWER TEST - Hello World)
 same => n,Answer()
 same => n,Wait(1)
 same => n,Playback(en/hello-world)
 same => n,Wait(5)
 same => n,Hangup()

exten => _X.,1,Goto(s,1)
exten => _+X.,1,Goto(s,1)
```

### Статус

Скрипт создан локально. **Пользователь ещё не запускал его; системный dialplan пока не считается изменённым.** Следующая команда для пользователя:

```bash
cd ~/projects/pipecat-hermes-skill && sudo python3 scripts/apply_gsm_helloworld_test.py
```

После успешного применения выполнить входящий тестовый звонок и зафиксировать:
- время звонка;
- вывод `sudo asterisk -C /etc/asterisk/asterisk.conf -rx "dongle show devices"`;
- строки журнала Asterisk от RING до Answer/Playback/Hangup;
- слышен ли Hello World на телефоне.

**PASS** только если входящий звонок реально принят и голос Hello World слышен. Если вызов не принят, не переходить к Hermes: сначала восстановить захват порта и входящий канал. После теста вернуть Hermes-маршрут из backup отдельным документированным действием.

## 13. Повторное подключение Huawei E173 после замены SIM — 10.12.2026 14:58 +0300

### Проверка Desktop Commander

**PASS:** удалённое соединение с хостом `ubuntu26` установлено; команда на хосте выполнена и вернула вывод.

Фактические результаты:
- Host: `ubuntu26`.
- USB: `Bus 002 Device 027: ID 12d1:1436 Huawei Technologies Co., Ltd. Broadband stick`.
- Serial symlinks существуют:
  - `if00 -> ../../ttyUSB0`
  - `if03 -> ../../ttyUSB1`
  - `if04 -> ../../ttyUSB2`
- `asterisk`: `active`.
- `ModemManager`: `inactive`.
- Asterisk control socket существует: `/run/asterisk/asterisk.ctl`.

### Ограничение проверки

Удалённое выполнение Desktop Commander блокирует команды `sudo` (настройка blockedCommands). Поэтому из этой проверки нельзя получить привилегированный CLI-статус chan_dongle. Наличие USB и serial-портов **не подтверждает** регистрацию новой SIM в сети и готовность принимать вызовы.

### Следующий шаг

Пользователь должен выполнить в своём терминале:
```bash
sudo asterisk -C /etc/asterisk/asterisk.conf -rx "dongle show devices"
```
Затем по результату проверить состояние устройства и SIM. Не выполнять перезагрузку Asterisk или менять AT-параметры без фактического вывода.

### 13.1. Проверка chan_dongle после замены SIM — 10.12.2026

Пользователь выполнил:
```bash
sudo asterisk -C /etc/asterisk/asterisk.conf -rx "dongle show devices"
```

Фактический вывод:
```text
ID           Group State      RSSI Mode Submode Provider Name  Model      Firmware          IMEI             IMSI             Number
dongle0      0     Free       13   0    0       MegaFon        E173       11.126.85.00.209  354807040019259  250020129385540  Unknown
```

**Результат: PASS для обнаружения модема и SIM оператором.**
- chan_dongle видит `dongle0`, состояние `Free`.
- Модель E173, прошивка `11.126.85.00.209`.
- Оператор: MegaFon.
- IMSI получен: `250020129385540`.
- RSSI: `13` (показание драйвера; без дополнительной проверки не переводить в проценты).
- Номер SIM отображается как `Unknown`; это само по себе не означает отсутствие регистрации или невозможность входящего вызова.

**Ещё не подтверждено:** регистрация в сети, входящий вызов, автоответ и воспроизведение аудио.

Следующий шаг: получить `dongle show device state dongle0`, затем применить подготовленный Hello World dialplan (см. раздел 12) и проверить реальным входящим звонком.

## 14. Диагностика отсутствия автоответа — 10.12.2026

Пользователь сообщил, что после замены SIM позвонил на неё, но автоответа не было.

### Факты, полученные через Desktop Commander

- В `/etc/asterisk/extensions_gsm.conf` сейчас на диске находится тестовый маршрут `[from-gsm]` с `Answer()`, `Playback(en/hello-world)`, `Hangup()`; wildcard-маршруты `_X.` и `_+X.` переводят вызов на `s`.
- Процесс Asterisk работает (PID 96486).
- Порты `/dev/ttyUSB0`, `/dev/ttyUSB1`, `/dev/ttyUSB2` присутствуют; by-id symlinks if00/if03/if04 присутствуют.
- `fuser -v` без root не показал владельцев портов; это **не доказывает**, что порты свободны.
- В имеющемся `/var/log/asterisk/messages.log` есть повторные ошибки открытия аудиопорта if03: `Device or resource busy` (12:56–13:08).
- В 14:03:07 зарегистрировано `[dongle0] Lost connection to Dongle`; с 14:03:16 до 14:04:46 Asterisk не находил data-порт if00.
- В хвосте журнала нет записей о новом входящем звонке после восстановления USB-портов. Сам журнал заканчивается старыми сообщениями 14:04; отсутствие новых строк не позволяет судить о звонке позднее.
- Более поздний CLI пользователя показал dongle0 Free, оператор MegaFon и IMSI новой SIM, но это не доказывает, что аудиопорт успешно открыт и входящий RING проходит в Asterisk.

### Вывод

**BLOCKED:** тест Hello World не подтверждён. Вероятная техническая проблема — потеря/неполное восстановление serial-портов после переподключения модема и ранее занятый audio port if03. Не менять Hermes/Qwen; сначала подтвердить фактическое состояние chan_dongle и загруженный dialplan.

### Следующая контрольная команда (выполняет пользователь в терминале)

```bash
sudo asterisk -C /etc/asterisk/asterisk.conf -rx "dongle show device state dongle0" && sudo asterisk -C /etc/asterisk/asterisk.conf -rx "dialplan show from-gsm" && sudo asterisk -C /etc/asterisk/asterisk.conf -rx "core show channels"
```

По выводу определить, активен ли device state, загружен ли Hello World маршрут и есть ли зависшие каналы. Только после этого выполнять reload/restart.

## 12. Проверка после замены SIM и текущий Hello World dialplan — 10.12.2026

### Подтверждено выводом пользователя
Команда: `sudo asterisk -C /etc/asterisk/asterisk.conf -rx "dongle show device state dongle0" && sudo asterisk -C /etc/asterisk/asterisk.conf -rx "dialplan show from-gsm" && sudo asterisk -C /etc/asterisk/asterisk.conf -rx "core show channels"`

- Huawei E173, firmware `11.126.85.00.209`.
- Новая SIM: IMSI `250020129385540`, оператор MegaFon.
- `GSM Registration Status: Registered, home network`.
- `State: Free`, `Voice: Yes`, RSSI 13 (-87 dBm).
- `Mode: No Service` / `Submode: No service` одновременно с Registered; это противоречивое поле состояния модема, требует отдельного наблюдения, но не отменяет факт регистрации, указанный тем же выводом.
- Subscriber Number: Unknown.
- Контекст `from-gsm` загружен: `s -> NoOp -> Answer -> Wait(1) -> Playback(en/hello-world) -> Wait(5) -> Hangup`; шаблоны `_X.` и `_+X.` ведут на `s,1`.
- На момент команды: 0 active channels, 0 active calls, 0 calls processed.

### Дополнительная проверка Desktop Commander
Файл `/etc/asterisk/extensions_gsm.conf` прочитан без изменений; содержимое совпадает с загруженным dialplan.

В доступном фрагменте `/var/log/asterisk/messages.log` есть прежние ошибки:
- 12:56–13:08: chan_dongle не мог открыть аудиопорт `if03-port0`: `Device or resource busy`.
- 14:03:07: `Lost connection to Dongle`.
- С 14:03:16: повторяющиеся ошибки открытия data-порта `if00-port0`: `No such file or directory`.
Эти записи исторические и не доказывают, что ошибка сохраняется сейчас после повторного подключения модема.

Непривилегированный `fuser -v /dev/ttyUSB0 /dev/ttyUSB1 /dev/ttyUSB2` не вывел владельцев; процесс-лист показал Asterisk, но не ModemManager, brltty или другие очевидные serial-службы. Отсутствие вывода fuser без root не считается окончательным доказательством свободных портов.

### Статус
- PASS: SIM зарегистрирована, E173 виден, voice capability есть.
- PASS: Hello World dialplan загружен и совпадает с файлом.
- BLOCKED: входящий вызов пока не зафиксирован; автоответ и слышимость Hello World не подтверждены.
- Следующий тест: открыть Asterisk CLI с verbose и сделать один входящий звонок, чтобы увидеть RING/создание канала/переход в `from-gsm`.

## 15. Возврат к ранее успешному протоколу после замены SIM — 10.12.2026

Пользователь напомнил, что проблема входящего автоответа уже решалась ранее. Проверен существующий протокол в разделах 4–8 этого документа.

### Ранее подтверждённое решение
- На E173 события входящего звонка приходили на USB interface 00 (if00, data), а не на if04.
- Пример фактического потока при звонке: RING и +CLIP на /dev/ttyUSB0.
- Для прошивки E173 11.126.85.00.209 в проверенной связке использовались AT^PORTSEL=1 и AT+CRC=0; второе обеспечивает обычный RING, который ожидает установленная версия chan_dongle.
- Конфигурация: data=if00, audio=if03, context=from-gsm.
- После настройки применялся dongle reload now; затем проверялся реальный входящий вызов.
- Документ фиксирует успешный тест Hello World: Incoming calls=1, Answered incoming calls=1, Fails to PBX run=0, счётчики аудио чтения/записи увеличились.

### Текущее состояние после замены SIM
- Новая SIM MegaFon зарегистрирована: GSM Registration Status: Registered, home network.
- E173 Free, Voice: Yes, firmware 11.126.85.00.209.
- Текущий загруженный dialplan from-gsm содержит Answer/Playback Hello World.
- Наблюдение за свежими строками messages.log во время контрольного окна не получило новых событий RING. Это означает, что Asterisk пока не зафиксировал входящий вызов; не доказывает, что сеть не доставляет вызов модему.
- После замены SIM значения PORTSEL и CRC ещё не были повторно проверены.

### Следующее действие
Сначала выполнить только чтение параметров через chan_dongle:

~~~bash
sudo asterisk -C /etc/asterisk/asterisk.conf -rx 'dongle cmd dongle0 AT^PORTSEL?' && sudo asterisk -C /etc/asterisk/asterisk.conf -rx 'dongle cmd dongle0 AT+CRC?'
~~~

Сверить ответы с ^PORTSEL:1 и +CRC: 0. Если отличаются, применить значения из проверенного протокола через AT^PORTSEL=1 и AT+CRC=0, затем перечитать их и выполнить dongle reload now. Не запускать параллельный cat/minicom/picocom на ttyUSB, пока chan_dongle владеет портами. После этого провести входящий звонок и проверить RING/Answer/Playback и статистику.

Статус: протокол найден; проверка текущих AT-параметров ожидается.

## 16. AT-проверки PORTSEL и CRC — команды поставлены в очередь (2026-12-10)

Фактический вывод пользователя:
```text
sudo asterisk -C /etc/asterisk/asterisk.conf -rx 'dongle cmd dongle0 AT^PORTSEL?' && sudo asterisk -C /etc/asterisk/asterisk.conf -rx 'dongle cmd dongle0 AT+CRC?'
[dongle0] 'AT^PORTSEL?' AT command queued
[dongle0] 'AT+CRC?' AT command queued
```

Статус: обе AT-команды приняты и поставлены chan_dongle в очередь. Ответы модема (`^PORTSEL:1` и `+CRC: 0`) в этом выводе отсутствуют; значения параметров пока НЕ подтверждены. Следующий шаг — прочитать свежие записи Asterisk full log и найти ответы на эти запросы. До получения ответов параметры не менять и reload не выполнять.

## 17. Фактический ответ AT и ограничение удалённого управления (2026-12-10)

Удалённая проверка выполнена на устройстве `ubuntu26` (Desktop Commander online).

В `/var/log/asterisk/messages.log` найдены записи в 15:09:11:
```text
[dongle0] Got Response for user's command:'^PORTSEL:0'
[dongle0] Got Response for user's command:'OK'
[dongle0] Got Response for user's command:'+CRC: 0'
[dongle0] Got Response for user's command:'OK'
```

Фактические значения: `PORTSEL=0` (не соответствует проверенному рабочему режиму `1`); `CRC=0` (соответствует). Порты присутствуют: if00 -> ttyUSB0, if03 -> ttyUSB1, if04 -> ttyUSB2. Конфигурация dongle.conf по-прежнему указывает data=if00, audio=if03; dialplan from-gsm содержит Answer() и Playback(en/hello-world).

Ограничение: удалённый Desktop Commander настроен с `sudo` в списке blockedCommands. Команды Asterisk CLI без привилегий не могут подключиться к control socket. Поэтому удалённый исполнитель не имеет разрешённого способа выполнить `AT^PORTSEL=1`, повторно проверить параметр и выполнить `dongle reload now`. Привилегированные команды не запускались и конфигурация не менялась. Входящий Hello World после этой проверки ещё не подтверждён.

Следующий шаг: требуется выполнить привилегированные действия через уже открытый root Asterisk CLI либо разрешённый администратором способ управления. Команды по протоколу: `dongle cmd dongle0 AT^PORTSEL=1`, затем `dongle cmd dongle0 AT^PORTSEL?` и `dongle reload now`; после подтверждения — реальный входящий вызов и проверка статистики.

## 18. PORTSEL установлен, dongle reload восстановил соединение (2026-12-10)

Пользователь выполнил в root Asterisk CLI:
```text
dongle cmd dongle0 AT^PORTSEL=1
```
Ответ модема: `OK` (NOTICE at_response, 15:16:17). После команды модем перезапустился: `^BOOT:40019259,0,0,0,20`, затем `^RSSI:13`. Далее chan_dongle сообщил timeout ожидания OK для служебной команды `USER'S` и `Dongle has disconnected`.

Пользователь затем выполнил:
```text
dongle reload now
```
Фактический результат Asterisk CLI:
```text
[dongle0] Trying to connect on /dev/serial/by-id/usb-HUAWEI_Technology_HUAWEI_Mobile-if00-port0...
[dongle0] Dongle has connected, initializing...
[dongle0] Dongle initialized and ready
```

Статус: восстановление соединения подтверждено; готовность устройства к входящему вызову требует проверки state/statistics и реального звонка. Удалённая попытка прочитать CLI без sudo не удалась из-за недоступного для пользователя UNIX control socket; свежих записей входящего RING/Answer/Playback в messages.log пока не найдено. Следующий шаг — проверить состояние устройства и выполнить реальный входящий тест Hello World.

## 19. Аудиостатистика после трёх входящих вызовов — 10.12.2026

Фактический вывод пользователя из Asterisk CLI: `dongle show device statistics dongle0`.

Подтверждённые значения:
- Incoming calls: 3
- Answered incoming calls: 3
- Handled input calls: 3
- Fails to PBX run: 0
- Seconds of incoming calls: 17
- Bytes of read audio: 383680
- Bytes of written audio: 186880
- Readed frames: 1206
- Readed short frames: 28
- Wrote frames: 584
- Wrote short frames: 0
- Wrote silence frames: 500
- Write buffer overflow bytes/count: 0 / 0

Вывод: входящий вызов, автоответ и запуск dialplan подтверждены тремя вызовами. Аудиопроблема остаётся открытой: пользователь слышит неполное/искажённое воспроизведение Hello World. Статистика показывает 500 silence frames из 584 записанных кадров; это диагностическая зацепка, но сама по себе не доказывает причину дефекта. Переполнения write buffer нет.

Следующий шаг: не менять конфигурацию вслепую. Выполнить один контрольный звонок с полным логом Asterisk от RING до Hangup и отдельно проверить длительность/целостность локального файла `en/hello-world.gsm` и аудиоформат, который ожидает установленный `chan_dongle`. Сопоставить время Playback с фактическим временем входящего вызова. Затем проверить, связаны ли короткие фрагменты с аудиокодеком/транскодированием или с передачей аудио через dongle.

## 20. Подготовка Qwen3-TTS для приветствия — 10.12.2026

Удалённая проверка хоста `ubuntu26` подтвердила:
- NVIDIA GeForce RTX 3060, 12 GB VRAM; на момент проверки занято около 371 MiB.
- Установлено отдельное окружение `/home/oleg/.venvs/qwen3-tts-fast` с `faster-qwen3-tts 0.5.4`.
- В Hugging Face cache уже имеется полный checkpoint `Qwen/Qwen3-TTS-12Hz-0.6B-Base` (около 2.4 GB).
- Вариант `Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice` отсутствовал полностью; его загрузка начата в cache. Первоначальный Xet transfer остановился без прогресса; повторная загрузка запущена с `HF_HUB_DISABLE_XET=1` и продолжает передавать веса.
- В model card CustomVoice заявлены русский язык и speaker Serena (warm, gentle young female voice). Для первого приветствия выбран Serena с мягкой, тёплой, ласковой подачей.
- Штатный `/usr/share/asterisk/sounds/en/hello-world.gsm` — валидный GSM-файл длительностью 1.42 s; он слишком короткий для полноценного голосового сценария.

Ограничения интеграции:
- Asterisk работает от пользователя `asterisk`; каталог `/var/lib/asterisk/sounds/custom` принадлежит `asterisk:asterisk`, но не даёт пользователю `oleg` права записи.
- Asterisk control socket доступен только на запись владельцу; удалённый пользовательский CLI не может подключиться без root. Привилегированную команду не запускать через обход ограничений.
- После генерации WAV его нужно преобразовать в mono 8 kHz GSM и разместить там, где Asterisk сможет читать файл. Для переключения тестового dialplan на приветствие потребуется одна команда в уже открытой root Asterisk CLI либо согласованное изменение dialplan с привилегиями.
- Не менять Hermes/Qwen основной LLM и не останавливать Hermes gateway.

Следующий шаг: завершить загрузку CustomVoice, сгенерировать `Привет, Олежек!` голосом Serena, проверить длительность и конвертировать в GSM; затем подключить файл к тестовому контексту `from-gsm` и выполнить контрольный входящий звонок.

## 21. Уточнение по Qwen3-TTS и текущая блокировка удалённой проверки — 2026-12-10

Исправление к разделу 20: сведения о том, что CustomVoice отсутствовал и его загрузка ещё продолжалась, устарели и не должны трактоваться как описание целевой архитектуры. По восстановленному утреннему контексту проекта уже был выбран и подготовлен `Qwen/Qwen3-TTS-12Hz-0.6B-Base` в отдельном окружении Python 3.12; существовал ускоренный worker. Именно эту существующую среду и worker необходимо использовать в первую очередь. Дополнительно загруженный позднее `Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice` — необязательный альтернативный checkpoint; его допустимо использовать, если это окажется самым коротким путём к рабочему голосовому ответу, но повторно ничего скачивать не требуется.

Приоритет MVP изменён: сначала добиться стабильного ответа на входящий GSM-звонок, затем заменить тестовый аудиофайл на сгенерированную речь. Не считать автоответ подтверждённым только по наличию dialplan на диске: подтверждение — свежая запись входящего вызова в Asterisk, выполнение `Answer()` и завершение проигрывания без обрыва.

Попытка продолжить удалённую проверку через Desktop Commander на `ubuntu26` была поставлена в очередь, но вызовы чтения проекта, журнала Asterisk и списка процессов остались в состоянии pending и не вернули фактического вывода. Поэтому в этой сессии нельзя подтвердить текущее состояние Asterisk, GSM-порта, Qwen worker или выполнить изменения на хосте. Никаких новых изменений в Asterisk и остановок процессов не производилось. До восстановления удалённого управления пользовательский контрольный звонок НЕ запрашивать.

Следующий порядок работ после восстановления доступа:
1. Проверить, что Asterisk и chan_dongle живы, модем зарегистрирован, а входящий вызов доходит до `from-gsm`; устранить именно текущую причину отсутствия ответа, не переустанавливая драйвер.
2. Найти фактически работающий Qwen3-TTS worker и готовый тестовый invocation в `~/projects/pipecat-hermes-skill`; не запускать повторную загрузку моделей и не затрагивать Hermes/Qwen LLM.
3. Сгенерировать короткую тестовую фразу существующим Base worker; если он не поддерживает нужный режим генерации, использовать уже загруженный CustomVoice worker как допустимый запасной вариант.
4. Проверить длительность и формат WAV, преобразовать в совместимый с телефонным трактом формат и подключить файл к тестовому dialplan.
5. Проверить локальный аудиофайл и путь воспроизведения, затем выполнить один реальный входящий звонок. Только после подтверждения Answer + слышимой речи попросить пользователя позвонить.
6. Зафиксировать каждый фактический вывод и результат испытания в этом документе.

## 22. Qwen CustomVoice: приветствие сгенерировано, GSM-файл готов — 10.12.2026

Удалённая работа на `ubuntu26` восстановлена. В проекте `~/projects/pipecat-hermes-skill` найдены существующие компоненты Qwen Fast:
- `scripts/qwen_tts_stream_worker.py` — постоянный streaming worker;
- отдельный Python 3.12 runtime: `/home/oleg/.venvs/qwen3-tts-fast/bin/python`;
- конфигурация `tts.engine: qwen-fast` уже включена;
- локальная CustomVoice модель на подключённом внешнем диске: `/run/media/oleg/9AD8E14BD8E1266B/SYSVERA-MODELS/Qwen3-TTS-0.6B-CustomVoice`.

Важная настройка: в локальном `config/config.yaml` изменён speaker с некорректного для model ID нижнего регистра `ryan` на женский голос `Serena`. Повторных скачиваний не было. Worker успешно загрузил CustomVoice, прогрел CUDA graphs и вернул аудиофрагменты для текста `Привет, Олежек!`.

Фактические результаты:
- WAV: `/tmp/privet_olezhek_serena.wav`, mono PCM16, 24 kHz, длительность 1.68 s, размер 80,684 bytes.
- GSM: `/tmp/privet_olezhek.gsm`, mono, 8 kHz, GSM encoding, размер 2,772 bytes.
- Генерация завершилась с exit code 0; получено 6 аудиофрагментов.
- Предыдущий пробный запуск тем же worker со speaker Ryan также завершился успешно (2.96 s), но для целевого мягкого женского голоса выбран Serena.

Проверка Asterisk:
- Asterisk продолжает работать (PID 96486), Hermes gateway не затрагивался.
- В журнале Asterisk зафиксированы многократные сообщения от chan_dongle о невозможности открыть audio port if03: `Device or resource busy` (в период старта процесса). ModemManager сейчас inactive; непривилегированный `fuser` не показал владельца порта, но это не доказывает отсутствие root-процесса, удерживающего устройство.
- Файл приветствия создан в `/tmp` с правами чтения для Asterisk; он пока НЕ подключён к dialplan.
- Удалённый исполнитель работает от пользователя `oleg`, а Asterisk control socket и `/etc/asterisk` требуют root. Привилегированный CLI не удалось выполнить удалённо; ограничения sudo не обходились.

Статус: **PASS — Qwen CustomVoice synthesis; PASS — конвертация в GSM 8 kHz; BLOCKED — применение live dialplan и финальная проверка GSM audio path.** Телефонный звонок пользователю пока не предлагать.

Следующий минимальный шаг в уже открытом root Asterisk CLI: проверить `dongle show device state dongle0`, заменить приоритет 4 в `from-gsm` на `Playback(/tmp/privet_olezhek)` командой `dialplan add extension s,4,Playback(/tmp/privet_olezhek) into from-gsm replace`, затем показать `dialplan show from-gsm`. Перед тестовым звонком также убедиться, что audio port if03 действительно открылся; если ошибка `Device or resource busy` повторяется, определить root-владельца порта командой `sudo fuser -v /dev/ttyUSB1` из обычного shell и освободить только подтверждённый конфликтующий процесс.


## 23. Qwen dialplan установлен; модем после reload ищет сеть — 2026-12-10

Фактический вывод пользователя из root Asterisk CLI:

```text
/dev/ttyUSB1:        asterisk  96486 F.... asterisk
dongle reload now
dongle show device state dongle0

Device: dongle0
State: GSM not registered
Audio: /dev/serial/by-id/usb-HUAWEI_Technology_HUAWEI_Mobile-if03-port0
Data: /dev/serial/by-id/usb-HUAWEI_Technology_HUAWEI_Mobile-if00-port0
Voice: Yes
Manufacturer: huawei
Model: E173
Firmware: 11.126.85.00.209
IMSI: 250020129385540
GSM Registration Status: Not registered, but searching
RSSI: 15, -83 dBm
Mode/Submode: WCDMA
Provider Name: NONE
Current device state: start
Desired device state: start
Calls/Channels: 0

dialplan add extension s,4,Playback(/tmp/privet_olezhek) into from-gsm replace
Extension s@from-gsm (4) replace by 's,4,Playback(/tmp/privet_olezhek)'

dialplan show from-gsm
's' => 1. NoOp(GSM AUTOANSWER TEST - Hello World)
        2. Answer()
        3. Wait(1)
        4. Playback(/tmp/privet_olezhek)
        5. Wait(5)
        6. Hangup()
```

Выводы:
- **PASS — audio port занят самим Asterisk PID 96486**, то есть это ожидаемое владение рабочим драйвером, а не обнаруженный посторонний процесс.
- **PASS — live dialplan заменён**: приоритет 4 теперь проигрывает `/tmp/privet_olezhek`.
- **BLOCKED — GSM registration**: сразу после reload устройство сообщило `Not registered, but searching`, `Provider Name: NONE`, `Mode: WCDMA`. Это состояние не позволяет считать модем готовым к контрольному входящему звонку.
- Удалённый просмотр журнала в 15:51 +0300 не показал новых записей после событий инициализации в 15:16; в журнале присутствуют более ранние предупреждения о busy audio port и старый timeout служебной AT-команды. Они не доказывают текущий конфликт: актуальный `fuser` показывает владельцем ttyUSB1 сам Asterisk.

Следующий шаг: повторно проверить `dongle show device state dongle0` после небольшого ожидания. Если регистрация не восстановится, запросить через Asterisk CLI ответ `dongle cmd dongle0 AT+CREG?` и дождаться ответа модема в журнале; не выполнять новый reload и не звонить до состояния Registered (home/roaming). Не менять dialplan и не трогать Hermes/Qwen LLM.


## 24. Повторная проверка регистрации; AT+CREG введена без ? — 2026-12-10

Фактический вывод пользователя:
- `dongle show device state dongle0`: `GSM Registration Status: Not registered, but searching`, RSSI 15 (-83 dBm), Mode/Submode WCDMA, Provider Name NONE, LAC A8C2, Cell ID 11E2DE.
- Выполнена команда `dongle cmd dongle0 AT+CREG` (без завершающего вопросительного знака); драйвер поставил её в очередь и получил только `OK`.
- Повторный `dongle show device state dongle0` показал то же состояние поиска сети.

Интерпретация: `AT+CREG` без `?` не является запросом текущего статуса регистрации, поэтому полученный `OK` не подтверждает регистрацию и не объясняет отказ. Следующее действие — выполнить именно `dongle cmd dongle0 AT+CREG?` и получить ответ `+CREG: ...`. Не выполнять reload, не менять режим сети и не проводить контрольный звонок до подтверждения регистрации.


## 25. GSM registration restored — AT+CREG? PASS (2026-12-10 16:02)

The registration query was successfully sent through the Asterisk CLI without typing a literal question mark. The terminal input issue was bypassed using an octal escape:

```bash
!asterisk -rx "$(printf 'dongle cmd dongle0 AT+CREG\\077')"
```

Observed output:

```text
[dongle0] 'AT+CREG?' AT command queued
[dongle0] Got Response for user's command:'+CREG: 0,1'
[dongle0] Got Response for user's command:'OK'
```

Result: **PASS — `+CREG: 0,1` means registered on the home network.** The modem is now registered. The Qwen greeting remains installed in the live `from-gsm` dialplan at priority 4 as `Playback(/tmp/privet_olezhek)`; an incoming-call test has not yet been performed after registration. Do not claim that the greeting has been heard over the phone until that test is completed.


## 26. Incoming call reaches dialplan; Qwen playback fails on WAV format (2026-12-10 16:05)

A real incoming call reached the live `from-gsm` extension and executed `Answer()`, `Wait(1)`, and `Playback(/tmp/privet_olezhek)`. Playback did **not** succeed. Asterisk reported:

```text
Unexpected frequency mismatch 24000 (expecting 8000)
Unable to open format wav
Unable to open /tmp/privet_olezhek (format (slin)): No such file or directory
Playback failed on Dongle/dongle0-0100000003
```

Result: **GSM registration and incoming call routing PASS; audible greeting NOT YET PASS.** The current playback target resolves to a 24 kHz WAV that Asterisk's selected WAV format rejects because it expects 8 kHz. The next step is to inspect the available converted 8 kHz GSM/WAV assets and Asterisk format support, then point the dialplan to a compatible file. Do not claim the caller heard the greeting.


## 26. First incoming-call test — Answer PASS, Qwen playback FAIL (2026-12-10 16:05)

Observed live Asterisk output for the incoming call:

- `Answer()` executed on `Dongle/dongle0-0100000003`.
- `Wait(1)` executed.
- `Playback(/tmp/privet_olezhek)` failed because Asterisk selected WAV/SLIN handling and rejected the existing 24 kHz WAV: `Unexpected frequency mismatch 24000 (expecting 8000)`; subsequent log: `Unable to open /tmp/privet_olezhek (format (slin)): No such file or directory`.
- Dialplan continued through `Wait(5)` and `Hangup()`.

Remote file inspection confirmed:

- `/tmp/privet_olezhek.gsm` exists, 2,772 bytes; SoX identifies it as mono GSM at 8,000 Hz.
- `/tmp/privet_olezhek_serena.wav` exists, 80,684 bytes, mono PCM 16-bit, 24,000 Hz.
- `/tmp/privet_olezhek.wav` exists, 142,124 bytes, mono PCM 16-bit, 24,000 Hz.
- Asterisk format modules `format_gsm.so` and `format_wav.so` are present on disk under `/usr/lib/x86_64-linux-gnu/asterisk/modules/`; whether `format_gsm` is currently loaded has not yet been confirmed.

Status: incoming GSM call and Asterisk answer are confirmed working. Qwen voice playback is not yet confirmed. Next check the live Asterisk CLI with `module show like gsm` (and, if needed, `core show file formats`); then use the existing 8 kHz GSM asset with a format Asterisk can actually play. No model regeneration or download is needed.


## 27. GSM playback support confirmed; 8 kHz WAV prepared (2026-12-10)

User ran `module show like gsm` in the live Asterisk CLI. Actual output showed all three modules loaded and Running: `codec_gsm.so`, `format_gsm.so`, and `format_wav_gsm.so`.

To avoid channel-format negotiation uncertainty with raw GSM, the existing Qwen Serena WAV was resampled locally (no model generation/download) using SoX:

```bash
sox /tmp/privet_olezhek_serena.wav -r 8000 -c 1 -b 16 /tmp/privet_olezhek_8k.wav
```

Verified output: `/tmp/privet_olezhek_8k.wav`, RIFF PCM, 16-bit, mono, 8,000 Hz, duration 1.68 s, approximately 26.9 kB. This matches the 8 kHz telephony playback rate. Live dialplan has not yet been changed to this new basename; the next action is to replace priority 4 with `Playback(/tmp/privet_olezhek_8k)`, inspect `dialplan show from-gsm`, then perform one incoming-call test.


## 28. Live dialplan switched to 8 kHz Qwen WAV — PASS (2026-12-10)

User supplied the live `dialplan show from-gsm` output. It confirms priority 4 now executes:

```text
4. Playback(/tmp/privet_olezhek_8k) [pbx_config]
```

The rest of the route remains unchanged: NoOp, Answer, Wait(1), Playback, Wait(5), Hangup; both `_+X.` and `_X.` route to `s,1`. The new 8 kHz mono PCM WAV was verified on disk in section 27. Status: dialplan update PASS; real incoming-call playback still awaits confirmation. Next: one incoming call test, then inspect Asterisk logs for successful Playback and any format errors.


## 29. Повторный входящий вызов: Playback выполняется без ошибки, но абонент слышит тишину (2026-12-10)

Фактический журнал пользователя после переключения на 8 kHz WAV:
```text
-- Executing [s@from-gsm:1] NoOp("Dongle/dongle0-0100000004", "GSM AUTOANSWER TEST - Hello World") in new stack
-- Executing [s@from-gsm:2] Answer("Dongle/dongle0-0100000004", "") in new stack
-- Executing [s@from-gsm:3] Wait("Dongle/dongle0-0100000004", "1") in new stack
-- Executing [s@from-gsm:4] Playback("Dongle/dongle0-0100000004", "/tmp/privet_olezhek_8k") in new stack
-- <Dongle/dongle0-0100000004> Playing '/tmp/privet_olezhek_8k.slin' (language 'en')
-- Executing [s@from-gsm:5] Wait("Dongle/dongle0-0100000004", "5") in new stack
-- Executing [s@from-gsm:6] Hangup("Dongle/dongle0-0100000004", "") in new stack
```

Факты: входящий вызов доходит до `Answer()`; `Playback()` не сообщает об ошибке и Asterisk выбирает внутренний формат `.slin`; затем dialplan доходит до `Wait(5)` и `Hangup()`. Пользователь фактически слышит тишину. Следовательно, ошибка первоначального 24 kHz WAV устранена на уровне открытия/конвертации файла, но фактическая передача звука в GSM-канал не подтверждена. Не объявлять playback/E2E PASS.

Важный исторический контекст из предыдущей сессии: 2026-12-10 около 01:09 UTC пользователь сообщил, что приветствие Hermes было слышно по GSM; речь пользователя при этом не распознавалась. Около 01:19 UTC зафиксировано: E173 audio if03 -> /dev/ttyUSB1, AT if00 -> /dev/ttyUSB0, Voice Yes, регистрация TELE2, RX/TX gain 0; Asterisk получал входящие аудиоданные. Затем rxgain был установлен в 4; RTP port 16000 получал пакеты, но PCMU был почти беззвучным, двусторонняя связь не подтверждена.

Следующий этап диагностики: не менять Qwen TTS и не перегенерировать WAV. Сопоставить текущее состояние chan_dongle/audio-port с ранее работавшей конфигурацией; проверить, что voice audio реально маршрутизируется через if03/ttyUSB1 и что playback уходит в uplink модема. Не считать сам факт строки `Playing ...slin` доказательством слышимого звука.


## 29. chan_dongle device settings after silent playback — 2026-12-10

User supplied the live output of `dongle show device settings dongle0`:
- Audio: Huawei E173 if03 by-id port (`/dev/serial/by-id/usb-HUAWEI_Technology_HUAWEI_Mobile-if03-port0`).
- Data: Huawei E173 if00 by-id port (`/dev/serial/by-id/usb-HUAWEI_Technology_HUAWEI_Mobile-if00-port0`).
- RX gain: 4; TX gain: 0.
- Channel language: en; context: from-gsm.
- IMSI field is blank in this settings output.

The preceding incoming call reached `Answer()` and `Playback()`; Asterisk logged that it was playing `/tmp/privet_olezhek_8k.slin`, then proceeded through Wait and Hangup without a playback-open/format error. User reports hearing silence. This confirms dialplan playback was invoked, but does not establish that audio was transmitted audibly over the modem voice path. Do not change TX/RX gain blindly. Next inspect live device state with `dongle show device state dongle0`, then determine whether the dongle is in an active voice/audio state and compare with the previously working Hermes/Hello World setup. No TTS/model changes are indicated yet.


## 30. User reports GSM playback now works; language setting clarified — 2026-12-10

User reports that after a TX-related adjustment, the audio path started working normally. Exact adjustment/value is not yet documented and must not be inferred.

Clarification of settings shown by `dongle show device settings dongle0`:
- `Context: from-gsm` is the Asterisk dialplan context name (routing entry point), not a language setting.
- `Channel Language: en` is the channel language inherited from chan_dongle/Asterisk configuration. It selects language-specific Asterisk sound prompts; it does not translate or change a custom Russian Qwen TTS WAV file.
- To make Asterisk's own prompts use Russian, set the channel language to `ru` (for example with `Set(CHANNEL(language)=ru)` in the incoming dialplan before any prompt playback, or configure the dongle channel language accordingly). Confirm Russian sound prompts are installed before relying on them.

Do not change the routing context name `from-gsm` merely to change language. Record the exact TX adjustment once confirmed by the user.


## 31. chan_dongle device state confirmed healthy — 2026-12-10

User supplied `dongle show device state dongle0` output:
- State: Free; Voice: Yes; SMS: Yes.
- GSM registration: Registered, home network; provider MegaFon.
- Huawei E173, firmware 11.126.85.00.209; mode/submode WCDMA.
- RSSI: 11, -91 dBm.
- Tasks and commands queues: 0; all call/channel counters: 0.
- Current/desired device state: start.

This confirms the modem is registered, supports voice, and is idle/free at the time of inspection. It does not by itself prove audio playback during a call. User separately reports that audio started working after a TX-related adjustment; exact TX value/change remains to be captured. Keep `from-gsm` as the routing context; `Channel Language: en` is separate and controls Asterisk prompt language, not custom Russian TTS audio.


## 32. Restore the previously working Hermes GSM voice bridge — 2026-12-10

Historical context recovered from the prior working session:
- The confirmed chan_dongle gain change was `rxgain=4` for `dongle0`; at the time of verification `txgain=0`. Do not misattribute this documented change to TX gain. The user reports that a later TX/volume adjustment made audio work, but its exact value is not available in the recovered record; preserve the currently working live setting and do not reset either gain blindly.
- The previously working AI chain was Huawei E173 → Asterisk 22 + chan_dongle → ARI/WebSocket + ExternalMedia/RTP → Faster-Whisper (RTX 3060, Russian recognition) → Hermes → Russian Piper TTS → Asterisk → GSM.
- The existing project to use is `/home/oleg/projects/pipecat-hermes-skill`; user explicitly approved this existing project and did not want a custom Python bridge.
- Previous session confirmed Hermes bridge connected to Asterisk over ARI/WebSocket, Whisper CUDA and Russian Piper loaded. Asterisk/chan_dongle and modem were operational. Earlier ARI setup had HTTP port 8088 as a known configuration checkpoint; verify current configuration rather than assuming it remains absent/present.
- At a successful audio test, incoming and reverse audio RMS were approximately 4908 and 2068, respectively; Whisper recognized Russian speech. This is stronger evidence of bidirectional media than a successful static Playback() log.
- The prior staged test sequence was: (1) auto-answer; (2) bidirectional audio; (3) Hermes bridge. The static Hello World dialplan was only a preliminary test and is not the final product.

Restoration plan: inspect the existing `pipecat-hermes-skill` scripts/config and current processes/services, preserve the current working modem gain values, confirm Asterisk ARI/WebSocket and ExternalMedia/RTP, then start/restore the existing bridge and validate the full voice loop with a real call. Do not regenerate/download models, replace the project with a custom bridge, or declare end-to-end success until the caller hears Hermes and the caller's Russian speech is recognized. Current remote desktop inspection attempts are pending and have not yet returned; no remote changes were made in this step.


## 33. Existing Hermes bridge restored and warmed; GSM route still pending — 2026-12-10

Remote access to ubuntu26 recovered. The existing project `/home/oleg/projects/pipecat-hermes-skill` was inspected and its штатный launcher `scripts/run_voice_bridge.sh` was started without changing the main Hermes gateway or Asterisk process.

Observed startup results:
- `scripts/preflight.py --online`: PASS. Python 3.14.4; project dependencies (including Faster-Whisper, Piper and ONNX Runtime) present; Hermes endpoint `http://127.0.0.1:8642/health` returned HTTP 200; no PIN gate on the project's SIP extension 101.
- ARI: HTTP authentication validated; WebSocket connected to `ws://127.0.0.1:8088/ari/events`; bridge is listening on UDP 16000 and waiting for Stasis app `hermes`.
- Faster-Whisper base model loaded on CUDA; STT warmed.
- The active project config selects `qwen-fast`, Qwen3-TTS 0.6B CustomVoice, Serena, Russian, using the existing model on the external SYSVERA-MODELS disk and the existing Python 3.12 worker environment. The bridge's Qwen worker completed model load and CUDA-graph warmup; 26 phrase-cache entries warmed.
- Independent synthesis test completed successfully: Russian text synthesized by Qwen TTS at 24 kHz, 195,840 PCM bytes / 4.08 seconds. No model download was required.
- Hermes gateway remains running (PID 1364); Asterisk remains running (PID 96486).

Important remaining blocker:
- The live `/etc/asterisk/extensions_gsm.conf` still has the preliminary static Hello World route: Answer → Wait → Playback → Wait → Hangup. It does NOT yet send incoming GSM calls to `Stasis(hermes)`.
- The file is root-owned (mode 0644) and the remote session runs as user `oleg`; the Asterisk control socket and protected config are not writable/readable by this session. No privilege escalation or sudo workaround was attempted.
- Therefore the bridge is running and its STT/TTS/ARI components are warmed, but **incoming GSM calls are not yet connected to it**. Do not ask the user to call yet.

Next required action: update the live `from-gsm` dialplan to answer and enter `Stasis(hermes)`, reload the dialplan, verify the active route, then perform one real GSM call and confirm both recognized Russian caller speech and audible Qwen/Hermes reply. The project configuration and existing bridge should be reused; do not start a second bridge or alter modem gain settings.


## 34. Prepared one-step privileged GSM dialplan switch — 2026-12-10

A narrowly scoped helper was created at:
`/home/oleg/projects/pipecat-hermes-skill/scripts/apply_gsm_hermes_route.py`

It is intentionally not executed by the remote `oleg` session because `/etc/asterisk/extensions_gsm.conf` is root-owned. When run once by the user with sudo from a normal terminal, it:
1. backs up the current GSM dialplan file with a timestamp;
2. replaces only the `from-gsm` route with `Stasis(hermes)` (no PIN/authentication);
3. reloads the Asterisk dialplan;
4. verifies the active `from-gsm` context contains `Stasis(hermes)`;
5. automatically restores the backup and reloads if verification fails.

Exact user action required:
```bash
sudo /usr/bin/python3 /home/oleg/projects/pipecat-hermes-skill/scripts/apply_gsm_hermes_route.py
```

After the script reports PASS, inspect the live bridge log for the incoming Stasis event and RTP setup before asking for the real call. Do not call before this route is active.


## 35. Switch the live Hermes GSM assistant to Qwen3.5-9B with Qwen TTS — 2026-12-10

The user requested that the existing Asterisk/Hermes telephone bridge use the already-installed Qwen3.5-9B model, while preserving the previously approved natural-sounding Qwen TTS voice and documenting the work in this repository.

### Existing architecture preserved
- Main Hermes Gateway remains running as PID 1364 on 127.0.0.1:8642.
- Asterisk remains running as PID 96486; ARI HTTP is listening on 127.0.0.1:8088.
- Existing project bridge remains running as PID 213761, with its RTP listener on UDP 0.0.0.0:16000.
- Existing Qwen3-TTS worker remains running as PID 214021. The project voice configuration remains qwen-fast, model Qwen3-TTS-0.6B-CustomVoice, speaker Serena, language Russian. No voice model was downloaded or replaced.
- Faster-Whisper remains the existing STT engine configured by the bridge.
- The already-configured Hermes provider in ~/.hermes/config.yaml selects custom:unsloth-qwen-160k, model Qwen3.5-9B-Q4_K_M; the model file already existed at ~/.hermes/models/Qwen3.5-9B-Q4_K_M.gguf.

### Qwen 9B server restored
- Started the existing Unsloth-built llama-server binary from /home/oleg/.unsloth/llama.cpp/build/bin/llama-server.
- Model: /home/oleg/.hermes/models/Qwen3.5-9B-Q4_K_M.gguf.
- OpenAI-compatible endpoint: http://127.0.0.1:8888/v1.
- Runtime context: 32,768 tokens; one parallel slot; Flash Attention enabled; Q8_0 K/V cache; GPU offload enabled.
- Log: /home/oleg/.hermes/logs/qwen35-9b-gsm.log.
- PID at verification: 224606. The endpoint /v1/models returned Qwen3.5-9B-Q4_K_M.
- The first attempt at 160,000 runtime context loaded and answered warm-up requests, but later hit CUDA out-of-memory while the Qwen TTS worker was also resident on the 12 GB RTX 3060. The runtime context was therefore reduced to 32,768 so Qwen 9B and the existing TTS worker can coexist. This does not change the model file or the main Hermes configuration's declared context; it is the active server runtime limit and should be kept in mind if a future request grows beyond 32K tokens.
- At verification, combined GPU allocation was approximately 9.15 GiB of 12 GiB with the Qwen server, TTS worker and bridge active.

### Hermes API verification
- Read the API credential from the existing local bridge configuration without printing or recording it.
- An authenticated POST /v1/chat/completions to the existing Hermes Gateway using model alias hermes-agent returned HTTP 200 in approximately 1.71 seconds.
- The response was a short Russian sentence generated through the configured Hermes default model/provider. The default model/provider settings were confirmed as Qwen3.5-9B via custom:unsloth-qwen-160k.
- The bridge's existing API credential was accepted; no credential was changed or added.

### Current verification and remaining acceptance test
- Confirmed listeners: ARI 127.0.0.1:8088, Hermes 127.0.0.1:8642, Qwen 9B 127.0.0.1:8888, bridge RTP UDP 0.0.0.0:16000.
- Confirmed Asterisk, Hermes Gateway, bridge, Qwen TTS worker and Qwen 9B server processes are running together.
- The previously user-confirmed GSM dialplan route enters Stasis(hermes).
- No Asterisk, main Hermes Gateway, or existing bridge process was restarted during this model switch.
- NOT YET VERIFIED: a fresh end-to-end GSM call after switching the live model to Qwen 9B. The next acceptance test is one incoming call: confirm Russian speech transcription, Qwen 9B answer, and audible Serena TTS response. Do not mark the telephone loop fully accepted until that call succeeds.
