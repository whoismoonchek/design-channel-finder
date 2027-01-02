![design-channel-finder](docs/images/banner.webp)

[English](README.md) | Русский

**design-channel-finder — небольшая программа для Windows, которая находит YouTube-каналы по твоим фразам и складывает их в таблицу вместе с открытой рабочей почтой.** Она для дизайнеров на фрилансе, которые делают обложки для видео, шапки каналов и баннеры и сами ищут новых клиентов.

<img src="docs/images/screenshot-ru.png" width="700" alt="Поиск в Channel Finder">

## Что умеет

- **Ищет по твоим фразам.** Ты пишешь, о чём снимают твои клиенты, по одной фразе в строке.
- **Оставляет только подходящие каналы.** Фильтры: подписчики, видео в месяц без Shorts, язык и страна.
- **Берёт только настоящие почты.** Адрес должен быть написан в описании канала. Сама программа ничего не придумывает.
- **Отмечает агентства.** Сразу видно, когда письмо попадёт к менеджеру, а не к автору.
- **Смотрит рекомендованные каналы.** Авторы показывают на своей странице другие каналы, программа проверяет и их.
- **Не повторяется.** Пропускает всех, кто уже есть в таблице и в твоих списках тех, кому ты писал.
- **Четыре языка.** Английский, польский, украинский и русский. Программа открывается на языке Windows, поменять его можно в настройках.

## Как начать

Нужны Windows, [Python 3.9 или новее](https://www.python.org/downloads/) и бесплатный API-ключ YouTube. Когда ставишь Python, отметь галочку **Add python.exe to PATH**.

1. Нажми на этой странице **Code → Download ZIP** и распакуй архив в любую папку.
2. Запусти `Start_Channel_Finder.bat`. Первый запуск занимает около минуты.
3. Нажми **⚙** и вставь ключ.
4. Вернись и нажми жёлтую кнопку. Программа попробует фразы из примера.

Таблица сохраняется в `results/channels.xlsx`. Пока идёт поиск, не держи её открытой в Excel.

Windows может предупредить о файле из интернета. Он короткий: открой его в Блокноте и посмотри, что он делает, прежде чем запускать.

## Как получить ключ

Это бесплатно, нужен только аккаунт Google.

1. Открой [Google Cloud Console](https://console.cloud.google.com/) и создай проект.
2. Найди [YouTube Data API v3](https://console.cloud.google.com/apis/library/youtube.googleapis.com) и нажми **Enable**.
3. Перейди в **APIs & Services → Credentials → Create credentials → API key**.
4. В настройках ключа разреши только YouTube Data API v3 и сохрани.

Никому не показывай ключ. Если он куда-то попал, удали его на той же странице и создай новый.

## Настрой под себя

**Фразы.** Положи свой файл в папку `phrases` и выбери его в ⚙. В TXT пиши по одной фразе в строке. В CSV можно добавить язык и тему, как в [`phrases/example.csv`](phrases/example.csv):

```
phrase;lang;topic
budget travel tips;en;travel
```

Фразы, похожие на название видео, работают лучше, чем отдельные слова.

**Те, кому ты уже писал.** Положи любой файл Excel, CSV или TXT с их почтами или ссылками на каналы в папку `already-contacted`. Программа прочитает все файлы оттуда.

## Приватность

У программы нет сервера и статистики. Она обращается только к YouTube API.

| Папка | Что внутри |
|---|---|
| `data` | Твой API-ключ и прогресс |
| `results` | Таблица с каналами |
| `already-contacted` | Твои списки |

Всё это остаётся на твоём компьютере. Git пропускает эти папки и твои фразы, поэтому случайно в репозиторий они не попадут.

## Что стоит знать

- **Программа находит людей, но не пишет им.** Почта в описании канала — это всё равно чьи-то личные данные. Во многих странах, в том числе в ЕС, рекламные письма без согласия ограничены, поэтому проверь правила там, где живёшь ты и клиент. Пиши одно личное письмо, а не рассылку, и не пиши снова, если тебя об этом попросили.
- **100 поисков в день.** Это лимит YouTube, одна фраза тратит один поиск. На рекомендованные каналы поиски не тратятся. Программа сама остановится, а на следующий день продолжит с того же места.
- **Один человек — один проект.** Правила YouTube не разрешают заводить лишние проекты и ключи, чтобы обойти лимит.
- **Данные устаревают.** По правилам YouTube данные из его API можно хранить до 30 дней. Потом удали старые строки или проверь их заново.
- Язык определяется по описанию канала, поэтому иногда программа ошибается.
- Некоторые авторы прячут почту за кнопкой на YouTube. Такие адреса программа не видит.

## Если что-то не так

| Что видишь | Что делать |
|---|---|
| Python is not installed | Установи Python и отметь **Add python.exe to PATH**. Если он уже стоит, запусти установщик ещё раз и выбери **Modify** |
| API-ключ не работает | Скопируй его ещё раз целиком, без пробелов |
| Не включён YouTube Data API v3 | Сделай шаг 2 из раздела [Как получить ключ](#как-получить-ключ) и подожди пару минут |
| Ничего не находится | Уменьши в фильтрах число подписчиков или видео и добавь языки |
| Таблица открыта в другой программе | Закрой её в Excel. Ничего не пропадёт |

Для разработчиков: `python -m unittest discover tests` проверяет поиск без ключа и без интернета.

## Кто это сделал

Я [whoismoonchek](https://github.com/whoismoonchek), графический дизайнер. Я сделал эту программу с помощью ИИ, чтобы меньше времени искать клиентов и больше заниматься дизайном.

Это неофициальный проект. YouTube и Google его не делали и не одобряли. YouTube — товарный знак Google LLC.

## Другие мои инструменты

Небольшие бесплатные инструменты для дизайнеров. Все они есть в [моём профиле](https://github.com/whoismoonchek).

| | Проект | Что делает |
|---|---|---|
| <img src="https://raw.githubusercontent.com/whoismoonchek/whoismoonchek/main/assets/icons/design-jobs-radar.png" width="40" alt=""> | **[design-jobs-radar](https://github.com/whoismoonchek/design-jobs-radar/blob/main/README.ru.md)** | Telegram-бот: ищет свежие вакансии графического дизайнера в Польше и сравнивает их с твоими навыками |
| <img src="https://raw.githubusercontent.com/whoismoonchek/whoismoonchek/main/assets/icons/design-trends-radar.png" width="40" alt=""> | **[design-trends-radar](https://github.com/whoismoonchek/design-trends-radar/blob/main/README.ru.md)** | Telegram-бот: собирает главное за неделю в дизайне |
| <img src="https://raw.githubusercontent.com/whoismoonchek/whoismoonchek/main/assets/icons/design-channel-finder.png" width="40" alt=""> | **[design-channel-finder](https://github.com/whoismoonchek/design-channel-finder/blob/main/README.ru.md)** | Программа для Windows: находит YouTube-каналы, которым может пригодиться дизайнер, и их рабочую почту |
| <img src="https://raw.githubusercontent.com/whoismoonchek/whoismoonchek/main/assets/icons/clienttime.png" width="40" alt=""> | **[clienttime](https://github.com/whoismoonchek/clienttime/blob/main/README.ru.md)** | Программа для Windows: показывает, сколько времени у каждого клиента |
| <img src="https://raw.githubusercontent.com/whoismoonchek/whoismoonchek/main/assets/icons/chat-folders-for-gemini.png" width="40" alt=""> | **[chat-folders-for-gemini](https://github.com/whoismoonchek/chat-folders-for-gemini/blob/main/README.ru.md)** | Расширение для Firefox: папки для чатов Gemini |

[Лицензия MIT](LICENSE)
