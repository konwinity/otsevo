// Otsevo feed UI. No external requests: reads ./data/*.json produced by collector/collect.py.
// All external text goes through textContent; links are accepted only with https://.
(function () {
  'use strict';

  // ---------------------------------------------------------------- i18n
  var I18N = {
    ru: {
      skip: 'К содержимому', nav_feed: 'Лента', nav_about: 'Как это работает', nav_legal: 'Правила', free: 'бесплатно',
      h1: 'Отсеиваем шум — оставляем факты',
      lead: 'Крипта и акции США: листинги, делистинги, взломы, остановки торгов, SEC и центробанки. У каждой записи — ссылка на оригинал.',
      intro_1: 'Основная лента — только официальные источники', intro_2: 'Бесплатно и без рекламы',
      gate_h: 'Войдите, чтобы открыть ленту', gate_btn: 'Открыть ленту бесплатно', gate_p: 'Код на почту, без пароля. Без рассылок. Аккаунт можно удалить в любой момент.', gate_more: '+{n} событий за 7 дней — откроются после входа', land_live: 'Обновлено {ago}', land_src: 'работают {ok} из {n} источников', land_orig: 'Оригинал ↗', land_stat_24: 'событий за сутки', land_stat_7: 'событий за 7 дней', land_stat_src: 'источников проверяем', land_what_h: 'Что в ленте', land_f1_h: 'Листинги и делистинги', land_f1: 'Binance, Coinbase, Upbit, OKX, Kraken и другие биржи.', land_f2_h: 'Взломы и депеги', land_f2: 'Взломы DeFi и отвязка стейблкоинов — по данным DefiLlama.', land_f3_h: 'Акции США', land_f3: 'Остановки торгов Nasdaq и NYSE, отчёты SEC 8-K.', land_f4_h: 'Регуляторы и ЦБ', land_f4: 'США, ЕС, Британия, Швейцария, Япония, Гонконг, Канада и другие.', land_f5_h: 'Ваши тикеры', land_f5: 'Свой список тикеров на всех устройствах.', land_f6_h: 'Контекст без прогнозов', land_f6: 'К чему обычно приводят такие события. Без советов.', land_faq_h: 'Вопросы', land_q1: 'Это бесплатно?', land_a1: 'Да. Поддержка добровольная и ничего дополнительно не открывает.', land_q2: 'Зачем входить?', land_a2: 'Вход открывает ленту, фильтры и синхронизацию списка. RSS и календарь доступны без входа.', land_q3: 'Откуда данные?', land_a3: 'С сайтов и API бирж, SEC, Nasdaq, NYSE, регуляторов и центробанков; взломы и депеги — от DefiLlama. У каждой записи есть ссылка на источник.', land_q4: 'Это инвестиционный совет?', land_a4: 'Нет. Это не инвестиционная рекомендация: решения принимаете вы.', land_open: 'Без входа доступны:', land_rss: 'RSS-лента', land_ics: 'календарь заседаний ЦБ (.ics)', land_contact_h: 'Контакт', land_contact: 'Вопросы, ошибки и предложения:', gate_1: 'Листинги, делистинги, взломы и остановки торгов — из официальных источников', gate_2: 'Важное за 14 дней на одной странице', gate_3: '«Мой список» тикеров на всех ваших устройствах', intro_3: 'Важное за 14 дней — на первой вкладке', intro_nr: 'Не инвестиционная рекомендация.', intro_tour: 'Как читать карточки', intro_close: 'Скрыть', filters: 'Фильтры',
      since: 'С прошлого визита: новых событий — {n}, из них важных — {m}.', since_show: 'Показать новые', retry: 'Повторить', share: 'Поделиться', share_text: 'через Отсево, не инвестиционная рекомендация', reset_f: 'Сбросить фильтры',
      loading: 'Загружаем данные…', load_error: 'Не удалось загрузить данные. Проверьте соединение. Страница сама попробует ещё раз через 5 минут.',
      dir_all: 'Любое направление', dir_hint: 'Правило по типу события, не прогноз и не совет', dirf_up: '↑ Рост', dirf_down: '↓ Падение', dirf_move: '↕ Резкий ход', dir_label: 'Типичная реакция цены на такие события', tab_main: 'Важное', main_note: 'Самое значимое за 14 дней (важность 90+). Важность и стрелка — правило по типу события, не прогноз и не совет.', main_empty: 'За 14 дней особо крупных событий не было. Остальное — во вкладке «Всё подряд».', imp: 'Важность ', dir_down: '↓ обычно вниз', dir_up: '↑ обычно вверх', dir_move: '↕ возможен резкий ход', tr_toggle: 'Перевод заголовков', tr_label: 'Перевод: ', tr_unsupported: 'Перевод делает сам браузер на вашем устройстве, без отправки текста на сервер. Он работает в Chrome 138+ на компьютере; в этом браузере пока недоступен.', tr_wait: 'перевожу…', tab_feed: 'Всё подряд', tab_market: 'Объёмы и цены', tab_calendar: 'Заседания ЦБ', tab_sources: 'Источники', tab_buzz: 'СМИ пишут', buzz_note: 'Это не официальные данные. Здесь новости СМИ и публичных Telegram-каналов, которые одновременно, в пределах 36 часов, написали минимум {min} независимых издания. Одна новость в одном месте сюда не попадает. Если появилась официальная запись (биржа, регулятор, SEC), она указана под новостью. Совпадение заголовков ищет алгоритм, он может ошибаться: проверяйте по ссылкам.', buzz_empty: 'Пока нет новостей, о которых пишут хотя бы два независимых издания. Официальные события — во вкладке «Всё подряд».', buzz_n: 'Независимых источников: {n}', buzz_conf: 'Есть официальная запись: ', buzz_unconf: 'Официального подтверждения пока нет', buzz_src_h: 'Неофициальные источники раздела «СМИ пишут»', buzz_src_note: 'Эти источники не попадают в основную ленту. Их заголовки используются только в разделе «СМИ пишут».', buzz_tg: 'Telegram',
      search_ph: 'Поиск: тикер ($BTC — точно), компания, биржа, слова…', search_label: 'Поиск по ленте', kind_label: 'Тип события',
      reset: 'Сбросить', my_list: 'Мой список:', add: 'Добавить', add_label: 'Добавить тикер в список',
      only_watch: 'Только мой список', watch_only: 'Показать только мой список', watch_only_on: 'Показан только мой список', main_empty_watch: 'По тикерам из вашего списка важных событий за 14 дней нет. Отключите «Показан только мой список», чтобы увидеть все.', show_insider: 'Показывать Форму 4 (сделки инсайдеров)', only_new: 'Только новое',
      watch_note: 'Список тикеров хранится в вашем аккаунте и одинаков на всех ваших устройствах. Отметка «новое» снимается кнопкой «Отметить прочитанным» или сама, если вы пробыли на сайте пару минут. Записи из списка подсвечиваются и показываются всегда, включая Форму 4. Блок «К чему может привести» — общий типовой сценарий для такого вида событий, а не прогноз и не инвестиционный совет.',
      watch_full: 'В списке уже 50 тикеров: удалите лишние.', mark_read: 'Отметить прочитанным', marked: 'Отмечено как прочитанное', since_w: 'Из вашего списка: {w}.', added: 'Добавлено в список: {v}', welcome: 'Вы вошли. Лента открыта.', popular: 'Популярные:', gate_prev: 'Сейчас в ленте', shared_h: 'Вам прислали событие', shared_cta: 'Войдите, чтобы видеть всю ленту', shared_gone: 'Этого события уже нет в ленте: записи хранятся 14 дней.', rel_m: ' мин', rel_h: ' ч', stale_warn: ' Обновление задерживается.',
      asset_back: '← К ленте', asset_note: 'Все события по {t} за 14 дней — столько хранит лента. Не инвестиционная рекомендация.', asset_empty: 'За 14 дней событий по {t} нет.', asset_add: '+ В мой список', asset_in: '✓ В вашем списке', asset_spike: 'Всплеск объёма за час: ×{r} к медиане 7 дней', asset_open: 'Все события по тикеру', onb_h: 'Добавьте 2–3 тикера, которые вы держите или смотрите: их события будут подсвечены и всегда видны.', onb_skip: 'Пропустить', dg_h: 'За сутки:', dg_n: 'событий — {n}, важных — {m}', dg_w: 'по вашему списку — {w}', dg_cal: 'ближайшее заседание: {e}, {d}', ics: 'Добавить в свой календарь (.ics)', ics_note: 'Файл можно импортировать или подписаться на ссылку — тогда даты обновятся сами.', found_at: 'у нас с {t}', found_hint: 'Когда наш сборщик впервые увидел запись. Разница с временем публикации — наша задержка.', fb_err: 'Ошибка', fb_noise: 'Шум', fb_err_t: 'Сообщить: в записи ошибка', fb_noise_t: 'Сообщить: это шум, а не важное событие', fb_thanks: 'Спасибо, учтём', fb_fail: 'Не получилось отправить', top: '↑ Наверх',
      impact_more_h: 'На что смотреть:',
      impact_h: 'К чему может привести',
      more: 'Показать ещё', count: 'Событий: ', all_kinds: 'Все типы событий', remove: 'Убрать ',
      empty_watch: 'Добавьте тикер, например BTC или NVDA, и здесь останутся только ваши события.',
      empty: 'Ничего не нашлось. Сбросьте фильтры или измените запрос.',
      empty_new: 'С прошлого визита по этим условиям ничего нового. Снимите «Только новое», чтобы увидеть всю ленту.',
      src: 'Источник: ', trade_on: 'Торговать на ', quote_on: 'Котировка: ', trade_hint: 'Ссылка на страницу актива у биржи. Не реклама и не рекомендация; у ссылок нет партнёрской программы.', in_list: 'в списке', is_new: 'новое', copy_link: 'Ссылка на событие', copied: 'Ссылка скопирована', bad_ticker: 'Только латиница и цифры, до 12 символов',
      updated: 'Данные обновлены {ago} ({at}). Источников на связи: {ok} из {n}.',
      stale_all: ' Данные устарели: сборщик давно не запускался.',
      stale_src: 'Не отвечают больше суток: {list}. В ленте их последние сохранённые записи.',
      down_src: 'Сейчас не ответили: {list}. Показаны их последние сохранённые записи.',
      now: 'только что', min: ' мин назад', hour: ' ч назад', day: ' дн назад',
      st_listing: 'листинги', st_delisting: 'делистинги', st_hack: 'взломы DeFi', st_halt: 'остановки торгов в США',
      st_filing: 'важные отчёты SEC', st_reg: 'сообщения регуляторов', st_7d: ' за 7 дней',
      m_all: 'Всё', m_crypto: 'Крипта', m_us: 'Акции США', m_reg: 'Регуляторы', m_macro: 'Центробанки',
      k_listing: 'Листинги', k_delisting: 'Делистинги', k_derivatives: 'Деривативы', k_exchange: 'Новости бирж',
      k_warning: 'Предупреждения бирж', k_hack: 'Взломы', k_halt: 'Остановки торгов', k_filing: 'Отчёты SEC',
      k_insider: 'Форма 4 (инсайдеры)', k_regulator: 'Регуляторы', k_enforcement: 'Санкции и нарушения', k_macro: 'Центробанки',
      spikes_h: 'Всплески объёма за последний час',
      spikes_note: 'Объём торгов за последний завершённый час на Coinbase Exchange сравнивается с медианой за 7 дней. Отклонение (z) — сколько «типичных разбросов» от нормы; от 3 и выше — заметный всплеск. «6 ч» — то же отклонение по каждому из последних 6 часов: так видно, разовый это выброс или он держится. Это сигнал «посмотреть», а не «покупать»: объём растёт и на падении.',
      th_coin: 'Монета', th_ratio: 'Объём за час к медиане 7 дней', th_z: 'Отклонение (z)', th_hist: '6 ч', th_price: 'Цена',
      th_24: '24 ч', th_hour: 'Час (ваше время)', th_vol: 'Объём 24 ч', th_mcap: 'Капитализация',
      streak: 'держится {n} ч', top25: 'Топ-25 монет по капитализации', no_cb: 'Нет данных Coinbase.', no_cg: 'Нет данных CoinGecko.',
      snapshot: 'Срез на {at} ({ago}).',
      cal_h: 'Ближайшие заседания ФРС и ЕЦБ',
      cal_note: 'Даты берутся с официальных страниц календарей ФРС и ЕЦБ. Указан день объявления решения. Время: ФРС обычно в 20:00 по Варшаве (зимой), ЕЦБ в 14:15 по Варшаве.',
      th_date: 'Дата', th_event: 'Событие', th_in: 'Через', days: ' дн.', today: 'сегодня', no_cal: 'Нет данных календаря.',
      src_h: 'Откуда данные и всё ли работает',
      src_note: 'Если источник не ответил, в ленте остаются его последние сохранённые записи, а здесь видна ошибка. Фактов от себя мы не дописываем: подпись и блок «К чему может привести» — шаблоны по типу события, ниже всегда оригинальный заголовок и ссылка.',
      th_src: 'Источник', th_status: 'Статус', th_count: 'Получено записей', th_last: 'Последний успешный ответ', th_note: 'Примечание',
      ok: 'на связи', down: 'не отвечает', kept: 'Источник временно не отвечает, показаны последние сохранённые данные.',
      f_about: 'Как это работает', f_sources: 'Список источников', f_legal: 'Правила и конфиденциальность', f_contact: 'Контакт', f_rss: 'RSS',
      disclaimer: 'Отсево — бесплатный информационный сервис. Не инвестиционная рекомендация и не предложение купить или продать актив. Решения вы принимаете сами и на свой риск. Проверяйте важное по ссылке на первоисточник.'
    },
    pl: {
      skip: 'Przejdź do treści', nav_feed: 'Kanał', nav_about: 'Jak to działa', nav_legal: 'Zasady', free: 'za darmo',
      h1: 'Odsiewamy szum — zostawiamy fakty',
      lead: 'Krypto i akcje USA: notowania, wycofania, włamania, wstrzymania obrotu, SEC i banki centralne. Każdy wpis prowadzi do oryginału.',
      intro_1: 'Główny kanał — tylko oficjalne źródła', intro_2: 'Za darmo i bez reklam',
      gate_h: 'Zaloguj się, aby otworzyć kanał', gate_btn: 'Otwórz kanał za darmo', gate_p: 'Kod e-mailem, bez hasła. Bez newslettera. Konto usuniesz w każdej chwili.', gate_more: '+{n} zdarzeń z 7 dni — zobaczysz je po zalogowaniu', land_live: 'Zaktualizowano {ago}', land_src: 'działa {ok} z {n} źródeł', land_orig: 'Oryginał ↗', land_stat_24: 'zdarzeń w 24 h', land_stat_7: 'zdarzeń w 7 dni', land_stat_src: 'sprawdzanych źródeł', land_what_h: 'Co jest w kanale', land_f1_h: 'Notowania i wycofania', land_f1: 'Binance, Coinbase, Upbit, OKX, Kraken i inne giełdy.', land_f2_h: 'Włamania i depegi', land_f2: 'Włamania DeFi i depegi stablecoinów — według DefiLlama.', land_f3_h: 'Akcje USA', land_f3: 'Wstrzymania obrotu na Nasdaq i NYSE, raporty SEC 8-K.', land_f4_h: 'Nadzorcy i banki centralne', land_f4: 'USA, UE, Wielka Brytania, Szwajcaria, Japonia, Hongkong, Kanada i inni.', land_f5_h: 'Twoje tickery', land_f5: 'Własna lista tickerów na wszystkich urządzeniach.', land_f6_h: 'Kontekst bez prognoz', land_f6: 'Do czego zwykle prowadzą takie zdarzenia. Bez porad.', land_faq_h: 'Pytania', land_q1: 'Czy to darmowe?', land_a1: 'Tak. Wsparcie jest dobrowolne i niczego dodatkowo nie odblokowuje.', land_q2: 'Po co logowanie?', land_a2: 'Logowanie otwiera kanał, filtry i synchronizację listy. RSS i kalendarz działają bez konta.', land_q3: 'Skąd dane?', land_a3: 'Ze stron i API giełd, SEC, Nasdaq, NYSE, nadzorców i banków centralnych; włamania i depegi — z DefiLlama. Każdy wpis ma link do źródła.', land_q4: 'Czy to porada inwestycyjna?', land_a4: 'Nie. To nie jest rekomendacja inwestycyjna: decyzje podejmujesz sam.', land_open: 'Bez logowania dostępne:', land_rss: 'kanał RSS', land_ics: 'kalendarz posiedzeń banków centralnych (.ics)', land_contact_h: 'Kontakt', land_contact: 'Pytania, błędy i propozycje:', gate_1: 'Notowania, wycofania, włamania i wstrzymania obrotu — z oficjalnych źródeł', gate_2: 'Najważniejsze z 14 dni na jednej stronie', gate_3: '„Moja lista” tickerów na wszystkich urządzeniach', intro_3: 'Najważniejsze z 14 dni — w pierwszej zakładce', intro_nr: 'To nie jest rekomendacja inwestycyjna.', intro_tour: 'Jak czytać karty', intro_close: 'Ukryj', filters: 'Filtry',
      since: 'Od ostatniej wizyty: nowych zdarzeń — {n}, w tym ważnych — {m}.', since_show: 'Pokaż nowe', retry: 'Ponów', share: 'Udostępnij', share_text: 'przez Otsevo, to nie rekomendacja inwestycyjna', reset_f: 'Wyczyść filtry',
      loading: 'Ładowanie danych…', load_error: 'Nie udało się załadować danych. Sprawdź połączenie. Strona spróbuje ponownie za 5 minut.',
      dir_all: 'Dowolny kierunek', dir_hint: 'Reguła według typu zdarzenia, nie prognoza ani porada', dirf_up: '↑ Wzrost', dirf_down: '↓ Spadek', dirf_move: '↕ Gwałtowny ruch', dir_label: 'Typowa reakcja ceny na takie zdarzenia', tab_main: 'Najważniejsze', main_note: 'Najważniejsze zdarzenia z 14 dni: ocena ważności 90 i więcej. Ocena i strzałka to reguła według typu zdarzenia (np. upadłość dużej spółki lub decyzja Fed o stopach), a nie prognoza ani porada inwestycyjna.', main_empty: 'W ciągu 14 dni nie było zdarzeń o ważności 90+.', imp: 'Ważność ', dir_down: '↓ zwykle w dół', dir_up: '↑ zwykle w górę', dir_move: '↕ możliwy gwałtowny ruch', tr_toggle: 'Tłumacz tytuły', tr_label: 'Tłumaczenie: ', tr_unsupported: 'Tłumaczy sama przeglądarka na Twoim urządzeniu, bez wysyłania tekstu na serwer. Działa w Chrome 138+ na komputerze; w tej przeglądarce jest niedostępne.', tr_wait: 'tłumaczę…', tab_feed: 'Wszystko', tab_market: 'Wolumeny i ceny', tab_calendar: 'Posiedzenia banków', tab_sources: 'Źródła', tab_buzz: 'Media piszą', buzz_note: 'To nie są dane oficjalne. Tu trafiają wiadomości mediów i publicznych kanałów Telegram, o których w ciągu 36 godzin napisało co najmniej {min} niezależnych wydawców. Pojedyncza wiadomość z jednego miejsca tu nie trafia. Jeśli pojawił się oficjalny wpis (giełda, nadzorca, SEC), jest podany pod wiadomością. Podobieństwo tytułów ocenia algorytm i może się mylić: sprawdzaj w linkach.', buzz_empty: 'Teraz nie ma wiadomości, o których piszą co najmniej dwa niezależne źródła.', buzz_n: 'Niezależnych źródeł: {n}', buzz_conf: 'Jest oficjalny wpis: ', buzz_unconf: 'Brak oficjalnego potwierdzenia', buzz_src_h: 'Nieoficjalne źródła sekcji „Media piszą”', buzz_src_note: 'Te źródła nie trafiają do głównego kanału. Ich tytuły są używane tylko w sekcji „Media piszą”.', buzz_tg: 'Telegram',
      search_ph: 'Szukaj: ticker ($BTC — dokładnie), spółka, giełda, słowa…', search_label: 'Szukaj w kanale', kind_label: 'Typ zdarzenia',
      reset: 'Wyczyść', my_list: 'Moja lista:', add: 'Dodaj', add_label: 'Dodaj ticker do listy',
      only_watch: 'Tylko moja lista', watch_only: 'Pokaż tylko moją listę', watch_only_on: 'Pokazana tylko moja lista', main_empty_watch: 'Dla tickerów z Twojej listy nie było ważnych zdarzeń w ciągu 14 dni. Wyłącz „Pokazana tylko moja lista”, aby zobaczyć wszystko.', show_insider: 'Pokaż Formularz 4 (transakcje insiderów)', only_new: 'Tylko nowe',
      watch_note: 'Lista tickerów jest zapisana na Twoim koncie i jest taka sama na wszystkich urządzeniach. Znacznik „nowe” znika po kliknięciu „Oznacz jako przeczytane” albo sam, gdy spędzisz na stronie kilka minut. Wpisy z listy są podświetlane i zawsze widoczne, również Formularz 4. Blok „Co to może oznaczać” to ogólny, typowy scenariusz dla tego rodzaju zdarzeń, a nie prognoza ani porada inwestycyjna.',
      watch_full: 'Lista ma już 50 tickerów: usuń zbędne.', mark_read: 'Oznacz jako przeczytane', marked: 'Oznaczono jako przeczytane', since_w: 'Z Twojej listy: {w}.', added: 'Dodano do listy: {v}', welcome: 'Zalogowano. Kanał jest otwarty.', popular: 'Popularne:', gate_prev: 'Teraz w kanale', shared_h: 'Ktoś udostępnił Ci zdarzenie', shared_cta: 'Zaloguj się, aby zobaczyć cały kanał', shared_gone: 'Tego zdarzenia nie ma już w kanale: wpisy przechowujemy 14 dni.', rel_m: ' min', rel_h: ' godz.', stale_warn: ' Aktualizacja się opóźnia.',
      asset_back: '← Do kanału', asset_note: 'Wszystkie zdarzenia dla {t} z 14 dni — tyle przechowuje kanał. To nie jest rekomendacja inwestycyjna.', asset_empty: 'Brak zdarzeń dla {t} w ciągu 14 dni.', asset_add: '+ Do mojej listy', asset_in: '✓ Na Twojej liście', asset_spike: 'Skok wolumenu w godzinie: ×{r} mediany 7 dni', asset_open: 'Wszystkie zdarzenia tickera', onb_h: 'Dodaj 2–3 tickery, które masz lub obserwujesz: ich zdarzenia będą podświetlone i zawsze widoczne.', onb_skip: 'Pomiń', dg_h: 'Ostatnie 24 godz.:', dg_n: 'zdarzeń — {n}, ważnych — {m}', dg_w: 'z Twojej listy — {w}', dg_cal: 'najbliższe posiedzenie: {e}, {d}', ics: 'Dodaj do swojego kalendarza (.ics)', ics_note: 'Plik można zaimportować albo zasubskrybować link — wtedy daty zaktualizują się same.', found_at: 'u nas od {t}', found_hint: 'Kiedy nasz kolektor po raz pierwszy zobaczył wpis. Różnica względem publikacji to nasze opóźnienie.', fb_err: 'Błąd', fb_noise: 'Szum', fb_err_t: 'Zgłoś: we wpisie jest błąd', fb_noise_t: 'Zgłoś: to szum, a nie ważne zdarzenie', fb_thanks: 'Dzięki, weźmiemy pod uwagę', fb_fail: 'Nie udało się wysłać', top: '↑ Do góry',
      impact_more_h: 'Na co zwrócić uwagę:',
      impact_h: 'Co to może oznaczać',
      more: 'Pokaż więcej', count: 'Zdarzeń: ', all_kinds: 'Wszystkie typy', remove: 'Usuń ',
      empty_watch: 'Lista jest pusta. Dodaj ticker, np. BTC lub NVDA.',
      empty: 'Brak zdarzeń dla tych filtrów. Spróbuj je wyczyścić.',
      empty_new: 'Brak nowych zdarzeń od ostatniej wizyty dla tych warunków. Odznacz „Tylko nowe”, aby zobaczyć cały kanał.',
      src: 'Źródło: ', trade_on: 'Handel na ', quote_on: 'Notowania: ', trade_hint: 'Link do strony aktywa na giełdzie. To nie reklama ani rekomendacja; linki nie są partnerskie.', in_list: 'na liście', is_new: 'nowe', copy_link: 'Link do zdarzenia', copied: 'Link skopiowany', bad_ticker: 'Tylko litery łacińskie i cyfry, do 12 znaków',
      updated: 'Dane zaktualizowane {ago} ({at}). Działających źródeł: {ok} z {n}.',
      stale_all: ' Dane są nieaktualne: kolektor dawno nie działał.',
      stale_src: 'Nie odpowiadają od ponad doby: {list}. W kanale ich ostatnie zapisane wpisy.',
      down_src: 'Teraz nie odpowiedziały: {list}. Pokazano ostatnie zapisane wpisy.',
      now: 'przed chwilą', min: ' min temu', hour: ' godz. temu', day: ' dni temu',
      st_listing: 'notowania', st_delisting: 'wycofania', st_hack: 'włamania DeFi', st_halt: 'wstrzymania obrotu w USA',
      st_filing: 'ważne raporty SEC', st_reg: 'komunikaty nadzorców', st_7d: ' w 7 dni',
      m_all: 'Wszystko', m_crypto: 'Krypto', m_us: 'Akcje USA', m_reg: 'Nadzorcy', m_macro: 'Banki centralne',
      k_listing: 'Notowania', k_delisting: 'Wycofania', k_derivatives: 'Derywaty', k_exchange: 'Komunikaty giełd',
      k_warning: 'Ostrzeżenia giełd', k_hack: 'Włamania', k_halt: 'Wstrzymania obrotu', k_filing: 'Raporty SEC',
      k_insider: 'Formularz 4 (insiderzy)', k_regulator: 'Nadzorcy', k_enforcement: 'Kary i naruszenia', k_macro: 'Banki centralne',
      spikes_h: 'Skoki wolumenu w ostatniej godzinie',
      spikes_note: 'Wolumen z ostatniej pełnej godziny na Coinbase Exchange porównany z medianą 7 dni. Odchylenie (z) — ile „typowych rozrzutów” od normy; od 3 — wyraźny skok. „6 godz.” — to samo odchylenie dla każdej z ostatnich 6 godzin. To sygnał „sprawdź”, a nie „kupuj”: wolumen rośnie też przy spadkach.',
      th_coin: 'Token', th_ratio: 'Wolumen godz. / mediana 7 dni', th_z: 'Odchylenie (z)', th_hist: '6 godz.', th_price: 'Cena',
      th_24: '24 godz.', th_hour: 'Godzina (Twój czas)', th_vol: 'Wolumen 24 godz.', th_mcap: 'Kapitalizacja',
      streak: 'trwa {n} godz.', top25: 'Top 25 tokenów wg kapitalizacji', no_cb: 'Brak danych Coinbase.', no_cg: 'Brak danych CoinGecko.',
      snapshot: 'Stan na {at} ({ago}).',
      cal_h: 'Najbliższe posiedzenia Fed i EBC',
      cal_note: 'Daty z oficjalnych kalendarzy Fed i EBC. Podano dzień ogłoszenia decyzji. Godziny: Fed zwykle 20:00 czasu polskiego (zimą), EBC 14:15.',
      th_date: 'Data', th_event: 'Wydarzenie', th_in: 'Za', days: ' dni', today: 'dziś', no_cal: 'Brak danych kalendarza.',
      src_h: 'Skąd dane i czy wszystko działa',
      src_note: 'Jeśli źródło nie odpowiada, w kanale zostają jego ostatnie zapisane wpisy, a tutaj widać błąd. Nie dopisujemy faktów od siebie: podpis i blok „Co to może oznaczać” to szablony według typu zdarzenia, pod nimi zawsze oryginalny tytuł i link.',
      th_src: 'Źródło', th_status: 'Status', th_count: 'Pobrano wpisów', th_last: 'Ostatnia udana odpowiedź', th_note: 'Uwagi',
      ok: 'działa', down: 'nie odpowiada', kept: 'Źródło chwilowo nie odpowiada, pokazano ostatnie zapisane dane.',
      f_about: 'Jak to działa', f_sources: 'Lista źródeł', f_legal: 'Zasady i prywatność', f_contact: 'Kontakt', f_rss: 'RSS',
      disclaimer: 'Otsevo to bezpłatny serwis informacyjny. Treści nie stanowią rekomendacji inwestycyjnej ani oferty kupna lub sprzedaży. Decyzje podejmujesz samodzielnie i na własne ryzyko. Ważne informacje sprawdzaj w źródle.'
    },
    en: {
      skip: 'Skip to content', nav_feed: 'Feed', nav_about: 'How it works', nav_legal: 'Terms', free: 'free',
      h1: 'We sift out the noise and keep the facts',
      lead: 'Crypto and US stocks: listings, delistings, hacks, trading halts, the SEC and central banks. Every entry links to the original.',
      intro_1: 'Main feed — official sources only', intro_2: 'Free, no ads',
      gate_h: 'Sign in to open the feed', gate_btn: 'Open the free feed', gate_p: 'Email code, no password. No newsletters. Delete your account anytime.', gate_more: '+{n} more events from the last 7 days — sign in to see them', land_live: 'Updated {ago}', land_src: '{ok} of {n} sources online', land_orig: 'Original ↗', land_stat_24: 'events in 24 h', land_stat_7: 'events in 7 days', land_stat_src: 'sources checked', land_what_h: 'What’s in the feed', land_f1_h: 'Listings and delistings', land_f1: 'Binance, Coinbase, Upbit, OKX, Kraken and more.', land_f2_h: 'Hacks and depegs', land_f2: 'DeFi hacks and stablecoin depegs, via DefiLlama.', land_f3_h: 'US stocks', land_f3: 'Nasdaq and NYSE trading halts, SEC 8-K filings.', land_f4_h: 'Regulators, central banks', land_f4: 'US, EU, UK, Switzerland, Japan, Hong Kong, Canada and more.', land_f5_h: 'Your tickers', land_f5: 'Your own ticker list on all your devices.', land_f6_h: 'Context, not forecasts', land_f6: 'What such events typically lead to. No advice.', land_faq_h: 'Questions', land_q1: 'Is it free?', land_a1: 'Yes. Support is voluntary and unlocks nothing extra.', land_q2: 'Why sign in?', land_a2: 'Signing in opens the feed, filters and list sync. RSS and the calendar need no account.', land_q3: 'Where is the data from?', land_a3: 'Websites and APIs of exchanges, the SEC, Nasdaq, NYSE, regulators and central banks; hacks and depegs from DefiLlama. Every entry links to its source.', land_q4: 'Is this investment advice?', land_a4: 'No. This is not investment advice: decisions are yours.', land_open: 'Available without an account:', land_rss: 'RSS feed', land_ics: 'central bank meeting calendar (.ics)', land_contact_h: 'Contact', land_contact: 'Questions, mistakes and suggestions:', gate_1: 'Listings, delistings, hacks and trading halts — from official sources', gate_2: 'Top events of 14 days on one page', gate_3: 'Your ticker list on all your devices', intro_3: 'Top events of 14 days — on the first tab', intro_nr: 'Not investment advice.', intro_tour: 'How to read the cards', intro_close: 'Hide', filters: 'Filters',
      since: 'Since your last visit: {n} new events, {m} of them important.', since_show: 'Show new', retry: 'Retry', share: 'Share', share_text: 'via Otsevo, not investment advice', reset_f: 'Reset filters',
      loading: 'Loading data…', load_error: 'Could not load data. Check your connection. The page will retry in 5 minutes.',
      dir_all: 'Any direction', dir_hint: 'A rule per event type, not a forecast or advice', dirf_up: '↑ Up', dirf_down: '↓ Down', dirf_move: '↕ Sharp move', dir_label: 'Typical price reaction to such events', tab_main: 'Top', main_note: 'The most important events of the last 14 days: importance 90 or higher. The score and arrow are a rule per event type (e.g. a large company bankruptcy or a Fed rate decision), not a forecast or investment advice.', main_empty: 'No events with importance 90+ in the last 14 days.', imp: 'Importance ', dir_down: '↓ usually down', dir_up: '↑ usually up', dir_move: '↕ sharp move possible', tr_toggle: 'Translate titles', tr_label: 'Translation: ', tr_unsupported: 'Translation is done by your browser on your device; no text is sent anywhere. It works in desktop Chrome 138+ and is not available in this browser.', tr_wait: 'translating…', tab_feed: 'Everything', tab_market: 'Volumes & prices', tab_calendar: 'Central bank meetings', tab_sources: 'Sources', tab_buzz: 'In the media', buzz_note: 'This is not official data. It lists stories from media and public Telegram channels that at least {min} independent publishers reported within 36 hours. A story from a single place never appears here. If an official entry exists (exchange, regulator, SEC), it is shown under the story. Headline matching is done by an algorithm and can be wrong: check the links.', buzz_empty: 'No story is currently reported by at least two independent sources.', buzz_n: 'Independent sources: {n}', buzz_conf: 'Official entry: ', buzz_unconf: 'No official confirmation yet', buzz_src_h: 'Unofficial sources of the “In the media” section', buzz_src_note: 'These sources never enter the main feed. Their headlines are used only in “In the media”.', buzz_tg: 'Telegram',
      search_ph: 'Search: ticker ($BTC — exact), company, exchange, words…', search_label: 'Search the feed', kind_label: 'Event type',
      reset: 'Reset', my_list: 'My list:', add: 'Add', add_label: 'Add a ticker to the list',
      only_watch: 'Only my list', watch_only: 'Show only my list', watch_only_on: 'Showing only my list', main_empty_watch: 'No important events for your tickers in the last 14 days. Turn off “Showing only my list” to see everything.', show_insider: 'Show Form 4 (insider trades)', only_new: 'Only new',
      watch_note: 'Your ticker list is stored in your account and is the same on all your devices. The “new” marker clears when you press “Mark all as read”, or by itself after you have spent a couple of minutes on the site. Entries from the list are highlighted and always shown, Form 4 included. The “What it may lead to” block is a general, typical scenario for this kind of event, not a forecast or investment advice.',
      watch_full: 'Your list already has 50 tickers: remove some first.', mark_read: 'Mark all as read', marked: 'Marked as read', since_w: 'From your list: {w}.', added: 'Added to your list: {v}', welcome: 'You are signed in. The feed is open.', popular: 'Popular:', gate_prev: 'In the feed now', shared_h: 'Someone shared an event with you', shared_cta: 'Sign in to see the whole feed', shared_gone: 'This event is no longer in the feed: entries are kept for 14 days.', rel_m: ' min', rel_h: ' h', stale_warn: ' The update is running late.',
      asset_back: '← Back to feed', asset_note: 'All events for {t} in the last 14 days — that is how long the feed keeps entries. Not investment advice.', asset_empty: 'No events for {t} in the last 14 days.', asset_add: '+ Add to my list', asset_in: '✓ In your list', asset_spike: 'Hourly volume spike: ×{r} the 7-day median', asset_open: 'All events for this ticker', onb_h: 'Add 2–3 tickers you hold or watch: their events will be highlighted and always shown.', onb_skip: 'Skip', dg_h: 'Last 24 hours:', dg_n: '{n} events, {m} important', dg_w: '{w} from your list', dg_cal: 'next meeting: {e}, {d}', ics: 'Add to your calendar (.ics)', ics_note: 'Import the file or subscribe to the link — then the dates update by themselves.', found_at: 'found by us at {t}', found_hint: 'When our collector first saw the entry. The gap to the publication time is our delay.', fb_err: 'Error', fb_noise: 'Noise', fb_err_t: 'Report: this entry has an error', fb_noise_t: 'Report: this is noise, not an important event', fb_thanks: 'Thanks, noted', fb_fail: 'Could not send', top: '↑ Top',
      impact_more_h: 'What to watch:',
      impact_h: 'What it may lead to',
      more: 'Show more', count: 'Events: ', all_kinds: 'All event types', remove: 'Remove ',
      empty_watch: 'Your list is empty. Add a ticker, e.g. BTC or NVDA.',
      empty: 'No events match these filters. Try resetting them.',
      empty_new: 'No new events since your last visit match these filters. Untick “Only new” to see the whole feed.',
      src: 'Source: ', trade_on: 'Trade on ', quote_on: 'Quote: ', trade_hint: 'Link to the asset page on the exchange. Not an ad or a recommendation; no affiliate links.', in_list: 'in list', is_new: 'new', copy_link: 'Link to event', copied: 'Link copied', bad_ticker: 'Latin letters and digits only, up to 12 characters',
      updated: 'Data updated {ago} ({at}). Sources online: {ok} of {n}.',
      stale_all: ' Data is stale: the collector has not run for a while.',
      stale_src: 'Silent for over a day: {list}. Their last saved entries are shown.',
      down_src: 'Did not answer just now: {list}. Their last saved entries are shown.',
      now: 'just now', min: ' min ago', hour: ' h ago', day: ' d ago',
      st_listing: 'listings', st_delisting: 'delistings', st_hack: 'DeFi hacks', st_halt: 'US trading halts',
      st_filing: 'key SEC filings', st_reg: 'regulator notices', st_7d: ' in 7 days',
      m_all: 'All', m_crypto: 'Crypto', m_us: 'US stocks', m_reg: 'Regulators', m_macro: 'Central banks',
      k_listing: 'Listings', k_delisting: 'Delistings', k_derivatives: 'Derivatives', k_exchange: 'Exchange news',
      k_warning: 'Exchange warnings', k_hack: 'Hacks', k_halt: 'Trading halts', k_filing: 'SEC filings',
      k_insider: 'Form 4 (insiders)', k_regulator: 'Regulators', k_enforcement: 'Enforcement', k_macro: 'Central banks',
      spikes_h: 'Volume spikes in the last hour',
      spikes_note: 'Volume of the last completed hour on Coinbase Exchange vs the 7-day median. Deviation (z) is how many “typical spreads” away from normal; 3+ is a notable spike. “6 h” shows the same deviation for each of the last 6 hours, so you can see whether a spike persists. A signal to look, not to buy: volume also rises on sell-offs.',
      th_coin: 'Coin', th_ratio: 'Hour volume / 7-day median', th_z: 'Deviation (z)', th_hist: '6 h', th_price: 'Price',
      th_24: '24 h', th_hour: 'Hour (your time)', th_vol: '24 h volume', th_mcap: 'Market cap',
      streak: 'lasting {n} h', top25: 'Top 25 coins by market cap', no_cb: 'No Coinbase data.', no_cg: 'No CoinGecko data.',
      snapshot: 'Snapshot at {at} ({ago}).',
      cal_h: 'Upcoming Fed and ECB meetings',
      cal_note: 'Dates come from the official Fed and ECB calendars; the day shown is the decision day. Fed decisions are usually at 14:00 New York time, ECB at 14:15 CET.',
      th_date: 'Date', th_event: 'Event', th_in: 'In', days: ' d', today: 'today', no_cal: 'No calendar data.',
      src_h: 'Where the data comes from and whether it works',
      src_note: 'If a source does not answer, its last saved entries stay in the feed and the error is shown here. We add no facts of our own: the label and the “What it may lead to” block are templates per event type, followed by the original title and link.',
      th_src: 'Source', th_status: 'Status', th_count: 'Entries received', th_last: 'Last successful answer', th_note: 'Note',
      ok: 'online', down: 'not answering', kept: 'The source is temporarily not answering, showing the last saved data.',
      f_about: 'How it works', f_sources: 'Source list', f_legal: 'Terms and privacy', f_contact: 'Contact', f_rss: 'RSS',
      disclaimer: 'Otsevo is a free information service. Not investment advice and not an offer to buy or sell any asset. You make your own decisions at your own risk. Check important facts at the original source.'
    }
  };
  var LOCALES = { ru: 'ru-RU', pl: 'pl-PL', en: 'en-GB' };
  // the page's own language (/ = ru, /pl/, /en/): crawlers and visitors see the language the URL promises
  var PAGE_LANG = document.documentElement.getAttribute('data-page-lang');
  var LANG_PATH = { ru: '/', pl: '/pl/', en: '/en/' };
  var lang = (function () {
    var l = null;
    // ?lang=en|pl|ru in a shared link wins and is remembered
    try { l = new URLSearchParams(location.search).get('lang'); } catch (e) { /* ignore */ }
    if (I18N[l]) { store('otsevo.lang', l); return l; }
    if (I18N[PAGE_LANG]) return PAGE_LANG;
    // pages without data-page-lang: the stored choice (never a redirect, never navigator.language)
    l = read('otsevo.lang');
    return I18N[l] ? l : 'ru';
  })();
  function t(key, vars) {
    var s = (I18N[lang] && I18N[lang][key]) || I18N.ru[key] || key;
    if (vars) Object.keys(vars).forEach(function (k) { s = s.split('{' + k + '}').join(vars[k]); });
    return s;
  }
  function L(v) { // localized value from collector: {ru,pl,en} or legacy string
    if (!v) return '';
    if (typeof v === 'string') return v;
    return v[lang] || v.ru || '';
  }

  var MARKETS = ['all', 'crypto', 'us', 'reg', 'macro'];
  var KINDS = ['listing', 'delisting', 'warning', 'derivatives', 'exchange', 'hack', 'halt', 'filing', 'insider', 'regulator', 'enforcement', 'macro'];
  var HOT = { delisting: 1, hack: 1, halt: 1, enforcement: 1, warning: 1 };
  var SHORT = {
    binance: 'Binance', bybit: 'Bybit', okx: 'OKX', kraken: 'Kraken', upbit: 'Upbit', coinbase_pairs: 'Coinbase',
    defillama: 'DefiLlama', sec_edgar: 'SEC EDGAR', sec_market: 'SEC EDGAR', nasdaq_halts: 'Nasdaq Trader',
    sec_press: 'SEC', cftc: 'CFTC', fca: 'FCA', esma: 'ESMA', fed: 'Fed', ecb: 'ECB',
    kucoin: 'KuCoin', bitget: 'Bitget', nyse_halts: 'NYSE', cb_status: 'Coinbase Status', kraken_status: 'Kraken Status',
    stables: 'DefiLlama', fed_enf: 'Fed', eba: 'EBA', boe: 'Bank of England', boj: 'Bank of Japan', bea: 'BEA',
    deribit: 'Deribit', sec_susp: 'SEC', finma: 'FINMA', doj: 'US DOJ', knf: 'KNF',
    sfc_hk: 'SFC Hong Kong', hkma: 'HKMA', fsa_jp: 'FSA Japan', boc: 'Bank of Canada', snb: 'SNB', rbnz: 'RBNZ', fsb: 'FSB', bis: 'BIS'
  };
  var PAGE = 80;
  var REFRESH_MS = 5 * 60 * 1000;

  var ISO_RE = /^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:\d{2})$/;
  var state = {
    feed: null, market: null, status: null, buzz: null,
    market_f: 'all', kind: 'all', q: '', onlyWatch: false, showInsider: false, onlyNew: false, shown: PAGE, tr: false, dir: 'all',
    focus: null, watch: loadWatch(), lastSeen: loadSeen()
  };

  // ---------------------------------------------------------------- utils
  function $(id) { return document.getElementById(id); }
  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined && text !== null) e.textContent = String(text);
    return e;
  }
  // collector error text is technical: show only a short code ("HTTP 403", "timeout") next to a plain sentence
  function errCode(e) {
    var m = /HTTP Error (\d{3})/.exec(String(e));
    if (m) return ' (HTTP ' + m[1] + ')';
    return /time(d)? ?out/i.test(String(e)) ? ' (timeout)' : '';
  }
  function link(href, text) {
    if (typeof href === 'string' && href.indexOf('https://') === 0) {
      var a = el('a', null, text);
      a.href = href; a.target = '_blank'; a.rel = 'noopener noreferrer nofollow';
      return a;
    }
    return el('span', null, text);
  }
  // ---------------------------------------------------------------- "where it trades" links
  // Crypto: the spot page of the same exchange the news came from. US stocks: the public quote page
  // (stocks are bought through any broker, we do not pick one).
  var TRADE = {
    binance: ['Binance', function (t) { return 'https://www.binance.com/en/trade/' + t + '_USDT?type=spot'; }],
    upbit: ['Upbit', function (t, it) {
      var m = /USDT\s*마켓|USDT market/i.test(it.title) && !/KRW/.test(it.title) ? 'USDT' : /BTC\s*마켓/.test(it.title) && !/KRW/.test(it.title) ? 'BTC' : 'KRW';
      return 'https://upbit.com/exchange?code=CRIX.UPBIT.' + m + '-' + t; }],
    coinbase_pairs: ['Coinbase', function (t) { return 'https://www.coinbase.com/advanced-trade/spot/' + (t.indexOf('-') > 0 ? t : t + '-USD'); }],
    cb_status: ['Coinbase', function (t) { return 'https://www.coinbase.com/advanced-trade/spot/' + t + '-USD'; }],
    kraken_status: ['Kraken', function (t) { return 'https://pro.kraken.com/app/trade/' + t.toLowerCase() + '-usd'; }],
    okx: ['OKX', function (t) { return 'https://www.okx.com/trade-spot/' + t.toLowerCase() + '-usdt'; }],
    bybit: ['Bybit', function (t) { return 'https://www.bybit.com/en/trade/spot/' + t + '/USDT'; }],
    kucoin: ['KuCoin', function (t) { return 'https://www.kucoin.com/trade/' + t + '-USDT'; }],
    bitget: ['Bitget', function (t) { return 'https://www.bitget.com/spot/' + t + 'USDT'; }]
  };
  var STOCK_SRC = { nasdaq_halts: 1, nyse_halts: 1, sec_edgar: 1, sec_market: 1 };
  function tradeLinks(it) {
    var tk = (it.tickers || []).filter(function (x) { return /^[A-Za-z0-9.-]{1,15}$/.test(x); }).slice(0, 3);
    if (!tk.length) return [];
    if (STOCK_SRC[it.source]) {
      return tk.map(function (x) { return ['Nasdaq.com', x, 'https://www.nasdaq.com/market-activity/stocks/' + x.toLowerCase().replace('.', '-'), true]; });
    }
    var ex = TRADE[it.source];
    // derivatives, Binance Alpha and stablecoin/fiat pairs have no plain spot page
    if (!ex || /^deriv/.test(it.kind) || /\balpha\b|perpetual|futures|tradfi/i.test(it.title)) return [];
    return tk.filter(function (x) { return !/^(USDT|USDC|USD|EUR|KRW)$/.test(x) && !/(USDT|USDC|PERP)$/.test(x); })
      .map(function (x) { return [ex[0], x, ex[1](x.toUpperCase(), it), false]; });
  }

  function clear(node) { while (node.firstChild) node.removeChild(node.firstChild); }
  function store(k, v) { try { localStorage.setItem(k, v); } catch (e) { /* ignore */ } }
  function read(k) { try { return localStorage.getItem(k); } catch (e) { return null; } }
  function loadWatch() {
    try {
      var w = JSON.parse(read('otsevo.watch') || '[]');
      return Array.isArray(w) ? w.filter(function (x) { return /^[A-Z0-9.]{1,12}$/.test(x); }).slice(0, 50) : [];
    } catch (e) { return []; }
  }
  function saveWatch() { store('otsevo.watch', JSON.stringify(state.watch)); }
  function loadSeen() { var s = read('otsevo.seen'); return s && ISO_RE.test(s) && Date.parse(s) < Date.now() + 864e5 ? s : null; }
  function newestTs() {
    var m = null;
    ((state.feed && state.feed.items) || []).forEach(function (it) { if (ISO_RE.test(it.ts || '') && (!m || Date.parse(it.ts) > Date.parse(m))) m = it.ts; });
    return m;
  }
  // "new" is cleared by the button, or after a real visit (a quick F5 must not wipe it)
  function markSeen(apply) {
    var n = newestTs(), cur = loadSeen();
    if (!n) return;
    if (!cur || Date.parse(cur) < Date.parse(n)) store('otsevo.seen', n);
    if (apply) state.lastSeen = n;
  }
  var openedAt = Date.now();
  function seenOnLeave() { if (document.hidden && state.feed && Date.now() - openedAt > 120000) markSeen(false); }

  var fmt = {};
  function makeFormats() {
    var loc = LOCALES[lang];
    fmt.time = new Intl.DateTimeFormat(loc, { hour: '2-digit', minute: '2-digit' });
    fmt.day = new Intl.DateTimeFormat(loc, { weekday: 'short', day: 'numeric', month: 'long' });
    fmt.full = new Intl.DateTimeFormat(loc, { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });
    fmt.date = new Intl.DateTimeFormat(loc, { weekday: 'short', day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' });
    fmt.dayUTC = new Intl.DateTimeFormat(loc, { weekday: 'short', day: 'numeric', month: 'long', timeZone: 'UTC' });
    fmt.short = new Intl.DateTimeFormat(loc, { day: 'numeric', month: 'short' });
    fmt.shortUTC = new Intl.DateTimeFormat(loc, { day: 'numeric', month: 'short', timeZone: 'UTC' });
  }
  function ago(iso) {
    var m = Math.round((Date.now() - Date.parse(iso)) / 60000);
    if (m < 1) return t('now');
    if (m < 60) return m + t('min');
    var h = Math.round(m / 60);
    if (h < 48) return h + t('hour');
    return Math.round(h / 24) + t('day');
  }
  function money(v) {
    if (v === null || v === undefined) return '—';
    var a = Math.abs(v), loc = LOCALES[lang];
    var units = { ru: [' трлн', ' млрд', ' млн'], pl: [' bln', ' mld', ' mln'], en: ['T', 'B', 'M'] }[lang];
    if (a >= 1e12) return '$' + (v / 1e12).toLocaleString(loc, { maximumFractionDigits: 2 }) + units[0];
    if (a >= 1e9) return '$' + (v / 1e9).toLocaleString(loc, { maximumFractionDigits: 2 }) + units[1];
    if (a >= 1e6) return '$' + (v / 1e6).toLocaleString(loc, { maximumFractionDigits: 1 }) + units[2];
    if (a >= 1) return '$' + v.toLocaleString(loc, { maximumFractionDigits: 2 });
    return '$' + v.toLocaleString(loc, { maximumSignificantDigits: 4 });
  }
  function num(v, d) { return v === null || v === undefined ? '—' : v.toLocaleString(LOCALES[lang], { maximumFractionDigits: d }); }
  function pct(v) {
    if (v === null || v === undefined) return el('span', 'muted', '—');
    return el('span', v >= 0 ? 'up' : 'down', (v >= 0 ? '▲ ' : '▼ ') + num(Math.abs(v), 2) + '%');
  }

  // ---------------------------------------------------------------- static text
  function docHref(h) {
    return h.replace(/^(\/?)(about|legal|support)(?:-(?:en|pl))?\.html/, function (m, s, n) { return s + n + (lang === 'ru' ? '' : '-' + lang) + '.html'; });
  }
  function applyStatic() {
    document.documentElement.lang = lang;
    var nodes = document.querySelectorAll('[data-i18n]');
    for (var i = 0; i < nodes.length; i++) nodes[i].textContent = t(nodes[i].getAttribute('data-i18n'));
    var ph = document.querySelectorAll('[data-i18n-ph]');
    for (var j = 0; j < ph.length; j++) ph[j].setAttribute('placeholder', t(ph[j].getAttribute('data-i18n-ph')));
    var al = document.querySelectorAll('[data-i18n-label]');
    for (var k = 0; k < al.length; k++) al[k].setAttribute('aria-label', t(al[k].getAttribute('data-i18n-label')));
    // info pages exist per language: about.html / about-en.html / about-pl.html (same for legal, support)
    var docs = document.querySelectorAll('a[href]');
    for (var d = 0; d < docs.length; d++) {
      var h = docs[d].getAttribute('href'), nh = docHref(h);
      if (nh !== h) docs[d].setAttribute('href', nh);
    }
    $('lang').value = lang;
    document.dispatchEvent(new Event('otsevo:lang'));
  }

  var TABS = ['main', 'feed', 'buzz', 'market', 'calendar', 'sources'];
  var DIRS = ['up', 'down', 'move'];

  // ---------------------------------------------------------------- url state (#feed&m=crypto&k=listing&q=...&e=id)
  function readHash() {
    var h = (location.hash || '').replace(/^#/, '').split('&');
    var tab = TABS.indexOf(h[0]) !== -1 || h[0] === 'asset' ? h[0] : (h[0] ? 'feed' : 'main');
    var p = {};
    h.slice(1).forEach(function (kv) {
      var i = kv.indexOf('=');
      if (i > 0) { try { p[kv.slice(0, i)] = decodeURIComponent(kv.slice(i + 1)); } catch (e) { /* ignore */ } }
    });
    // only a #feed url carries filters: jumping to #main, #calendar or a ticker must not wipe them
    if (h[0] === 'feed') {
      state.market_f = MARKETS.indexOf(p.m) !== -1 ? p.m : 'all';
      state.kind = KINDS.indexOf(p.k) !== -1 ? p.k : 'all';
      state.q = typeof p.q === 'string' ? p.q.slice(0, 80).toLowerCase() : '';
    }
    if (h[0] === 'feed' || h[0] === 'main') state.dir = DIRS.indexOf(p.d) !== -1 ? p.d : 'all';
    state.focus = /^[0-9a-f]{16}$/.test(p.e || '') ? p.e : null;
    var at = String(p.t || '').toUpperCase();
    state.asset = /^[A-Z0-9.]{1,12}$/.test(at) ? at : null;
    if (tab === 'asset' && !state.asset) tab = 'main';
    return tab;
  }
  function writeHash(tab) {
    if (tab === 'asset') { var ah = '#asset&t=' + encodeURIComponent(state.asset || ''); if (location.hash !== ah) history.replaceState(null, '', ah); return; }
    var parts = [tab || 'feed'];
    if (tab === 'feed' || !tab) {
      if (state.market_f !== 'all') parts.push('m=' + state.market_f);
      if (state.kind !== 'all') parts.push('k=' + state.kind);
      if (state.q) parts.push('q=' + encodeURIComponent(state.q));
    }
    if ((tab === 'feed' || tab === 'main' || !tab) && state.dir !== 'all') parts.push('d=' + state.dir);
    var h = '#' + parts.join('&');
    if (location.hash !== h) history.replaceState(null, '', h);
  }

  // ---------------------------------------------------------------- data
  function getJSON(name) {
    return fetch('/data/' + name + '?t=' + Math.floor(Date.now() / 60000), { cache: 'no-cache', credentials: 'same-origin' })
      .then(function (r) { if (!r.ok) throw new Error(name + ': HTTP ' + r.status); return r.json(); });
  }
  var firstLoad = true, lastSig = '';
  function load() {
    // only feed.json is required: a missing market/status/buzz file keeps its last copy instead of breaking the page
    function opt(name, prev) { return getJSON(name).catch(function () { return prev || null; }); }
    return Promise.all([getJSON('feed.json'), opt('market.json', state.market), opt('status.json', state.status), opt('buzz.json', state.buzz)])
      .then(function (r) {
        if (!r[0] || !Array.isArray(r[0].items)) throw new Error('feed');
        // nothing new since the last poll: keep the DOM (scroll, focus, open details) and only refresh the "ago" texts
        var sig = r.map(function (x) { return x && x.generated_at; }).join('|');
        if (!firstLoad && sig === lastSig) { $('error').hidden = true; tick(); return; }
        state.feed = r[0];
        state.market = r[1] && typeof r[1] === 'object' ? r[1] : null;
        state.status = r[2] && Array.isArray(r[2].sources) ? r[2] : null;
        state.buzz = r[3] && Array.isArray(r[3].items) ? r[3] : null;
        $('error').hidden = true;
        renderAll();
        lastSig = sig;  // only after a successful render, so a failed one is retried
        if (firstLoad) {
          firstLoad = false;
          if (state.focus) focusItem(state.focus);
        }
      })
      .catch(function () { $('error').hidden = false; });
  }

  // ---------------------------------------------------------------- filtering
  // a ticker matches an entry by its tickers, or (3+ chars) as a whole word in the title
  function tickerRe(list) {
    var long = list.filter(function (w) { return w.length >= 3; }).map(function (w) { return w.replace(/\./g, '\\.'); });
    return long.length ? new RegExp('(^|[^A-Z0-9])(' + long.join('|') + ')([^A-Z0-9]|$)') : null;
  }
  function hasTicker(it, set, re) {
    var tk = it.tickers || [];
    for (var i = 0; i < tk.length; i++) if (set[String(tk[i]).toUpperCase()]) return true;
    return !!re && re.test(String(it.title).toUpperCase());
  }
  // cached per entry: the watch list is checked many times per render (chips, kinds, directions, cards)
  var watchKey = null, watchSet = {}, watchRe = null;
  function isWatched(it) {
    if (!state.watch.length) return false;
    var k = state.watch.join(',');
    if (k !== watchKey) {
      watchKey = k; watchSet = {}; state.watch.forEach(function (w) { watchSet[w] = 1; });
      watchRe = tickerRe(state.watch);
    }
    if (it._wk !== watchKey) { it._wk = watchKey; it._w = hasTicker(it, watchSet, watchRe); }
    return it._w;
  }
  // search: every word must match (ё = е); "$BTC" means exactly this ticker
  function norm(x) { return String(x || '').toLowerCase().replace(/ё/g, 'е'); }
  function allLang(v) { return !v ? '' : typeof v === 'string' ? v : Object.keys(v).map(function (k) { return v[k]; }).join(' '); }
  function hay(it) {
    if (it._hay === undefined) {
      it._hay = norm(it.title + ' ' + allLang(it.label) + ' ' + allLang(it.extra) + ' ' + (it.desc || '') + ' ' +
        (it.tickers || []).join(' ') + ' ' + (SHORT[it.source] || '') + ' ' + it.source);
    }
    return it._hay;
  }
  var qKey = null, qWords = [], qTk = null;
  function query() {
    if (state.q === qKey) return;
    qKey = state.q; qWords = []; var tks = [];
    norm(state.q).split(/\s+/).slice(0, 8).forEach(function (w) {
      if (!w) return;
      var m = /^\$([a-z0-9.]{1,12})$/.exec(w);
      if (m) tks.push(m[1].toUpperCase()); else qWords.push(w);
    });
    qTk = tks.length ? tks.map(function (x) { var set = {}; set[x] = 1; return [set, tickerRe([x])]; }) : null;
  }
  function matchQ(it) {
    if (!state.q) return true;
    query();
    var h = hay(it);
    for (var i = 0; i < qWords.length; i++) if (h.indexOf(qWords[i]) === -1) return false;
    if (qTk) for (var j = 0; j < qTk.length; j++) if (!hasTicker(it, qTk[j][0], qTk[j][1])) return false;
    return true;
  }
  function isNew(it) { return !!state.lastSeen && it.ts > state.lastSeen; }
  function baseFilter(it) {
    if (it.id === state.focus) return true;
    if (!state.showInsider && it.kind === 'insider' && !isWatched(it)) return false;
    if (state.onlyWatch && !isWatched(it)) return false;
    if (state.onlyNew && !isNew(it)) return false;
    return matchQ(it);
  }
  function dirOk(it) { return state.dir === 'all' || it.dir === state.dir; }
  function inMarket(it) { return state.market_f === 'all' || it.market === state.market_f; }
  function inKind(it) { return state.kind === 'all' || it.kind === state.kind; }
  // after any filter change: back to page 1, update url, chips, type list, both lists
  function refilter(tab) {
    state.shown = PAGE; state.focus = null;
    writeHash(tab || currentTab());
    renderChips(); renderKinds(); renderFeed(); renderMain();
  }

  function renderDirs(boxId, base) {
    var box = $(boxId); clear(box);
    [['all', t('dir_all')]].concat(DIRS.map(function (d) { return [d, t('dirf_' + d)]; })).forEach(function (o) {
      var n = base.filter(function (it) { return o[0] === 'all' || it.dir === o[0]; }).length;
      var b = el('button', 'chip dirchip ' + o[0]);
      b.type = 'button';
      b.setAttribute('aria-pressed', state.dir === o[0] ? 'true' : 'false');
      b.appendChild(document.createTextNode(o[1] + ' '));
      b.appendChild(el('span', 'n', String(n)));
      b.addEventListener('click', function () {
        state.dir = o[0];
        refilter();
        var again = $(boxId).querySelector('.dirchip.' + o[0]);
        if (again) again.focus();
      });
      box.appendChild(b);
    });
  }
  function renderAllDirs() {
    renderDirs('dirs-feed', state.feed.items.filter(function (it) {
      return baseFilter(it) && inMarket(it) && inKind(it);
    }));
    renderDirs('dirs-main', state.feed.items.filter(function (it) { return (it.score || 0) >= MAIN_SCORE; }));
  }

  function filtered() {
    return state.feed.items.filter(function (it) {
      return baseFilter(it) && (it.id === state.focus || (inMarket(it) && inKind(it) && dirOk(it)));
    });
  }

  // ---------------------------------------------------------------- render
  function renderAll() {
    if (!state.feed) return;
    renderUpdated(); renderStats(); renderChips(); renderKinds(); renderFeed(); renderMain();
    renderMarket(); renderCalendar(); renderSources(); renderWatch(); renderBuzz(); renderSince(); renderGate(); renderDigest();
    if (currentTab() === 'asset') renderAsset();
  }

  // "since your last visit": count only what the default feed shows (no Form 4)
  function renderSince() {
    var box = $('since'); clear(box);
    if (!state.lastSeen) { box.hidden = true; return; }
    var fresh = state.feed.items.filter(function (it) { return isNew(it) && (it.kind !== 'insider' || isWatched(it)); });
    if (!fresh.length) { box.hidden = true; return; }
    var top = fresh.filter(function (it) { return (it.score || 0) >= MAIN_SCORE; }).length;
    var mine = fresh.filter(isWatched).length;
    box.hidden = false;
    box.appendChild(el('span', null, t('since', { n: fresh.length, m: top }) + (mine ? ' ' + t('since_w', { w: mine }) : '') + ' '));
    var b = el('button', 'btn', t('since_show')); b.type = 'button';
    b.addEventListener('click', function () {
      state.onlyNew = true; $('only-new').checked = true; setOnlyWatch(false); renderWatchOnly();
      state.market_f = 'all'; state.kind = 'all'; state.q = ''; state.dir = 'all'; $('q').value = '';
      refilter('feed'); showTab('feed');
      $('tab-feed').focus();
    });
    box.appendChild(b);
    var r = el('button', 'btn', t('mark_read')); r.type = 'button';
    r.addEventListener('click', function () {
      markSeen(true);
      if (state.onlyNew) { state.onlyNew = false; $('only-new').checked = false; }
      renderAll(); toast(t('marked'));
    });
    box.appendChild(r);
  }

  // ---------------------------------------------------------------- toast (one polite status line)
  var toastTimer = null;
  function toast(text) {
    var n = $('toast');
    if (!n) return;
    n.textContent = text;
    n.classList.add('show');
    clearTimeout(toastTimer);
    toastTimer = setTimeout(function () { n.classList.remove('show'); }, 2400);
  }

  // ---------------------------------------------------------------- watch bar (above the lists)
  var POPULAR = ['BTC', 'ETH', 'SOL', 'XRP', 'NVDA', 'TSLA', 'AAPL'];
  function addWatch(v) {
    if (state.watch.indexOf(v) !== -1) return;
    if (state.watch.length >= 50) { toast(t('watch_full')); return; }
    state.watch.push(v);
    saveWatch(); renderWatch(); afterWatch();
    toast(t('added', { v: v }));
  }
  function setOnlyWatch(on) {
    state.onlyWatch = !!on && state.watch.length > 0;
    var c = $('only-watch'); if (c) c.checked = state.onlyWatch;
    state.shown = PAGE; state.focus = null;
  }
  function afterWatch() {
    if (!state.watch.length && state.onlyWatch) setOnlyWatch(false);
    renderWatchOnly();
    if (state.feed) { renderChips(); renderKinds(); renderFeed(); renderMain(); renderSince(); if (currentTab() === 'asset') renderAsset(); }
  }
  function renderWatchOnly() {  // the watchbar's own "only my list" switch (same state as the checkbox in Filters)
    var b = $('watch-only'); if (!b) return;
    b.hidden = !state.watch.length;
    b.setAttribute('aria-pressed', state.onlyWatch ? 'true' : 'false');
    b.textContent = t(state.onlyWatch ? 'watch_only_on' : 'watch_only');
  }

  // ---------------------------------------------------------------- sign-in gate: preview + shared event
  function gated() { return document.documentElement.classList.contains('gated'); }
  function miniCard(it, withLink) {
    var li = el('li', 'card mini');
    var d = new Date(it.ts);  // date on top: the preview mixes several days
    var tm = el('time', null, it.date_only ? fmt.shortUTC.format(d) : fmt.short.format(d) + '\n' + fmt.time.format(d));
    tm.dateTime = it.ts; tm.title = fmt.full.format(d);
    li.appendChild(tm);
    var lab = el('div', 'label');
    lab.appendChild(el('span', 'k' + (HOT[it.kind] ? ' hot' : '')));
    lab.appendChild(document.createTextNode(L(it.label)));
    li.appendChild(lab);
    li.appendChild(el('div', 'title', koTitle(it) || it.title));
    var meta = el('div', 'meta', t('src') + (SHORT[it.source] || it.source));
    if (withLink && it.url) { meta.appendChild(document.createTextNode(' · ')); meta.appendChild(link(it.url, t('land_orig'))); }
    li.appendChild(meta);
    return li;
  }
  function renderGate() {
    var pv = $('gate-preview'), sh = $('shared');
    if (!sh) return;
    if (pv) clear(pv);
    clear(sh);
    if (!gated()) { if (pv) pv.hidden = true; sh.hidden = true; return; }
    var items = state.feed.items;
    // a shared link opens that one official event without an account
    if (state.focus) {
      var it = items.filter(function (x) { return x.id === state.focus; })[0];
      sh.hidden = false;
      sh.appendChild(el('h2', null, t('shared_h')));
      if (it) { var ul0 = el('ul', 'feed'); ul0.appendChild(card(it, 's-')); sh.appendChild(ul0); }
      else sh.appendChild(el('p', 'muted', t('shared_gone')));
      var cta = el('button', 'btn primary gate-btn', t('shared_cta')); cta.type = 'button';
      cta.addEventListener('click', function () { var g = document.querySelector('[data-login]'); if (g) g.click(); });
      sh.appendChild(cta);
    } else sh.hidden = true;
    renderLand();
    if (!pv) return;
    // guests see 3 recent important events (with links to the original) and 2 blurred ones; the rest opens after sign-in
    var pool = items.filter(function (x) { return x.kind !== 'insider' && x.id !== state.focus; });
    var top = pool.filter(function (x) { return (x.score || 0) >= MAIN_SCORE; });
    if (top.length < 5) top = top.concat(pool.filter(function (x) { return (x.score || 0) >= 70 && (x.score || 0) < MAIN_SCORE; }));
    if (top.length < 5) top = top.concat(pool.filter(function (x) { return top.indexOf(x) < 0; }));
    top = top.slice(0, 5).sort(function (p, q) { return p.ts < q.ts ? 1 : -1; });
    if (!top.length) { pv.hidden = true; return; }
    var since = Date.now() - 7 * 864e5;
    var week = items.filter(function (x) { return Date.parse(x.ts) >= since && x.kind !== 'insider'; }).length;
    pv.hidden = false;
    pv.appendChild(el('h2', 'day', t('gate_prev')));
    var ul = el('ul', 'feed');
    top.forEach(function (x, i) {
      var li = miniCard(x, i < 3);
      if (i >= 3) { li.classList.add('blur'); li.setAttribute('aria-hidden', 'true'); }
      ul.appendChild(li);
    });
    pv.appendChild(ul);
    var open = Math.min(top.length, 3);
    if (week > open) {
      var more = el('button', 'gate-more', t('gate_more', { n: week - open })); more.type = 'button';
      more.addEventListener('click', function () { var g = document.querySelector('[data-login]'); if (g) g.click(); });
      pv.appendChild(more);
    }
  }
  // live line and counters of the guest landing; built from the public feed.json / status.json
  function renderLand() {
    var pulse = $('land-pulse'), box = $('land-stats');
    if (!pulse || !box) return;
    if (!gated() || !state.feed) { pulse.hidden = true; box.hidden = true; return; }
    var g = state.feed.generated_at, age = Date.now() - Date.parse(g);
    var srcs = state.status ? state.status.sources : [];
    var ok = srcs.filter(function (s) { return s.ok && !s.stale; }).length;
    clear(pulse);
    pulse.className = 'land-pulse' + (age > 45 * 60000 ? ' late' : '');
    pulse.appendChild(el('span', 'dot'));
    pulse.appendChild(document.createTextNode(t('land_live', { ago: ago(g) }) + (srcs.length ? ' · ' + t('land_src', { ok: ok, n: srcs.length }) : '')));
    pulse.hidden = false;
    var now = Date.now(), items = state.feed.items.filter(function (x) { return x.kind !== 'insider'; });
    var d1 = items.filter(function (x) { return now - Date.parse(x.ts) < 864e5; }).length;
    var d7 = items.filter(function (x) { return now - Date.parse(x.ts) < 7 * 864e5; }).length;
    clear(box);
    [[d1, 'land_stat_24'], [d7, 'land_stat_7'], [srcs.length, 'land_stat_src']].forEach(function (d) {
      if (!d[0]) return;
      var c = el('div', 'stat'); c.appendChild(el('b', null, String(d[0]))); c.appendChild(el('span', null, t(d[1]))); box.appendChild(c);
    });
    box.hidden = !box.firstChild;
  }
  // phones: the sign-in button stays at the bottom once the main one scrolls away
  function stickyCta() {
    var bar = $('land-sticky'), cta = $('land-cta');
    if (!bar || !cta) return;
    var btn = bar.querySelector('button'), was = null, queued = false;
    function upd() {
      queued = false;
      var on = gated() && cta.getBoundingClientRect().bottom < 0;
      if (on === was) return;
      was = on;
      bar.classList.toggle('on', on);
      bar.setAttribute('aria-hidden', on ? 'false' : 'true');
      btn.tabIndex = on ? 0 : -1;
    }
    window.addEventListener('scroll', function () { if (!queued) { queued = true; requestAnimationFrame(upd); } }, { passive: true });
    upd();
  }

  // ---------------------------------------------------------------- live "N min ago"
  function relText(iso) {
    var m = Math.floor((Date.now() - Date.parse(iso)) / 60000);
    if (m < 1) return t('now');
    if (m < 60) return m + t('rel_m');
    return Math.floor(m / 60) + t('rel_h');
  }
  function tick() {
    var n = document.querySelectorAll('.rel[data-ts]');
    for (var i = 0; i < n.length; i++) n[i].textContent = relText(n[i].getAttribute('data-ts'));
    if (state.feed) { renderUpdated(); renderLand(); }
  }

  function renderIntro() {
    var box = $('intro');
    if (!box) return;
    if (read('otsevo.intro') === '1') { box.hidden = true; return; }
    clear(box); box.hidden = false;
    var ul = el('ul');
    ['intro_1', 'intro_2', 'intro_3'].forEach(function (k) { ul.appendChild(el('li', null, t(k))); });
    box.appendChild(ul);
    var row = el('div', 'intro-row');
    row.appendChild(el('small', 'muted', t('intro_nr')));
    var tb = el('button', 'btn', t('intro_tour')); tb.type = 'button';
    tb.addEventListener('click', function () { var h = $('tour-open'); if (h) h.click(); });
    var x = el('button', 'btn intro-x', '×'); x.type = 'button'; x.setAttribute('aria-label', t('intro_close')); x.title = t('intro_close');
    x.addEventListener('click', function () { store('otsevo.intro', '1'); box.hidden = true; });
    row.appendChild(tb); row.appendChild(x);
    box.appendChild(row);
  }

  // ---------------------------------------------------------------- "there is a Polish / English page" (root page only, never a redirect)
  var LANG_HINT = { pl: ['Polski? Przejdź do wersji polskiej →', 'Zamknij'], en: ['English version →', 'Close'] };
  function renderLangHint() {
    var box = $('lang-hint');
    if (!box || PAGE_LANG !== 'ru') return;
    var q = null;
    try { q = new URLSearchParams(location.search).get('lang'); } catch (e) { /* ignore */ }
    var saved = read('otsevo.lang');
    if (q || saved === 'ru' || read('otsevo.langhint') === '1') return;
    var to;
    if (saved === 'pl' || saved === 'en') to = saved;  // a returning visitor (or the PWA start page) who chose PL/EN: offer it, no redirect
    else {
      var nl = String((navigator.languages && navigator.languages[0]) || navigator.language || '').toLowerCase().slice(0, 2);
      if (!nl || nl === 'ru' || nl === 'uk' || nl === 'be') return;
      to = nl === 'pl' ? 'pl' : 'en';
    }
    clear(box);
    box.lang = to;
    var a = el('a', null, LANG_HINT[to][0]);
    a.href = LANG_PATH[to]; a.hreflang = to;
    a.addEventListener('click', function () { store('otsevo.lang', to); });
    box.appendChild(a);
    var x = el('button', 'btn lang-hint-x', '×'); x.type = 'button';
    x.setAttribute('aria-label', LANG_HINT[to][1]); x.title = LANG_HINT[to][1];
    x.addEventListener('click', function () { store('otsevo.langhint', '1'); box.hidden = true; });
    box.appendChild(x);
    box.hidden = false;
  }

  // ---------------------------------------------------------------- one ticker: everything the feed has about it
  function renderAsset() {
    var box = $('asset'); clear(box);
    var tk = state.asset;
    if (!tk || !state.feed) return;
    var head = el('div', 'asset-head');
    var back = el('a', 'btn', t('asset_back')); back.href = '#main';
    head.appendChild(back);
    head.appendChild(el('h2', null, tk));
    var inList = state.watch.indexOf(tk) !== -1;
    var wb = el('button', 'btn' + (inList ? '' : ' primary'), inList ? t('asset_in') : t('asset_add')); wb.type = 'button';
    wb.disabled = inList;
    wb.addEventListener('click', function () { addWatch(tk); });
    head.appendChild(wb);
    box.appendChild(head);
    var m = state.market || {};
    var coin = (m.coins || []).filter(function (c) { return String(c.symbol).toUpperCase() === tk; })[0];
    if (coin) {
      var q = el('p', 'asset-quote');
      q.appendChild(link(coin.url, coin.name));
      q.appendChild(document.createTextNode(' · ' + t('th_price') + ': ' + money(coin.price) + ' · ' + t('th_24') + ': '));
      q.appendChild(pct(coin.chg24));
      q.appendChild(document.createTextNode(' · ' + t('th_mcap') + ': ' + money(coin.mcap)));
      box.appendChild(q);
    }
    var sp = (m.spikes || []).filter(function (r) { return String(r.symbol).toUpperCase() === tk && r.z >= 3; })[0];
    if (sp) box.appendChild(el('p', 'asset-quote', t('asset_spike', { r: num(sp.ratio, 2) })));
    var set = {}; set[tk] = 1;
    var re = tickerRe([tk]);
    var list = state.feed.items.filter(function (it) { return hasTicker(it, set, re); });
    box.appendChild(el('p', 'note', t('asset_note', { t: tk })));
    if (!list.length) { box.appendChild(el('div', 'empty', t('asset_empty', { t: tk }))); return; }
    var day = '', ul = null;
    list.forEach(function (it) {
      var d = it.date_only ? fmt.dayUTC.format(new Date(it.ts)) : fmt.day.format(new Date(it.ts));
      if (d !== day) { day = d; box.appendChild(el('h3', 'day', d)); ul = el('ul', 'feed'); box.appendChild(ul); }
      ul.appendChild(card(it, 'a-'));
    });
  }

  function upcoming() {  // central-bank meetings from today on (the snapshot can be a few hours old)
    var today = new Date(); today.setUTCHours(0, 0, 0, 0);
    return ((state.market && state.market.calendar) || []).filter(function (c) {
      return c && /^\d{4}-\d{2}-\d{2}$/.test(c.date || '') && new Date(c.date + 'T00:00:00Z') >= today;
    });
  }

  // ---------------------------------------------------------------- "last 24 hours" line on the first tab
  function renderDigest() {
    var box = $('digest'); if (!box) return;
    clear(box);
    var since = Date.now() - 864e5;
    var day = state.feed.items.filter(function (it) { return Date.parse(it.ts) >= since && (it.kind !== 'insider' || isWatched(it)); });
    var top = day.filter(function (it) { return (it.score || 0) >= MAIN_SCORE; }).length;
    var mine = day.filter(isWatched).length;
    box.appendChild(el('b', null, t('dg_h') + ' '));
    var parts = [t('dg_n', { n: day.length, m: top })];
    if (state.watch.length) parts.push(t('dg_w', { w: mine }));
    box.appendChild(document.createTextNode(parts.join('; ')));
    var cal = upcoming()[0];
    if (cal) {
      var today = new Date(); today.setUTCHours(0, 0, 0, 0);
      var n = Math.round((new Date(cal.date + 'T00:00:00Z') - today) / 864e5);
      box.appendChild(document.createTextNode('; '));
      var a = el('a', null, t('dg_cal', { e: L(cal.label), d: n <= 0 ? t('today') : fmt.date.format(new Date(cal.date + 'T00:00:00Z')) }));
      a.href = '#calendar';
      box.appendChild(a);
    }
    if (!/\.$/.test(box.textContent)) box.appendChild(document.createTextNode('.'));
  }

  function renderUpdated() {
    var g = state.feed.generated_at;
    var age = Date.now() - Date.parse(g);
    var stale = age > 90 * 60000, late = !stale && age > 40 * 60000;
    var srcs = state.status ? state.status.sources : [];
    var ok = srcs.filter(function (s) { return s.ok; }).length;
    var u = $('updated');
    u.className = 'updated' + (stale ? ' stale' : late ? ' late' : '');
    u.textContent = t('updated', { ago: ago(g), at: fmt.full.format(new Date(g)), ok: ok, n: srcs.length }) + (stale ? t('stale_all') : late ? t('stale_warn') : '');
    if (!state.status) { $('alert').hidden = true; return; }
    var staleSrc = state.status.sources.filter(function (s) { return s.stale; }).map(function (s) { return SHORT[s.id] || L(s.name); });
    var b = $('alert');
    if (staleSrc.length) { b.hidden = false; b.className = 'updated stale'; b.textContent = t('stale_src', { list: staleSrc.join(', ') }); }
    else b.hidden = true;  // a short outage shows only on the Sources tab, not on the first screen
  }

  function renderStats() {
    var since = Date.now() - 7 * 24 * 3600 * 1000;
    var c = { listing: 0, delisting: 0, hack: 0, halt: 0, filing: 0, reg: 0 };
    state.feed.items.forEach(function (it) {
      if (Date.parse(it.ts) < since) return;
      if (it.kind in c) c[it.kind]++;
      if (it.market === 'reg') c.reg++;
    });
    var box = $('stats'); clear(box);
    [['listing', 'k=listing'], ['delisting', 'k=delisting'], ['hack', 'k=hack'], ['halt', 'k=halt'], ['filing', 'k=filing'], ['reg', 'm=reg']].forEach(function (d) {
      var s = el('a', 'stat');
      s.href = '#feed&' + d[1];
      s.appendChild(el('b', null, c[d[0]]));
      s.appendChild(el('span', null, t('st_' + d[0]) + t('st_7d')));
      box.appendChild(s);
    });
  }

  function renderChips() {
    var box = $('markets'); clear(box);
    MARKETS.forEach(function (m) {
      var n = state.feed.items.filter(function (it) { return baseFilter(it) && dirOk(it) && (m === 'all' || it.market === m); }).length;
      var b = el('button', 'chip', t('m_' + m));
      b.type = 'button';
      b.setAttribute('aria-pressed', state.market_f === m ? 'true' : 'false');
      b.appendChild(el('span', 'n', n));
      b.addEventListener('click', function () {
        state.market_f = m; state.kind = 'all';
        refilter('feed');
        var again = $('markets').querySelectorAll('.chip')[MARKETS.indexOf(m)];
        if (again) again.focus();
      });
      box.appendChild(b);
    });
  }

  function renderKinds() {
    var s = $('kind'); clear(s);
    var counts = {};
    state.feed.items.forEach(function (it) {
      if (baseFilter(it) && dirOk(it) && inMarket(it)) counts[it.kind] = (counts[it.kind] || 0) + 1;
    });
    var all = el('option', null, t('all_kinds')); all.value = 'all'; s.appendChild(all);
    KINDS.forEach(function (k) {
      if (!counts[k] && state.kind !== k) return;
      var o = el('option', null, t('k_' + k) + ' (' + (counts[k] || 0) + ')'); o.value = k; s.appendChild(o);
    });
    s.value = state.kind;
  }

  // ---------------------------------------------------------------- translation (on-device, Chrome Translator API)
  var SRC_LANG = { upbit: 'ko', knf: 'pl' };
  var trCache = {}, trJobs = {}, trQueue = Promise.resolve();
  function trSupported() { return typeof self !== 'undefined' && 'Translator' in self; }
  var trFailed = {};  // per "src>target": one missing model must not disable the others
  function translator(src, target) {
    var key = src + '>' + target;
    if (!trJobs[key]) {
      trJobs[key] = self.Translator.create({ sourceLanguage: src, targetLanguage: target })
        .catch(function (e) { delete trJobs[key]; throw e; });
    }
    return trJobs[key];
  }
  // Korean-only titles (Upbit) are unreadable for most visitors: lead with the tickers, keep the original below
  function koTitle(it) {
    if (!/[\uac00-\ud7af]/.test(it.title || '') || !it.tickers || !it.tickers.length) return '';
    return (SHORT[it.source] || it.source) + ': ' + it.tickers.slice(0, 8).join(', ');
  }
  function addTranslation(li, titleNode, it) {
    var src = SRC_LANG[it.source] || 'en';
    if (!state.tr || !trSupported() || src === lang || !it.title) return;
    var key = lang + '|' + it.id;
    var box = el('div', 'tr');
    box.appendChild(el('span', 'tr-k', t('tr_label')));
    var txt = el('span', null, trCache[key] || t('tr_wait'));
    txt.setAttribute('data-tr', key);
    box.appendChild(txt);
    li.insertBefore(box, titleNode.nextSibling);
    if (trCache[key]) return;
    if (trFailed[src + '>' + lang]) { box.remove(); return; }
    var target = lang;
    trQueue = trQueue.then(function () {
      if (trCache[key]) return trCache[key];
      if (!box.isConnected || lang !== target) return null;  // card re-rendered or language switched meanwhile
      return translator(src, target).then(function (tr) { return tr.translate(it.title); });
    }).then(function (out) {
      if (out === null) return;
      trCache[key] = String(out || '').slice(0, 400);
      document.querySelectorAll('[data-tr="' + key + '"]').forEach(function (n) { n.textContent = trCache[key]; });
      if (!trCache[key]) box.remove();
    }, function () {
      box.remove();
      if (!trFailed[src + '>' + target]) {
        trFailed[src + '>' + target] = true;
        $('tr-note-feed').textContent = $('tr-note-main').textContent = t('tr_unsupported');
      }
    });
  }

  // ---------------------------------------------------------------- "Главное"
  var MAIN_SCORE = 90;
  function renderMain() {
    var box = $('main-list'); clear(box);
    var list = state.feed.items.filter(function (it) {
      return (it.score || 0) >= MAIN_SCORE && dirOk(it) && (!state.onlyWatch || isWatched(it));
    });
    if (!list.length) { box.appendChild(el('div', 'empty', t(state.onlyWatch ? 'main_empty_watch' : state.dir !== 'all' ? 'empty' : 'main_empty'))); return; }
    var day = '', ul = null;
    list.forEach(function (it) {
      var d = it.date_only ? fmt.dayUTC.format(new Date(it.ts)) : fmt.day.format(new Date(it.ts));
      if (d !== day) { day = d; box.appendChild(el('h3', 'day', d)); ul = el('ul', 'feed'); box.appendChild(ul); }
      ul.appendChild(card(it, true));
    });
  }

  function renderBuzz() {
    var box = $('buzz-list'); clear(box);
    var b = state.buzz;
    $('buzz-note').textContent = t('buzz_note', { min: b ? b.min_publishers || 2 : 2 });
    if (!b || !b.items.length) { box.appendChild(el('div', 'empty', t('buzz_empty'))); renderBuzzSources(); return; }
    var day = '', ul = null;
    b.items.forEach(function (it) {
      var d = fmt.day.format(new Date(it.last_ts));
      if (d !== day) { day = d; box.appendChild(el('h3', 'day', d)); ul = el('ul', 'feed'); box.appendChild(ul); }
      var li = el('li', 'card buzz');
      var tm = el('time', null, fmt.time.format(new Date(it.last_ts)));
      tm.dateTime = it.last_ts; tm.title = fmt.full.format(new Date(it.last_ts));
      li.appendChild(tm);
      var lab = el('div', 'label');
      lab.appendChild(el('span', 'k buzzdot' + (it.official ? ' ok' : '')));
      lab.appendChild(document.createTextNode(t('buzz_n', { n: it.n })));
      li.appendChild(lab);
      var title = el('div', 'title');
      title.appendChild(el('span', null, it.title));
      li.appendChild(title);
      var srcs = el('ul', 'buzz-src');
      (it.sources || []).forEach(function (s) {
        var row = el('li');
        row.appendChild(el('b', null, s.name + (s.via === 'tg' ? ' · ' + t('buzz_tg') : '') + ': '));
        row.appendChild(link(s.url, s.title));
        srcs.appendChild(row);
      });
      li.appendChild(srcs);
      var off = el('div', 'buzz-off' + (it.official ? ' yes' : ''));
      if (it.official) {
        off.appendChild(el('b', null, t('buzz_conf') + (SHORT[it.official.source] || it.official.source) + ' — '));
        off.appendChild(link(it.official.url, it.official.title));
      } else off.textContent = t('buzz_unconf');
      li.appendChild(off);
      var meta = el('div', 'meta');
      (it.tickers || []).slice(0, 6).forEach(function (tk) { meta.appendChild(tickerLink(tk)); });
      if (meta.firstChild) li.appendChild(meta);
      ul.appendChild(li);
    });
    renderBuzzSources();
  }
  function renderBuzzSources() {
    var box = $('buzz-sources'); clear(box);
    var b = state.buzz;
    if (!b || !Array.isArray(b.sources)) return;
    box.appendChild(el('h2', null, t('buzz_src_h')));
    box.appendChild(el('p', 'note', t('buzz_src_note')));
    box.appendChild(table([t('th_src'), t('th_status'), t('th_count'), t('th_last'), t('th_note')],
      b.sources.map(function (s) {
        var st = el('span', 'badge ' + (s.ok ? 'ok' : 'bad'), s.ok ? t('ok') : t('down'));
        return [link(s.url, s.name), st, String(s.count || 0), s.last_ok ? fmt.full.format(new Date(s.last_ok)) : '—',
          el('span', 'muted', s.error ? t('kept') + errCode(s.error) : '')];
      }), [2]));
  }

  function impactMore(it) {  // impact-more.js: typical mechanics, deadlines, what to check
    var tbl = (window.OTSEVO_IMPACT_MORE || {})[lang] || {};
    var key = it.impact || it.kind;
    return tbl[key] || tbl[String(key).split(':')[0]] || tbl[it.kind] || '';
  }
  function impactText(it) {
    var tbl = (window.OTSEVO_IMPACT || {})[lang] || {};
    var key = it.impact || it.kind;
    return tbl[key] || tbl[String(key).split(':')[0]] || tbl[it.kind] || '';
  }

  function card(it, inMain) {
    var prefix = typeof inMain === 'string' ? inMain : inMain ? 'm-' : 'e-';
    var li = el('li', 'card' + (isWatched(it) ? ' hl' : '') + (isNew(it) ? ' is-new' : '') + (it.id === state.focus && prefix === 'e-' ? ' focus' : ''));
    li.id = prefix + it.id;
    var t1 = el('time', null, it.date_only ? '—' : fmt.time.format(new Date(it.ts)));
    t1.dateTime = it.ts;
    t1.title = it.date_only ? fmt.date.format(new Date(it.ts)) : fmt.full.format(new Date(it.ts));
    if (!it.date_only && Date.now() - Date.parse(it.ts) < 864e5) {  // under 24 h: also "12 min" / "3 h", refreshed every minute
      var rel = el('span', 'rel', relText(it.ts));
      rel.setAttribute('data-ts', it.ts);
      t1.appendChild(rel);
    }
    li.appendChild(t1);
    var lab = el('div', 'label');
    lab.appendChild(el('span', 'k' + (HOT[it.kind] ? ' hot' : '')));
    lab.appendChild(document.createTextNode(L(it.label)));
    if (isNew(it)) lab.appendChild(el('span', 'badge new', t('is_new')));
    li.appendChild(lab);
    var trades = tradeLinks(it);
    if (typeof it.score === 'number' && (it.score >= 60 || it.dir)) {  // low-score items without a direction: no badge noise
      var sc = el('div', 'score');
      sc.title = t('dir_hint');
      sc.appendChild(el('span', 'imp' + (it.score >= 90 ? ' top' : it.score >= 80 ? ' mid' : ''), t('imp') + it.score));
      if (it.dir) sc.appendChild(el('span', 'dir ' + it.dir, t('dir_' + it.dir)));
      // label + score share one line, above the title
      lab.appendChild(sc);
    }
    var title = el('div', 'title'), kt = koTitle(it);
    title.appendChild(link(it.url, kt || it.title));
    li.appendChild(title);
    if (kt) { var orig = el('div', 'orig muted', it.title); orig.lang = 'ko'; li.appendChild(orig); }
    addTranslation(li, title, it);
    var ex = L(it.extra) || it.desc;
    if (ex && ex !== it.title) li.appendChild(el('div', 'extra', ex));
    var imp = impactText(it);
    if (imp) {
      var box;
      if (prefix === 'e-' || prefix === 'a-') {  // long lists: the typical scenario stays one tap away
        box = el('details', 'impact');
        box.appendChild(el('summary', null, t('impact_h')));
      } else {
        box = el('div', 'impact');
        box.appendChild(el('b', null, t('impact_h')));
      }
      box.appendChild(el('span', null, imp));
      var more = impactMore(it);
      if (more) {
        var mp = el('p', 'impact-more');
        mp.appendChild(el('b', null, t('impact_more_h') + ' '));
        mp.appendChild(document.createTextNode(more));
        box.appendChild(mp);
      }
      li.appendChild(box);
    }
    var meta = el('div', 'meta');
    meta.appendChild(el('span', null, t('src') + (SHORT[it.source] || it.source)));
    // detection delay: shown when the collector saw it 5+ minutes after the publication time
    if (it.first_seen && !it.date_only && ISO_RE.test(it.first_seen) && Date.parse(it.first_seen) - Date.parse(it.ts) >= 5 * 60000) {
      var fs = el('span', 'muted found', t('found_at', { t: fmt.time.format(new Date(it.first_seen)) }));
      fs.title = t('found_hint');
      meta.appendChild(fs);
    }
    (it.tickers || []).slice(0, 6).forEach(function (tk) { meta.appendChild(tickerLink(tk)); });
    if (isWatched(it)) meta.appendChild(el('span', 'badge hot', t('in_list')));
    trades.forEach(function (x) {
      var a = link(x[2], (x[3] ? t('quote_on') + x[1] + ' (' + x[0] + ')' : t('trade_on') + x[0] + ': ' + x[1]) + ' ↗');
      a.className = 'trade'; a.title = t('trade_hint');
      meta.appendChild(a);
    });
    var perm = el('a', 'perm', t('share'));
    perm.href = '#feed&e=' + it.id;
    perm.title = t('copy_link');
    perm.addEventListener('click', function (e) {
      if (e.ctrlKey || e.metaKey || e.shiftKey || e.button === 1) return;  // let the browser open a new tab
      e.preventDefault();
      var url = location.href.split('#')[0] + '#feed&e=' + it.id;
      var text = L(it.label) + ': ' + it.title + ' — ' + t('share_text');
      function copied() { toast('✓ ' + t('copied')); }
      if (navigator.share && matchMedia('(pointer: coarse)').matches) {
        navigator.share({ title: L(it.label), text: text, url: url }).catch(function () { /* cancelled */ });
      } else if (navigator.clipboard) navigator.clipboard.writeText(url).then(copied, function () { /* ignore */ });
    });
    meta.appendChild(perm);
    if (window.OTSEVO_FEEDBACK && prefix !== 's-') {
      [['error', 'fb_err'], ['noise', 'fb_noise']].forEach(function (f) {
        var fb = el('button', 'fb', t(f[1])); fb.type = 'button'; fb.title = t(f[1] + '_t');
        fb.addEventListener('click', function () {
          fb.disabled = true;
          window.OTSEVO_FEEDBACK(it.id, f[0]).then(function () { fb.textContent = '✓ ' + t(f[1]); toast(t('fb_thanks')); },
            function (e) {
              fb.disabled = false;
              var lg = $('acc-open');  // signed out: feedback needs an account, open the sign-in form
              if (e && e.message === 'nosession' && lg && !lg.hidden) lg.click(); else toast(t('fb_fail'));
            });
        });
        meta.appendChild(fb);
      });
    }
    li.appendChild(meta);
    return li;
  }
  function tickerLink(tk) {
    var v = String(tk).toUpperCase();
    if (!/^[A-Z0-9.]{1,12}$/.test(v)) return el('span', 'tk', tk);
    var a = el('a', 'tk', tk);
    a.href = '#asset&t=' + encodeURIComponent(v); a.title = t('asset_open');
    return a;
  }

  function renderFilterCount() {
    var n = (state.dir !== 'all') + (state.kind !== 'all') + state.onlyWatch + state.onlyNew + state.showInsider;
    $('f-count').textContent = n ? '(' + n + ')' : '';
  }
  function renderFeed() {
    renderAllDirs(); renderFilterCount();
    var box = $('feed'); clear(box);
    var list = filtered();
    $('count').textContent = t('count') + list.length;
    if (!list.length) {
      var em = el('div', 'empty');
      em.appendChild(el('p', null, state.onlyWatch && !state.watch.length ? t('empty_watch') : (state.onlyNew && state.lastSeen && !state.q ? t('empty_new') : t('empty'))));
      if (!(state.onlyWatch && !state.watch.length)) {
        var rb = el('button', 'btn', t('reset_f')); rb.type = 'button';
        rb.addEventListener('click', function () { $('reset').click(); });
        em.appendChild(rb);
      }
      box.appendChild(em);
      $('more').hidden = true;
      return;
    }
    var day = '', ul = null;
    list.slice(0, state.shown).forEach(function (it) {
      var d = it.date_only ? fmt.dayUTC.format(new Date(it.ts)) : fmt.day.format(new Date(it.ts));
      if (d !== day) {
        day = d;
        box.appendChild(el('h3', 'day', d));
        ul = el('ul', 'feed'); box.appendChild(ul);
      }
      ul.appendChild(card(it));
    });
    $('more').hidden = list.length <= state.shown;
  }

  function focusItem(id) {
    var list = filtered();
    var idx = -1;
    for (var i = 0; i < list.length; i++) if (list[i].id === id) { idx = i; break; }
    if (idx === -1) return;
    if (idx >= state.shown) { state.shown = idx + 10; renderFeed(); }
    var node = $('e-' + id);
    if (node) { node.setAttribute('tabindex', '-1'); node.scrollIntoView({ block: 'center' }); node.focus({ preventScroll: true }); }
  }

  function renderWatch() {
    var box = $('watchlist'); clear(box);
    renderWatchOnly();
    state.watch.forEach(function (w) {
      var tg = el('span', 'tag', w);
      var x = el('button', null, '×'); x.type = 'button'; x.setAttribute('aria-label', t('remove') + w);
      x.addEventListener('click', function () {
        state.watch = state.watch.filter(function (v) { return v !== w; });
        saveWatch(); renderWatch(); afterWatch();
      });
      tg.appendChild(x); box.appendChild(tg);
    });
    // empty list: one tap on a popular ticker makes the feed personal right away
    var sug = $('watch-suggest'); clear(sug);
    var bar = $('watchbar'), onb = $('watch-onb');
    // first visit after sign-in: one skippable hint, no multi-step wizard
    var showOnb = !state.watch.length && read('otsevo.onboard') !== '1';
    bar.classList.toggle('onboard', showOnb);
    clear(onb); onb.hidden = !showOnb;
    if (showOnb) {
      onb.appendChild(el('span', null, t('onb_h') + ' '));
      var sk = el('button', 'btn link', t('onb_skip')); sk.type = 'button';
      sk.addEventListener('click', function () { store('otsevo.onboard', '1'); renderWatch(); });
      onb.appendChild(sk);
    }
    if (state.watch.length) { sug.hidden = true; if (read('otsevo.onboard') !== '1') store('otsevo.onboard', '1'); return; }
    sug.hidden = false;
    sug.appendChild(el('span', 'muted', t('popular')));
    POPULAR.forEach(function (v) {
      var b = el('button', 'chip', '+ ' + v); b.type = 'button';
      b.addEventListener('click', function () { addWatch(v); var f = $('watch-input'); if (f) f.focus(); });
      sug.appendChild(b);
    });
  }

  function table(head, rows, numCols) {
    var wrap = el('div', 'tbl-wrap'), tb0 = el('table'), th = el('thead'), tr = el('tr');
    head.forEach(function (h, i) { var c = el('th', numCols.indexOf(i) !== -1 ? 'num' : null, h); c.scope = 'col'; tr.appendChild(c); });
    th.appendChild(tr); tb0.appendChild(th);
    var tb = el('tbody');
    rows.forEach(function (r) {
      var row = el('tr');
      r.forEach(function (v, i) {
        var td = el('td', numCols.indexOf(i) !== -1 ? 'num' : null);
        if (v instanceof Node) td.appendChild(v); else td.textContent = v;
        row.appendChild(td);
      });
      tb.appendChild(row);
    });
    tb0.appendChild(tb); wrap.appendChild(tb0);
    return wrap;
  }

  function spark(hist) {
    var bars = '▁▂▃▄▅▆▇█';
    var s = el('span', 'spark');
    (hist || []).forEach(function (z) {
      var lvl = Math.max(0, Math.min(7, Math.round((z + 1) * 1.4)));
      var b = el('span', z >= 3 ? 'hot' : null, bars[lvl]);
      b.title = 'z = ' + num(z, 1);
      s.appendChild(b);
    });
    return s;
  }

  function renderMarket() {
    var m = state.market || {};
    var sp = $('spikes'); clear(sp);
    if (m.spikes && m.spikes.length) {
      sp.appendChild(table([t('th_coin'), t('th_ratio'), t('th_z'), t('th_hist'), t('th_price'), t('th_24'), t('th_hour')],
        m.spikes.map(function (r) {
          var ratio = el('span', r.z >= 3 ? 'badge hot' : null, r.ratio === null ? '—' : '×' + num(r.ratio, 2));
          var z = el('span', null, num(r.z, 1));
          if (r.streak >= 2) { z.appendChild(document.createTextNode(' ')); z.appendChild(el('span', 'badge hot', t('streak', { n: r.streak }))); }
          return [link(r.url, r.symbol), ratio, z, spark(r.hist), money(r.close), pct(r.chg24), fmt.time.format(new Date(r.hour))];
        }), [1, 2, 4, 5, 6]));
    } else sp.appendChild(el('div', 'empty', t('no_cb')));
    var cg = $('coins'); clear(cg);
    if (m.coins && m.coins.length) {
      cg.appendChild(table(['#', t('th_coin'), t('th_price'), t('th_24'), t('th_vol'), t('th_mcap')],
        m.coins.map(function (c, i) {
          var name = el('span'); name.appendChild(link(c.url, c.name)); name.appendChild(el('span', 'muted', ' ' + c.symbol));
          return [String(i + 1), name, money(c.price), pct(c.chg24), money(c.vol24), money(c.mcap)];
        }), [2, 3, 4, 5]));
    } else cg.appendChild(el('div', 'empty', t('no_cg')));
    $('market-updated').textContent = m.generated_at ? t('snapshot', { at: fmt.full.format(new Date(m.generated_at)), ago: ago(m.generated_at) }) : '';
  }

  function renderCalendar() {
    var box = $('calendar'); clear(box);
    var cal = upcoming();
    if (!cal.length) { box.appendChild(el('div', 'empty', t('no_cal'))); return; }
    var ics = el('p', 'ics');
    var ia = el('a', 'btn', '📅 ' + t('ics')); ia.href = '/calendar.ics'; ia.setAttribute('download', 'otsevo-central-banks.ics');
    ics.appendChild(ia);
    ics.appendChild(el('span', 'muted', ' ' + t('ics_note')));
    box.appendChild(ics);
    var today = new Date(); today.setUTCHours(0, 0, 0, 0);
    box.appendChild(table([t('th_date'), t('th_event'), t('th_in')], cal.map(function (c) {
      var d = new Date(c.date + 'T00:00:00Z');
      var n = Math.round((d - today) / 86400000);
      return [fmt.date.format(d), link(c.url, L(c.label)), n <= 0 ? t('today') : n + t('days')];
    }), [2]));
  }

  function renderSources() {
    var box = $('sources'); clear(box);
    if (!state.status) return;
    box.appendChild(table([t('th_src'), t('th_status'), t('th_count'), t('th_last'), t('th_note')],
      state.status.sources.map(function (s) {
        var st = el('span', 'badge ' + (s.ok ? 'ok' : 'bad'), s.ok ? t('ok') : t('down'));
        var note = el('span', 'muted', s.error ? t('kept') + errCode(s.error) : (s.warning || ''));
        return [link(s.url, L(s.name)), st, String(s.count), s.last_ok ? fmt.full.format(new Date(s.last_ok)) : '—', note];
      }), [2]));
    var cells = box.querySelectorAll('td:last-child');
    for (var i = 0; i < cells.length; i++) cells[i].className = 'note';
  }

  // ---------------------------------------------------------------- tabs
  function currentTab() {
    if (!$('panel-asset').hidden) return 'asset';
    return TABS.filter(function (x) { return $('tab-' + x).getAttribute('aria-selected') === 'true'; })[0] || 'main';
  }
  function showTab(name) {
    TABS.forEach(function (tb) {
      $('tab-' + tb).setAttribute('aria-selected', tb === name ? 'true' : 'false');
      $('tab-' + tb).tabIndex = tb === (name === 'asset' ? 'main' : name) ? 0 : -1;
      $('panel-' + tb).hidden = tb !== name;
    });
    $('panel-asset').hidden = name !== 'asset';
    if (name === 'asset' && state.feed) renderAsset();
    var sel = $('tab-' + name);
    if (sel && sel.scrollIntoView) sel.scrollIntoView({ inline: 'nearest', block: 'nearest' });
    tabEdge();
  }
  function tabEdge() {  // fade hint on the right while more tabs are hidden
    var bar = document.querySelector('.tabs');
    if (bar) bar.classList.toggle('at-end', bar.scrollLeft + bar.clientWidth >= bar.scrollWidth - 4);
  }

  // ---------------------------------------------------------------- wiring
  document.addEventListener('DOMContentLoaded', function () {
    makeFormats();
    applyStatic();
    var tab0 = readHash();
    showTab(tab0);
    $('q').value = state.q;
    stickyCta();

    TABS.forEach(function (tb, i) {
      var b = $('tab-' + tb);
      b.addEventListener('click', function () { writeHash(tb); showTab(tb); });
      b.addEventListener('keydown', function (e) {
        var n = e.key === 'Home' ? TABS[0] : e.key === 'End' ? TABS[TABS.length - 1] :
          e.key === 'ArrowRight' ? TABS[(i + 1) % TABS.length] : e.key === 'ArrowLeft' ? TABS[(i - 1 + TABS.length) % TABS.length] : null;
        if (!n) return;
        e.preventDefault();
        $('tab-' + n).focus(); $('tab-' + n).click();
      });
    });
    window.addEventListener('hashchange', function () {
      var tb = readHash(); showTab(tb); $('q').value = state.q; state.shown = PAGE;
      if (tb === 'asset') { var pa = $('panel-asset'); if (pa.getBoundingClientRect().top < 0) pa.scrollIntoView({ block: 'start' }); }
      if (state.feed) { renderChips(); renderKinds(); renderFeed(); renderMain(); renderGate(); if (state.focus) focusItem(state.focus); }
    });

    var skip = document.querySelector('.skip');
    if (skip) skip.addEventListener('click', function (e) { e.preventDefault(); var c = $('content'); if (c) c.focus(); });
    // browsers that restore form state can show boxes ticked that the state does not have
    $('only-new').checked = state.onlyNew; $('show-insider').checked = state.showInsider; $('only-watch').checked = state.onlyWatch;

    $('lang').addEventListener('change', function (e) {
      var next = I18N[e.target.value] ? e.target.value : 'ru';
      store('otsevo.lang', next);
      // each language has its own URL (/, /pl/, /en/): go there so the address matches the language
      var to = LANG_PATH[next];
      if (location.pathname !== to || /[?&]lang=/.test(location.search)) {
        e.target.value = lang;  // a page restored by Back (bfcache) keeps showing its own language in the select
        location.assign(to + location.hash);
        return;
      }
      lang = next;
      makeFormats(); applyStatic(); renderIntro(); renderAll();
    });
    renderIntro();
    renderLangHint();
    var wide = window.matchMedia('(min-width: 769px)');
    function syncFilters() { $('more-filters').open = wide.matches; }
    syncFilters();
    if (wide.addEventListener) wide.addEventListener('change', syncFilters);
    $('retry').addEventListener('click', function () { load(); });
    var bar = document.querySelector('.tabs');
    bar.addEventListener('scroll', tabEdge, { passive: true });
    // sticky day headers sit right under the sticky tabs
    function tabsH() { if (bar.offsetHeight) document.documentElement.style.setProperty('--tabs-h', bar.offsetHeight + 'px'); }
    tabsH();
    window.addEventListener('resize', function () { tabEdge(); tabsH(); });

    var timer = null;
    $('q').addEventListener('input', function (e) {
      clearTimeout(timer);
      timer = setTimeout(function () { state.q = e.target.value.trim().toLowerCase(); refilter('feed'); }, 150);
    });
    $('kind').addEventListener('change', function (e) { state.kind = e.target.value; refilter('feed'); });
    function toggle(id, key) {
      $(id).addEventListener('change', function (e) { state[key] = e.target.checked; refilter(); });
    }
    toggle('show-insider', 'showInsider'); toggle('only-new', 'onlyNew');
    function flipWatch(on) { setOnlyWatch(on); writeHash(currentTab()); afterWatch(); }
    $('only-watch').addEventListener('change', function (e) { flipWatch(e.target.checked); });
    $('watch-only').addEventListener('click', function () { flipWatch(!state.onlyWatch); });
    state.tr = read('otsevo.tr') === '1' && trSupported();
    ['tr-feed', 'tr-main'].forEach(function (id) {
      $(id).checked = state.tr;
      $(id).addEventListener('change', function (e) {
        var on = e.target.checked;
        if (on && !trSupported()) {
          e.target.checked = false;
          $('tr-note-feed').textContent = $('tr-note-main').textContent = t('tr_unsupported');
          return;
        }
        state.tr = on; store('otsevo.tr', on ? '1' : '0');
        $('tr-feed').checked = $('tr-main').checked = on;
        renderFeed(); renderMain();
      });
    });
    $('more').addEventListener('click', function () { state.shown += PAGE; renderFeed(); });
    $('reset').addEventListener('click', function () {
      clearTimeout(timer);
      state.market_f = 'all'; state.kind = 'all'; state.q = ''; state.onlyNew = false; state.showInsider = false; state.dir = 'all';
      setOnlyWatch(false);
      $('q').value = ''; $('only-new').checked = false; $('show-insider').checked = false;
      renderWatchOnly(); refilter('feed');
    });
    $('watch-form').addEventListener('submit', function (e) {
      e.preventDefault();
      var inp = $('watch-input');
      var v = inp.value.trim().toUpperCase().replace(/^\$/, '');
      if (!/^[A-Z0-9.]{1,12}$/.test(v)) { inp.setCustomValidity(t('bad_ticker')); inp.reportValidity(); return; }
      inp.setCustomValidity('');
      inp.value = '';
      addWatch(v);
    });
    $('watch-input').addEventListener('input', function () { this.setCustomValidity(''); });

    var up = $('to-top');
    up.addEventListener('click', function () { window.scrollTo({ top: 0, behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth' }); var c = $('content'); if (c) c.focus({ preventScroll: true }); });
    window.addEventListener('scroll', function () { up.hidden = window.scrollY < window.innerHeight * 2; }, { passive: true });

    renderWatch();
    load();
    setInterval(function () { if (!document.hidden) load(); }, REFRESH_MS);
    setInterval(function () { if (!document.hidden) tick(); }, 60000);
    document.addEventListener('visibilitychange', function () {
      seenOnLeave();
      if (!document.hidden && state.feed) { tick(); if (Date.now() - Date.parse(state.feed.generated_at) > REFRESH_MS) load(); }
    });
    window.addEventListener('pagehide', function () { if (state.feed && Date.now() - openedAt > 120000) markSeen(false); });
    // account.js: a newer "read" mark came from another device
    document.addEventListener('otsevo:seen', function () {
      var s = loadSeen();
      if (s && (!state.lastSeen || Date.parse(s) > Date.parse(state.lastSeen))) { state.lastSeen = s; renderAll(); }
    });
    try {
      if (sessionStorage.getItem('otsevo.welcome') === '1') { sessionStorage.removeItem('otsevo.welcome'); setTimeout(function () { toast(t('welcome')); }, 400); }
    } catch (e) { /* storage blocked */ }
  });
})();
