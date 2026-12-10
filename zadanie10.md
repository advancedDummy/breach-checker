# 1. Utwardzenie backendu i usługi `log`

Stan Podów:

```
NAME                       READY   STATUS             RESTARTS        AGE
backend-64646d946d-bsbpf   0/1     CrashLoopBackOff   6 (4m28s ago)   10m
backend-64646d946d-mhsx6   0/1     CrashLoopBackOff   6 (4m10s ago)   10m
```

Linia błędu:

```
FileNotFoundError: [Errno 2] No usable temporary directory found in ['/tmp', '/var/tmp', '/usr/tmp', '/app']
```


Wynik poleceń `exec`:

```
PS C:\Users\mtlc2\Documents\breach-checker> kubectl exec deployment/backend -- id
uid=999(appuser) gid=999(appuser) groups=999(appuser)

PS C:\Users\mtlc2\Documents\breach-checker> kubectl exec deployment/backend -- touch /etc/test
touch: cannot touch '/etc/test': Read-only file system
command terminated with exit code 1

PS C:\Users\mtlc2\Documents\breach-checker> kubectl exec deployment/backend -- touch /tmp/test

PS C:\Users\mtlc2\Documents\breach-checker> kubectl exec deployment/backend -- grep CapEff /proc/1/status
CapEff: 0000000000000000

PS C:\Users\mtlc2\Documents\breach-checker> kubectl exec deployment/log -- touch /app/test
touch: cannot touch '/app/test': Read-only file system
command terminated with exit code 1
```

> **Który klucz z docker-compose.yml odpowiada któremu polu w manifeście, dlaczego strona działała, choć nowy Pod się nie uruchamiał (co Deployment robi ze starymi Podami przy zmianie wzoru Poda), i co oznacza CapEff: 0000000000000000?**
>
> W Docker Compose ustawienia bezpieczeństwa kontenera definiuje się w sekcji `security_opt`, `read_only` i `cap_drop`. W Kubernetes odpowiadają im pola w `securityContext`. Gdy zmieniamy wzór Poda, Kubernetes tworzy nowy ReplicaSet i stopniowo uruchamia nowe Pody. Stare Pody mogą nadal obsługiwać ruch, dopóki nowe nie będą gotowe. Dzięki temu aplikacja może pozostać dostępna nawet, gdy nowe Pody mają problemy z uruchomieniem. `CapEff` oznacza Effective Capabilities, czyli zestaw uprawnień jądra Linux aktualnie dostępnych dla procesu. `CapEff: 0000000000000000` oznacza, że proces nie posiada żadnych aktywnych Linux capabilities.

# 2. Dane w `emptyDir` i cache

Po pierwszym `curl`:

```
{"found":false}
```

Dodanie do bazy:

```
INSERT 0 1
```

Usunięcie wpisu z Redis:

```
1
```

Po drugim `curl`:

```
{"found":true}
```

`count` z tabeli `leaked_hashes`:

```
 count 
-------
    89
(1 row)
```

Logi backendu:

```
backend-1  | check: hash=bc454... cache=miss
backend-1  | check: hash=bc454... cache=miss
backend-1  | check: hash=bc454... cache=hit
backend-1  | check: hash=bc454... cache=miss
```

> **dlaczego po usunięciu Poda bazy backend nadal odpowiadał true, choć skrótu w bazie już nie było, co się stało z danymi bazy i dlaczego init.sql wykonał się ponownie, oraz czym ten wynik różni się od zachowania wolumenu pgdata w Compose po docker compose down i up?**
>
> Po usunięciu Poda bazy backend nadal zwracał true, ponieważ Redis przechowywał wcześniej zapisaną odpowiedź dla badanego skrótu. Backend odczytał wynik z cache (cache=hit), zamiast ponownie sprawdzać PostgreSQL. Dane PostgreSQL znajdowały się w woluminie emptyDir, którego czas życia jest powiązany z konkretnym Podem. Po usunięciu Poda wolumin został usunięty razem z jego danymi. Nowy Pod otrzymał pusty wolumin, dlatego PostgreSQL ponownie wykonał skrypt init.sql, tworząc tabelę i importując początkową próbkę danych. W Docker Compose zachowanie jest inne, jeśli pgdata jest nazwanym woluminem (named volume). Polecenie docker compose down domyślnie nie usuwa takich woluminów, więc po ponownym docker compose up dane PostgreSQL pozostają zachowane.