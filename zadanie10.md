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

# 3. Skalowanie i awaria usługi `log`

Wynik `nslookup backend`:

```
PS C:\Users\Miłosz\Downloads\breach-checker> kubectl exec deploy/frontend -- nslookup backend
Server:         10.96.0.10
Address:        10.96.0.10:53

** server can't find backend.cluster.local: NXDOMAIN

** server can't find backend.cluster.local: NXDOMAIN

Name:   backend.default.svc.cluster.local
Address: 10.96.250.27


** server can't find backend.svc.cluster.local: NXDOMAIN

** server can't find backend.svc.cluster.local: NXDOMAIN

command terminated with exit code 1
```

linie logów z nazwami trzech różnych Podów:

```
PS C:\Users\Miłosz\Downloads\breach-checker> kubectl logs -l app=backend --prefix --tail 10
[pod/backend-5dd5cf596-7r4hs/backend] [2026-12-10 13:58:25 +0000] [1] [INFO] Starting gunicorn 26.2.0
[pod/backend-5dd5cf596-7r4hs/backend] [2026-12-10 13:58:25 +0000] [1] [INFO] Listening at: http://0.0.0.0:5000 (1)
[pod/backend-5dd5cf596-7r4hs/backend] [2026-12-10 13:58:25 +0000] [1] [INFO] Using worker: sync
[pod/backend-5dd5cf596-7r4hs/backend] [2026-12-10 13:58:25 +0000] [7] [INFO] Booting worker with pid: 7
[pod/backend-5dd5cf596-7r4hs/backend] [2026-12-10 13:58:25 +0000] [8] [INFO] Booting worker with pid: 8
[pod/backend-5dd5cf596-7r4hs/backend] W bazie jest 89 hashy
[pod/backend-5dd5cf596-7r4hs/backend] W bazie jest 89 hashy
[pod/backend-5dd5cf596-ccskp/backend] [2026-12-07 17:34:05 +0000] [8] [INFO] Booting worker with pid: 8
[pod/backend-5dd5cf596-ccskp/backend] W bazie jest 89 hashy
[pod/backend-5dd5cf596-ccskp/backend] W bazie jest 89 hashy
[pod/backend-5dd5cf596-ccskp/backend] [2026-12-10 13:49:36 +0000] [1] [CRITICAL] WORKER TIMEOUT (pid:7)
[pod/backend-5dd5cf596-ccskp/backend] [2026-12-10 13:49:37 +0000] [7] [INFO] Worker exiting (pid: 7)
[pod/backend-5dd5cf596-ccskp/backend] [2026-12-10 13:49:45 +0000] [1] [ERROR] Worker (pid:7) exited with code 1.
[pod/backend-5dd5cf596-ccskp/backend] [2026-12-10 13:49:45 +0000] [9] [INFO] Booting worker with pid: 9
[pod/backend-5dd5cf596-ccskp/backend] W bazie jest 89 hashy
[pod/backend-5dd5cf596-ccskp/backend] check: hash=d1217... cache=miss
[pod/backend-5dd5cf596-ccskp/backend] check: hash=7c4a8... cache=hit
[pod/backend-5dd5cf596-k9cvp/backend] W bazie jest 89 hashy
[pod/backend-5dd5cf596-k9cvp/backend] [2026-12-10 13:49:36 +0000] [1] [CRITICAL] WORKER TIMEOUT (pid:8)
[pod/backend-5dd5cf596-k9cvp/backend] [2026-12-10 13:49:38 +0000] [8] [INFO] Worker exiting (pid: 8)
[pod/backend-5dd5cf596-k9cvp/backend] [2026-12-10 13:49:44 +0000] [1] [ERROR] Worker (pid:8) exited with code 1.
[pod/backend-5dd5cf596-k9cvp/backend] [2026-12-10 13:49:45 +0000] [9] [INFO] Booting worker with pid: 9
[pod/backend-5dd5cf596-k9cvp/backend] W bazie jest 89 hashy
[pod/backend-5dd5cf596-k9cvp/backend] check: hash=7c4a8... cache=miss
[pod/backend-5dd5cf596-k9cvp/backend] check: hash=40bd0... cache=miss
[pod/backend-5dd5cf596-k9cvp/backend] check: hash=ff12b... cache=miss
[pod/backend-5dd5cf596-k9cvp/backend] check: hash=e4e08... cache=miss
```

Pody po `apply`:

```
PS C:\Users\Miłosz\Downloads\breach-checker> kubectl get pods -l app=backend
NAME                       READY   STATUS    RESTARTS   AGE
backend-69db88c886-4tplx   1/1     Running   0          5m8s
backend-69db88c886-lmlst   1/1     Running   0          5m2s
```

Wynik `curl` z czasem przy zatrzymanym `log`:

```
PS C:\Users\Miłosz\Downloads\breach-checker> '{"hash":"bc45408273d7e1914b741c3407b0b559764f7876"}' | curl.exe -s -w " czas: %{time_total}s\n" -X POST http://localhost:8080/api/check -H "Content-Type: application/json" -d '@-'
{"found":false}
 czas: 0.116659s
 ```

> **Ile adresów zwraca nslookup backend przy trzech replikach i czym różni się to od nslookup backend przy --scale backend=3 w Compose; dlaczego frontendu nie trzeba było restartować, żeby ruch trafiał do nowej repliki; dlaczego apply zmienił liczbę replik i co jest źródłem prawdy o stanie pożądanym; dlaczego zatrzymana usługa log spowolniła odpowiedź w Kubernetesie znacznie mniej niż zatrzymana (docker compose stop log) w Compose (wskazówka: czy nazwa log zniknęła z DNS klastra?)?**
>
> W Kubernetesie usługa log ma własny, stały adres ClusterIP i nazwę DNS, które nie znikają po zmniejszeniu liczby replik Deploymentu do zera. DNS nadal poprawnie rozwiązuje nazwę log, ale Service nie ma już dostępnych Podów (endpointów), do których mógłby przekazać ruch. Próba połączenia kończy się więc szybko niepowodzeniem, a backend może obsłużyć ten błąd bez długiego oczekiwania. W Docker Compose zatrzymanie kontenera log może spowodować usunięcie jego adresu z DNS, przez co próba odnalezienia usługi może wiązać się z dodatkowym opóźnieniem. Dlatego zatrzymanie log może powodować znacznie mniejsze spowolnienie w Kubernetesie niż w Docker Compose.