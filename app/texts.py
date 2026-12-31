"""Every text of the app in English, Polish, Ukrainian and Russian."""

import locale
import sys

LANGS = {"en": "English", "pl": "Polski", "uk": "Українська", "ru": "Русский"}
_ORDER = tuple(LANGS)
_current = "en"


def set_language(code):
    global _current
    _current = code if code in LANGS else "en"


def language():
    return _current


def system_language():
    """The language of Windows (or of the system), English if there's no translation."""
    code = ""
    if sys.platform == "win32":
        try:
            import ctypes
            code = locale.windows_locale.get(ctypes.windll.kernel32.GetUserDefaultUILanguage(), "")
        except Exception:
            pass
    code = (code or (locale.getlocale()[0] or "")).replace("-", "_").split("_")[0].lower()
    code = {"polish": "pl", "ukrainian": "uk", "russian": "ru"}.get(code, code)
    return code if code in LANGS else "en"


def t(key, **values):
    text = _T[key][_ORDER.index(_current)]
    return text.format(**values) if values else text


def all_langs(key):
    return _T[key]


# key: English, Polish, Ukrainian, Russian
_T = {
    # main screen
    "tagline": ("find clients on YouTube", "znajdź klientów na YouTube",
                "пошук клієнтів на YouTube", "поиск клиентов на YouTube"),
    "ready": ("Ready", "Gotowe do pracy", "Готово до роботи", "Готов к работе"),
    "status_search": ("Searching…", "Szukam…", "Шукаю…", "Ищу…"),
    "status_chain": ("Checking recommendations…", "Sprawdzam polecane…", "Перевіряю рекомендації…",
                     "Проверяю рекомендации…"),
    "status_stopping": ("Stopping…", "Zatrzymuję…", "Зупиняю…", "Останавливаю…"),
    "status_done": ("Done", "Zakończone", "Готово", "Готово"),
    "status_stopped": ("Stopped", "Zatrzymane", "Зупинено", "Остановлено"),
    "stat_found": ("Found", "Znalezione", "Знайдено", "Найдено"),
    "stat_found_sub": ("new channels", "nowe kanały", "нових каналів", "новых каналов"),
    "stat_checked": ("checked: {n}", "sprawdzone: {n}", "перевірено: {n}", "проверено: {n}"),
    "stat_agency": ("Agencies", "Agencje", "Агенції", "Агентства"),
    "stat_agency_sub": ("among the found", "wśród znalezionych", "серед знайдених", "среди найденных"),
    "stat_search": ("Searches", "Wyszukiwania", "Пошуки", "Поиски"),
    "stat_search_sub": ("today", "dzisiaj", "сьогодні", "сегодня"),
    "stat_chain": ("Recommended", "Polecane", "Рекомендації", "Рекомендации"),
    "stat_chain_sub": ("found through others", "znalezione przez innych", "знайдено через інших",
                       "найдено через других"),
    "stat_chain_seen": ("{a} of {b} recommend someone", "{a} z {b} kogoś poleca", "{a} з {b} когось радять",
                        "{a} из {b} кого-то советуют"),
    "stat_off": ("off", "wyłączone", "вимкнено", "выключено"),
    "now_phrase": ("Phrase", "Fraza", "Фраза", "Фраза"),
    "now_phrase_n": ("Phrase {i} of {n}", "Fraza {i} z {n}", "Фраза {i} з {n}", "Фраза {i} из {n}"),
    "now_now": ("Now", "Teraz", "Зараз", "Сейчас"),
    "now_press": ("Press ▶ to start", "Naciśnij ▶, aby zacząć", "Натисни ▶, щоб почати", "Нажми ▶, чтобы начать"),
    "now_chain": ("Checking channels recommended by the ones already found",
                  "Sprawdzam kanały polecane przez już znalezione",
                  "Перевіряю канали, які радять уже знайдені автори",
                  "Проверяю каналы, которые советуют уже найденные авторы"),
    "now_done_phrases": ("phrases done: {i} of {n}", "przeszukane frazy: {i} z {n}", "пройдено фраз: {i} з {n}",
                         "пройдено фраз: {i} из {n}"),
    "chip_idle": ("waiting", "czekam", "очікування", "ожидание"),
    "chip_search": ("search", "wyszukiwanie", "пошук", "поиск"),
    "chip_chain": ("recommendations", "polecane", "рекомендації", "рекомендации"),
    "chip_done": ("done", "gotowe", "готово", "готово"),
    "open_table": ("Open the table", "Otwórz tabelę", "Відкрити таблицю", "Открыть таблицу"),
    "hint_setup": ("Open ⚙ first: add your API key and choose the phrases",
                   "Najpierw otwórz ⚙: dodaj klucz API i wybierz frazy",
                   "Спочатку відкрий ⚙: додай API-ключ і вибери фрази",
                   "Сначала открой ⚙: добавь API-ключ и выбери фразы"),
    # settings
    "settings": ("Settings", "Ustawienia", "Налаштування", "Настройки"),
    "running_note": ("A search is running. Changes will work from the next start",
                     "Trwa wyszukiwanie. Zmiany zadziałają od następnego uruchomienia",
                     "Триває пошук. Зміни спрацюють з наступного запуску",
                     "Идёт поиск. Изменения сработают со следующего запуска"),
    "s_ui_lang": ("Language", "Język", "Мова", "Язык"),
    "s_key": ("API key", "Klucz API", "API-ключ", "API-ключ"),
    "s_key_hint": ("Your own free key for YouTube Data API v3. It's kept only on this computer, "
                   "in the “data” folder.",
                   "Twój własny, darmowy klucz do YouTube Data API v3. Jest zapisany tylko na tym komputerze, "
                   "w folderze „data”.",
                   "Твій власний безкоштовний ключ для YouTube Data API v3. Він зберігається лише на цьому "
                   "комп'ютері, у папці «data».",
                   "Твой собственный бесплатный ключ для YouTube Data API v3. Он хранится только на этом "
                   "компьютере, в папке «data»."),
    "s_key_show": ("Show", "Pokaż", "Показати", "Показать"),
    "s_key_hide": ("Hide", "Ukryj", "Сховати", "Скрыть"),
    "s_key_get": ("How to get a key", "Jak zdobyć klucz", "Як отримати ключ", "Как получить ключ"),
    "s_files": ("Files", "Pliki", "Файли", "Файлы"),
    "s_files_hint": ("Put your own files with phrases into the “phrases” folder and they'll appear in the list.",
                     "Włóż własne pliki z frazami do folderu „phrases”, a pojawią się na liście.",
                     "Поклади свої файли з фразами в папку «phrases», і вони з'являться в списку.",
                     "Положи свои файлы с фразами в папку «phrases», и они появятся в списке."),
    "s_phrases": ("Phrases", "Frazy", "Фрази", "Фразы"),
    "s_table": ("Table", "Tabela", "Таблиця", "Таблица"),
    "browse": ("Browse", "Wybierz", "Огляд", "Обзор"),
    "no_phrases": ("the “phrases” folder is empty", "folder „phrases” jest pusty", "папка «phrases» порожня",
                   "папка «phrases» пустая"),
    "s_filters": ("Filters", "Filtry", "Фільтри", "Фильтры"),
    "s_filters_hint": ("Videos per month are regular videos from the last 30 days, without Shorts and streams.",
                       "Filmy w miesiącu to zwykłe filmy z ostatnich 30 dni, bez Shorts i transmisji.",
                       "Відео на місяць — це звичайні відео за останні 30 днів, без Shorts і стримів.",
                       "Видео в месяц — это обычные видео за последние 30 дней, без Shorts и стримов."),
    "f_min": ("Subscribers from", "Subskrybenci od", "Підписників від", "Подписчиков от"),
    "f_max": ("to (0: no limit)", "do (0: bez limitu)", "до (0: без межі)", "до (0: без предела)"),
    "f_videos": ("Videos per month from", "Filmy w miesiącu od", "Відео на місяць від", "Видео в месяц от"),
    "f_days": ("Search the last, days", "Szukaj z ostatnich dni", "Шукати за останні, днів",
               "Искать за последние, дней"),
    "s_langs": ("Channel languages", "Języki kanałów", "Мови каналів", "Языки каналов"),
    "s_countries": ("Countries to skip", "Pomijane kraje", "Країни, які пропускати", "Страны, которые пропускать"),
    "s_countries_hint": ("For places you don't work with. Two-letter codes with commas, for example: US, CA. "
                         "Leave it empty to search everywhere.",
                         "Dla miejsc, z którymi nie pracujesz. Dwuliterowe kody po przecinku, na przykład: US, CA. "
                         "Zostaw puste, aby szukać wszędzie.",
                         "Для місць, з якими ти не працюєш. Дволітерні коди через кому, наприклад: US, CA. "
                         "Залиш порожнім, щоб шукати всюди.",
                         "Для мест, с которыми ты не работаешь. Двухбуквенные коды через запятую, например: US, CA. "
                         "Оставь пустым, чтобы искать везде."),
    "s_chain": ("Recommended channels", "Polecane kanały", "Рекомендовані канали", "Рекомендованные каналы"),
    "s_chain_hint": ("Many authors show other channels on their page. The app checks them with the same filters. "
                     "It doesn't use up searches, so it keeps working when they run out for the day.",
                     "Wielu autorów pokazuje na swojej stronie inne kanały. Program sprawdza je tymi samymi filtrami. "
                     "Nie zużywa to wyszukiwań, więc działa dalej, gdy skończą się na dziś.",
                     "Багато авторів показують на своїй сторінці інші канали. Програма перевіряє їх тими самими "
                     "фільтрами. Пошуки на це не витрачаються, тож усе працює й тоді, коли вони на сьогодні закінчились.",
                     "Многие авторы показывают на своей странице другие каналы. Программа проверяет их теми же "
                     "фильтрами. Поиски на это не тратятся, поэтому всё работает и тогда, когда они на сегодня "
                     "закончились."),
    "s_chain_on": ("Check recommended channels", "Sprawdzaj polecane kanały", "Перевіряти рекомендовані канали",
                   "Проверять рекомендованные каналы"),
    "s_contacted": ("Already contacted", "Już napisane", "Уже написано", "Уже написал"),
    "s_contacted_hint": ("Put a list of people you've already written to into the “already-contacted” folder "
                         "(Excel, CSV or TXT). Their emails and channels won't come up again.",
                         "Włóż listę osób, do których już napisano, do folderu „already-contacted” "
                         "(Excel, CSV lub TXT). Ich adresy i kanały nie pojawią się ponownie.",
                         "Поклади список тих, кому вже написано, у папку «already-contacted» (Excel, CSV або TXT). "
                         "Їхні пошти й канали більше не трапляться.",
                         "Положи список тех, кому уже написал, в папку «already-contacted» (Excel, CSV или TXT). "
                         "Их почты и каналы больше не попадутся."),
    "folder_empty": ("The folder is empty", "Folder jest pusty", "Папка порожня", "Папка пустая"),
    "open_folder": ("Open the folder", "Otwórz folder", "Відкрити папку", "Открыть папку"),
    "refresh": ("Refresh", "Odśwież", "Оновити", "Обновить"),
    "s_done": ("Finished phrases", "Przeszukane frazy", "Пройдені фрази", "Пройденные фразы"),
    "s_done_hint": ("Skipping them saves searches. Reset the list to go through the same file again.",
                    "Pomijanie ich oszczędza wyszukiwania. Wyczyść listę, aby przejść ten sam plik od nowa.",
                    "Їх пропуск заощаджує пошуки. Скинь список, щоб пройти той самий файл ще раз.",
                    "Их пропуск экономит поиски. Сбрось список, чтобы пройти тот же файл ещё раз."),
    "s_done_skip": ("Skip finished phrases", "Pomijaj przeszukane frazy", "Пропускати пройдені фрази",
                    "Пропускать пройденные фразы"),
    "s_done_reset": ("Reset the list", "Wyczyść listę", "Скинути список", "Сбросить список"),
    "ask_reset": ("Forget which phrases are finished?", "Zapomnieć, które frazy są przeszukane?",
                  "Забути, які фрази вже пройдено?", "Забыть, какие фразы уже пройдены?"),
    "ask_exit": ("A search is running. Stop it and close the app? Everything found is saved.",
                 "Trwa wyszukiwanie. Zatrzymać je i zamknąć program? Wszystko, co znaleziono, jest zapisane.",
                 "Триває пошук. Зупинити його й закрити програму? Усе знайдене збережено.",
                 "Идёт поиск. Остановить его и закрыть программу? Всё найденное сохранено."),
    "paste": ("Paste", "Wklej", "Вставити", "Вставить"),
    "copy": ("Copy", "Kopiuj", "Копіювати", "Копировать"),
    "cut": ("Cut", "Wytnij", "Вирізати", "Вырезать"),
    "select_all": ("Select all", "Zaznacz wszystko", "Виділити все", "Выделить всё"),
    # messages before the start
    "need_key": ("Add your API key: ⚙ → API key.", "Dodaj klucz API: ⚙ → Klucz API.",
                 "Додай API-ключ: ⚙ → API-ключ.", "Добавь API-ключ: ⚙ → API-ключ."),
    "need_phrases": ("Choose a file with phrases: ⚙ → Files.", "Wybierz plik z frazami: ⚙ → Pliki.",
                     "Вибери файл із фразами: ⚙ → Файли.", "Выбери файл с фразами: ⚙ → Файлы."),
    "need_numbers": ("Filters need whole numbers.", "W filtrach muszą być liczby całkowite.",
                     "У фільтрах мають бути цілі числа.", "В фильтрах должны быть целые числа."),
    "need_langs": ("Choose at least one channel language in ⚙.", "Wybierz w ⚙ co najmniej jeden język kanałów.",
                   "Вибери в ⚙ хоча б одну мову каналів.", "Выбери в ⚙ хотя бы один язык каналов."),
    "no_table_yet": ("There's no table yet. It appears after the first channel is found.",
                     "Nie ma jeszcze tabeli. Pojawi się po znalezieniu pierwszego kanału.",
                     "Таблиці ще немає. Вона з'явиться після першого знайденого каналу.",
                     "Таблицы ещё нет. Она появится после первого найденного канала."),
    # log
    "log_hello": ("Hi! Your key and files are in ⚙. The yellow button starts the search.",
                  "Cześć! Klucz i pliki są w ⚙. Żółty przycisk uruchamia wyszukiwanie.",
                  "Привіт! Ключ і файли — у ⚙. Жовта кнопка запускає пошук.",
                  "Привет! Ключ и файлы — в ⚙. Жёлтая кнопка запускает поиск."),
    "log_phrases": ("Phrases in the file: {n}", "Frazy w pliku: {n}", "Фраз у файлі: {n}", "Фраз в файле: {n}"),
    "log_in_table": ("Already in the table, skipping: {n}", "Już w tabeli, pomijam: {n}",
                     "Уже в таблиці, пропускаю: {n}", "Уже в таблице, пропускаю: {n}"),
    "log_contacted": ("From {file}: emails {emails}, channels {ids}", "Z pliku {file}: adresy {emails}, kanały {ids}",
                      "З файлу {file}: пошт {emails}, каналів {ids}", "Из файла {file}: почт {emails}, каналов {ids}"),
    "log_file_failed": ("Couldn't read {file}, skipping it", "Nie udało się odczytać {file}, pomijam",
                        "Не вдалося прочитати {file}, пропускаю", "Не удалось прочитать {file}, пропускаю"),
    "log_skip_done": ("Finished phrases skipped: {n}. Left: {left}", "Pominięte przeszukane frazy: {n}. Zostało: {left}",
                      "Пропускаю пройдені фрази: {n}. Залишилось: {left}",
                      "Пропускаю пройденные фразы: {n}. Осталось: {left}"),
    "log_all_done": ("All phrases in this file are finished. Add new ones or reset the list in ⚙.",
                     "Wszystkie frazy z tego pliku są przeszukane. Dodaj nowe albo wyczyść listę w ⚙.",
                     "Усі фрази з цього файлу пройдено. Додай нові або скинь список у ⚙.",
                     "Все фразы из этого файла пройдены. Добавь новые или сбрось список в ⚙."),
    "log_searches_out": ("Today's searches are used up. New ones come at {time}.",
                         "Dzisiejsze wyszukiwania się skończyły. Nowe będą o {time}.",
                         "Пошуки на сьогодні закінчились. Нові з'являться о {time}.",
                         "Поиски на сегодня закончились. Новые появятся в {time}."),
    "log_quota_out": ("YouTube's daily limit is used up. Start again after {time} and the search will go on "
                      "from the same place.",
                      "Dzienny limit YouTube się skończył. Uruchom ponownie po {time}, a wyszukiwanie ruszy "
                      "od tego samego miejsca.",
                      "Денний ліміт YouTube закінчився. Запусти знову після {time}, і пошук піде з того самого місця.",
                      "Дневной лимит YouTube закончился. Запусти снова после {time}, и поиск пойдёт с того же места."),
    "log_phrase_failed": ("{e} I'll come back to this phrase next time.", "{e} Wrócę do tej frazy następnym razem.",
                          "{e} До цієї фрази повернуся наступного разу.",
                          "{e} К этой фразе вернусь в следующий раз."),
    "log_phrase_result": ("new channels: {n}", "nowe kanały: {n}", "нових каналів: {n}", "новых каналов: {n}"),
    "log_channel_failed": ("Skipping: {e}", "Pomijam: {e}", "Пропускаю: {e}", "Пропускаю: {e}"),
    "log_found": ("✓ {title} · subscribers: {subs} · videos per month: {n} · {email}",
                  "✓ {title} · subskrybenci: {subs} · filmy w miesiącu: {n} · {email}",
                  "✓ {title} · підписників: {subs} · відео на місяць: {n} · {email}",
                  "✓ {title} · подписчиков: {subs} · видео в месяц: {n} · {email}"),
    "agency_tag": ("agency", "agencja", "агенція", "агентство"),
    "log_chain_start": ("Now checking recommended channels.", "Teraz sprawdzam polecane kanały.",
                        "Тепер перевіряю рекомендовані канали.", "Теперь проверяю рекомендованные каналы."),
    "log_chain_found": ("{title} recommends new channels: {n}", "{title} poleca nowe kanały: {n}",
                        "{title} радить нових каналів: {n}", "{title} советует новых каналов: {n}"),
    "log_chain_end": ("No more recommendations to check.", "Nie ma więcej polecanych do sprawdzenia.",
                      "Рекомендацій для перевірки більше немає.", "Рекомендаций для проверки больше нет."),
    "log_stopped": ("Stopped.", "Zatrzymano.", "Зупинено.", "Остановлено."),
    "log_table_busy": ("The table is open in another program. I'll save it when you close it, nothing is lost.",
                       "Tabela jest otwarta w innym programie. Zapiszę ją, gdy ją zamkniesz, nic nie zginie.",
                       "Таблицю відкрито в іншій програмі. Збережу, коли закриєш, нічого не пропаде.",
                       "Таблица открыта в другой программе. Сохраню, когда закроешь, ничего не пропадёт."),
    "log_table_copy": ("The table is open in another program, so I saved a copy: {path}",
                       "Tabela jest otwarta w innym programie, więc zapisałem kopię: {path}",
                       "Таблицю відкрито в іншій програмі, тому я зберіг копію: {path}",
                       "Таблица открыта в другой программе, поэтому я сохранил копию: {path}"),
    "log_table_failed": ("Couldn't save the table. Close it and start the search again.",
                         "Nie udało się zapisać tabeli. Zamknij ją i uruchom wyszukiwanie ponownie.",
                         "Не вдалося зберегти таблицю. Закрий її та запусти пошук знову.",
                         "Не удалось сохранить таблицу. Закрой её и запусти поиск снова."),
    "log_done": ("Done. New channels: {found}, through recommendations: {chain}, agencies: {agency}. "
                 "Searches today: {used}/{cap}.",
                 "Gotowe. Nowe kanały: {found}, z polecanych: {chain}, agencje: {agency}. "
                 "Wyszukiwania dzisiaj: {used}/{cap}.",
                 "Готово. Нових каналів: {found}, через рекомендації: {chain}, агенцій: {agency}. "
                 "Пошуків сьогодні: {used}/{cap}.",
                 "Готово. Новых каналов: {found}, через рекомендации: {chain}, агентств: {agency}. "
                 "Поисков сегодня: {used}/{cap}."),
    "log_reset": ("The list of finished phrases is empty now.", "Lista przeszukanych fraz jest teraz pusta.",
                  "Список пройдених фраз очищено.", "Список пройденных фраз очищен."),
    "log_network": ("No connection ({e}). Trying again in {s} s…", "Brak połączenia ({e}). Ponowię za {s} s…",
                    "Немає зв'язку ({e}). Повторю за {s} с…", "Нет связи ({e}). Повторю через {s} с…"),
    "log_rate": ("YouTube asks to slow down, waiting {s} s…", "YouTube prosi, żeby zwolnić, czekam {s} s…",
                 "YouTube просить пригальмувати, чекаю {s} с…", "YouTube просит притормозить, жду {s} с…"),
    "err": ("Error: {e}", "Błąd: {e}", "Помилка: {e}", "Ошибка: {e}"),
    "err_network": ("No connection to YouTube: {e}", "Brak połączenia z YouTube: {e}",
                    "Немає зв'язку з YouTube: {e}", "Нет связи с YouTube: {e}"),
    "err_rate": ("YouTube asks to slow down.", "YouTube prosi, żeby zwolnić.", "YouTube просить пригальмувати.",
                 "YouTube просит притормозить."),
    "err_key": ("The API key doesn't work. Check that you copied it in full: ⚙ → API key.",
                "Klucz API nie działa. Sprawdź, czy skopiowano go w całości: ⚙ → Klucz API.",
                "API-ключ не працює. Перевір, чи скопіював його повністю: ⚙ → API-ключ.",
                "API-ключ не работает. Проверь, что скопировал его полностью: ⚙ → API-ключ."),
    "err_not_enabled": ("YouTube Data API v3 isn't enabled in your Google Cloud project. Enable it there and wait "
                        "a couple of minutes.",
                        "YouTube Data API v3 nie jest włączone w Twoim projekcie Google Cloud. Włącz je tam "
                        "i odczekaj kilka minut.",
                        "У твоєму проєкті Google Cloud не ввімкнено YouTube Data API v3. Увімкни його там "
                        "і зачекай пару хвилин.",
                        "В твоём проекте Google Cloud не включён YouTube Data API v3. Включи его там "
                        "и подожди пару минут."),
    "err_server": ("YouTube doesn't answer (error {status}).", "YouTube nie odpowiada (błąd {status}).",
                   "YouTube не відповідає (помилка {status}).", "YouTube не отвечает (ошибка {status})."),
    "err_table_header": ("The first row of the table has no headings I know (Channel, Email, Link).",
                         "W pierwszym wierszu tabeli nie ma znanych nagłówków (Kanał, E-mail, Link).",
                         "У першому рядку таблиці немає знайомих заголовків (Канал, Пошта, Посилання).",
                         "В первой строке таблицы нет знакомых заголовков (Канал, Почта, Ссылка)."),
    "err_phrases": ("Couldn't read the file with phrases.", "Nie udało się odczytać pliku z frazami.",
                    "Не вдалося прочитати файл із фразами.", "Не удалось прочитать файл с фразами."),
    # table
    "col_num": ("№", "Nr", "№", "№"),
    "col_name": ("Channel", "Kanał", "Канал", "Канал"),
    "col_country": ("Country", "Kraj", "Країна", "Страна"),
    "col_lang": ("Language", "Język", "Мова", "Язык"),
    "col_subs": ("Subscribers", "Subskrybenci", "Підписників", "Подписчиков"),
    "col_email": ("Email", "E-mail", "Пошта", "Почта"),
    "col_agency": ("Agency", "Agencja", "Агенція", "Агентство"),
    "col_other_emails": ("Other emails", "Inne adresy", "Інші пошти", "Другие почты"),
    "col_source": ("Found by", "Źródło", "Джерело", "Источник"),
    "col_link": ("Link", "Link", "Посилання", "Ссылка"),
    "table_date": ("Found {date}", "Znalezione {date}", "Знайдено {date}", "Найдено {date}"),
    "yes": ("yes", "tak", "так", "да"),
    "your_table": ("your table", "Twoja tabela", "твоя таблиця", "твоя таблица"),
    "chain_source": ("recommended by {title}", "poleca: {title}", "радить {title}", "советует {title}"),
    # channel languages
    "lang_en": ("English", "angielski", "англійська", "английский"),
    "lang_pl": ("Polish", "polski", "польська", "польский"),
    "lang_uk": ("Ukrainian", "ukraiński", "українська", "украинский"),
    "lang_ru": ("Russian", "rosyjski", "російська", "русский"),
    "lang_es": ("Spanish", "hiszpański", "іспанська", "испанский"),
    "lang_de": ("German", "niemiecki", "німецька", "немецкий"),
    "lang_fr": ("French", "francuski", "французька", "французский"),
    "lang_it": ("Italian", "włoski", "італійська", "итальянский"),
    "lang_pt": ("Portuguese", "portugalski", "португальська", "португальский"),
    "lang_other": ("other", "inny", "інша", "другой"),
}
