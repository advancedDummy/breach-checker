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

