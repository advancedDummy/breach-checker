# 1. Frontend w pipeline

Po usunięciu `</h1>`:

[Actions zakończone niepowodzeniem](https://github.com/advancedDummy/breach-checker/actions/runs/48424060703)

```
ERROR: failed to build: failed to solve: process "/bin/sh -c htmlhint index.html" did not complete successfully: exit code: 1
```

Po przywróceniu `</h1>`:

[Actions zakończone powodzeniem](https://github.com/advancedDummy/breach-checker/actions/runs/48425071451)

> **Dlaczego w tym zielonym uruchomieniu weryfikacja sprawdza obrazy, które trafią na produkcję, a we wcześniejszej wersji pipeline'u tylko jeden z nich?**
> Wcześniejsza wersja pipeline'u weryfikowała tylko obraz backendu, ponieważ nie mieliśmy jeszcze pełnej ścieżki budowania i publikowania frontendu. Po modyfikacji dodaliśmy osobne zadanie budujące i publikujące frontend, a zadanie `verify` uzależniliśmy od obu zadań przez `needs`.

# 2. `latest` tylko po weryfikacji

[Actions zakończone niepowodzeniem](https://github.com/advancedDummy/breach-checker/actions/runs/48428069703)

[Actions zakończone niepowodzeniem](https://github.com/advancedDummy/breach-checker/actions/runs/48428656859)

> **Na co wskazywał `latest` backendu po nieudanym uruchomieniu i dlaczego to ważne dla kogoś, kto pobiera obraz bez podawania tagu?**
> Po nieudanym uruchomieniu tag `latest` backendu nadal wskazywał na obraz z poprzedniego, poprawnego uruchomienia pipeline'u. Nie został zastąpiony obrazem z błędnego commita, ponieważ job `promote` nie wykonał się po nieudanym `verify`. Jest to ważne, ponieważ osoba pobierająca obraz bez podania tagu otrzymuje domyślnie obraz `latest`. Dzięki temu nie pobierze przypadkowo wersji, która nie przeszła weryfikacji.

# 3. Publiczny pakiet - odczyt bez tokenu, zapis z tokenem

```
PS C:\Users\mtlc2\Documents\breach-checker> docker pull ghcr.io/advanceddummy/breach-checker-backend:latest 
latest: Pulling from advanceddummy/breach-checker-backend
993022e4cfc6: Pull complete 
cd5149307a20: Pull complete 
6f3204780130: Pull complete 
f7e03d804be1: Pull complete 
286d8c291daa: Already exists 
40748add9f4f: Already exists 
30cf67d7101c: Already exists 
Digest: sha256:4207ef37831b68e1c7d5abe0858c71d408171d480ee05d9050432ea7fadf4394
Status: Downloaded newer image for ghcr.io/advanceddummy/breach-checker-backend:latest
ghcr.io/advanceddummy/breach-checker-backend:latest

PS C:\Users\mtlc2\Documents\breach-checker> docker pull ghcr.io/advanceddummy/breach-checker-backend:7f2bff2
7f2bff2: Pulling from advanceddummy/breach-checker-backend
Digest: sha256:4207ef37831b68e1c7d5abe0858c71d408171d480ee05d9050432ea7fadf4394
ghcr.io/advanceddummy/breach-checker-backend:7f2bff2

PS C:\Users\mtlc2\Documents\breach-checker> docker images --digests ghcr.io/advanceddummy/breach-checker-backend 
REPOSITORY                                     TAG       DIGEST                                                                    IMAGE ID       CREATED          SIZE
ghcr.io/advanceddummy/breach-checker-backend   7f2bff2   sha256:4207ef37831b68e1c7d5abe0858c71d408171d480ee05d9050432ea7fadf4394   4207ef37831b   10 minutes ago   211MB
ghcr.io/advanceddummy/breach-checker-backend   latest    sha256:4207ef37831b68e1c7d5abe0858c71d408171d480ee05d9050432ea7fadf4394   4207ef37831b   10 minutes ago   211MB

PS C:\Users\mtlc2\Documents\breach-checker> docker push ghcr.io/advanceddummy/breach-checker-backend:latest 
The push refers to repository [ghcr.io/advanceddummy/breach-checker-backend]
286d8c291daa: Layer already exists 
40748add9f4f: Layer already exists 
30cf67d7101c: Layer already exists 
e3e428093f5e: Layer already exists 
cd5149307a20: Layer already exists 
f7e03d804be1: Layer already exists 
6f3204780130: Layer already exists 
0acc27216ffc: Layer already exists 
993022e4cfc6: Layer already exists 
latest: digest: sha256:4207ef37831b68e1c7d5abe0858c71d408171d480ee05d9050432ea7fadf4394 size: 2199
```

> **Co pokazują digesty obu tagów, dlaczego pull zadziałał, a push nie, i do czego służył token z zakresem write:packages w kroku 1?**
> Digetsy obu tagów są takie same. Pobieranie działa bez tokenu, ponieważ pakiety mają publiczną widoczność. Publikowanie wymaga uwierzytelnienia i odpowiednich uprawnień. Token z zakresem `write:packages` służył do uwierzytelnienia podczas publikowania obrazów do GHCR i zapewniał uprawnienie do ich zapisu.
