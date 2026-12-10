# 1. Metryki usługi `log`

Linie `log_attempts_total` z polecenia `docker-compose exec prometheus wget -qO- http://log:5001/metrics`:

```
log_attempts_total{found="true"} 4.0
log_attempts_total{found="false"} 1.0
```

Wartości dla `found="true"` i `found="false"` odczytane z panelu w Grafanie:

```
{__name__="log_attempts_total", found="true", instance="log:5001", job="log"} = 4
{__name__="log_attempts_total", found="false", instance="log:5001", job="log"} = 1
```

> **Dlaczego etykietą licznika jest tylko `found`, a nie `hash_prefix` (dwa powody: prywatność i liczba szeregów czasowych w Prometheusie), co się dzieje z licznikiem po `docker compose up -d --build log` i dlaczego?**
>
> Licznik posiada etykietę `found`, ponieważ pozwala ona rozróżnić próby zakończone znalezieniem hasha od tych, w których nie został on znaleziony. Nie używamy etykiety `hash_prefix`, bo nie chcemy ujawniać w systemie monitorowania informacji związanych z konkretnymi sprawdzeniami. Drugim powodem jest to duża liczba różnych prefiksów powodowałaby powstawanie wielu osobnych serii danych.
>
>Po wykonaniu `docker compose up -d --build log` licznik zostaje wyzerowany, ponieważ jest przechowywany w pamięci procesu aplikacji, a przebudowanie i odtworzenie kontenera uruchamia nowy proces. Dane zebrane wcześniej przez Prometheusa pozostają w jego bazie danych.

# 2. Usługa log w pipeline

[Zielone uruchomienie workflow w jobem build-log](https://github.com/advancedDummy/breach-checker/actions/runs/48446114298)

Wynik kroku `Usługa log zapisała próbę` z logu joba `verify`:

```
Run docker compose logs log | grep "'hash_prefix': '7c4a8'"
time="2026-12-10T01:11:54Z" level=warning msg="The \"GRAFANA_PASSWORD\" variable is not set. Defaulting to a blank string."
log-1  | log: {'time': '2026-12-10T01:11:54+00:00', 'hash_prefix': '7c4a8', 'found': True}
```

> **Dlaczego test dymny sprawdza log usługi log, skoro odpowiedź dla użytkownika i tak przychodzi z backendu?**
>
> Test dymny sprawdza usługę `log`, ponieważ samo otrzymanie poprawnej odpowiedzi z backendu nie oznacza, że backend prawidłowo przekazał informację o próbie do usługi logującej. Dzięki temu sprawdzamy również komunikację między usługami i potwierdzamy, że `log` rzeczywiście otrzymał i zapisał zdarzenie.

# 3. Cache - szybko, ale nieaktualnie

**Pierwsze sprawdzenie:**
Wynik curl:
`{"found":false}`

**Dodanie skrótu do bazy:**
Wynik SQL:
`INSERT 0 1`

**Drugie sprawdzenie, po dodaniu do bazy:**
Wynik curl:
`{"found":false}`

**TTL klucza Redis:**
Wynik:
`(integer) 242`

**Usunięcie klucza:**
Wynik DEL:
`(integer) 1`

**Trzecie sprawdzenie, po usunięciu klucza:**
Wynik curl:
`{"found":true}`

**Sprawdzenie przy zatrzymanym Redisie:**
Wynik curl:
`{"found":true}`

**Logi backendu:**
```
backend-1  | check: hash=bc454... cache=miss
backend-1  | 172.18.0.6 - - [10/Dec/2026 01:19:58] "POST /check HTTP/1.1" 200 -
backend-1  | 127.0.0.1 - - [10/Dec/2026 01:20:02] "GET /health HTTP/1.1" 200 -
backend-1  | 127.0.0.1 - - [10/Dec/2026 01:20:12] "GET /health HTTP/1.1" 200 -
backend-1  | 127.0.0.1 - - [10/Dec/2026 01:20:22] "GET /health HTTP/1.1" 200 -
backend-1  | check: hash=bc454... cache=hit
backend-1  | 172.18.0.6 - - [10/Dec/2026 01:20:32] "POST /check HTTP/1.1" 200 -
backend-1  | 127.0.0.1 - - [10/Dec/2026 01:20:32] "GET /health HTTP/1.1" 200 -
backend-1  | 127.0.0.1 - - [10/Dec/2026 01:20:42] "GET /health HTTP/1.1" 200 -
backend-1  | 127.0.0.1 - - [10/Dec/2026 01:20:52] "GET /health HTTP/1.1" 200 -
backend-1  | 127.0.0.1 - - [10/Dec/2026 01:21:03] "GET /health HTTP/1.1" 200 -
backend-1  | 127.0.0.1 - - [10/Dec/2026 01:21:13] "GET /health HTTP/1.1" 200 -
backend-1  | check: hash=bc454... cache=miss
backend-1  | 172.18.0.6 - - [10/Dec/2026 01:21:20] "POST /check HTTP/1.1" 200 -
backend-1  | 127.0.0.1 - - [10/Dec/2026 01:21:23] "GET /health HTTP/1.1" 200 -
backend-1  | 127.0.0.1 - - [10/Dec/2026 01:21:33] "GET /health HTTP/1.1" 200 -
backend-1  | 127.0.0.1 - - [10/Dec/2026 01:21:43] "GET /health HTTP/1.1" 200 -
backend-1  | check: hash=bc454... cache=niedostępny
```

> **Dlaczego backend odpowiadał `false`, choć skrót był w bazie, jak można by to naprawić (dwa sposoby), i co by się stało przy zatrzymanym Redisie, gdyby w `find_cached` nie było `except redis.RedisError`?**
>
> Backend odpowiadał `false`, ponieważ wcześniej zapisał taki wynik w Redisie i przy kolejnym zapytaniu pobierał go z cache'u zamiast ponownie sprawdzać bazę. Można to naprawić na dwa sposoby: skrócić TTL cache'u albo unieważniać odpowiedni wpis w Redisie po zmianie danych w bazie. Gdyby w funkcji `find_cached` nie było obsługi `except redis.RedisError`, zatrzymanie Redisa spowodowałoby nieobsłużony wyjątek i zamiast odpowiedzi z bazy backend zwróciłby błąd `HTTP 500`.