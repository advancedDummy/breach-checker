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

