# História zmien

Záznam je spätne zostavený z histórie Git. Číslo v manifeste ani commit
neznamenajú, že bolo publikované GitHub Release alebo overené nasadenie v HA.

## 0.3.3 — 1. 1. 2027

- Rovnaká ikona ako na bierovce.sk, pribalená v `brand/` vo veľkostiach 256 a 512 px.
- Dokumentácia prídavných teplôt, autentifikácie, dostupnosti a rozsahu projektu.
- Popis existujúceho kontraktu `/api/v1/current` a postupu vydania.
- Izolované testy HTTP klienta a automatická kontrola Pythonu a JSON súborov.
- Ignorovanie lokálnych konfigurácií, databáz a záloh.
- Funkčný Python kód integrácie sa oproti 0.3.2 nemení; manifest je 0.3.3.
- Prevádzkovateľ potvrdil fungovanie nainštalovanej 0.3.2 v HA vrátane oboch
  prídavných teplôt a predpovede. Zobrazenie novej ikony v HA overiť po aktualizácii.

## 0.3.2 — 9. 12. 2026

- Názvy prídavných teplôt zmenené na `Outdoor temperature 2m`
  a `Outdoor temperature 5cm`, pri zachovaní kľúčov a identifikátorov.
- Zmena názvov: `3549e4702554f8e78209c93babd3871661a40696`.
- Verzia manifestu: `bfb421819f8489d34c69a7d379b70ab323c7628b`.

## 0.3.1 — 9. 12. 2026

- Pridané polia `garden_temp_2m` a `garden_temp_5cm`.
- Zmena senzorov: `92d9858c71cbfbc20472fd1ef1a39f5500895e9f`.
- Verzia manifestu: `96919c65909f641f4d83725f527cb45b3f063eb6`.

## Ďalšie doložené zmeny — 8. 12. 2026

Bez priraďovania neoverených čísel vydaní:

- Nadmorská výška a dnešný odhad zrážok (`d28a99b`).
- Predvolený názov stanice Veľké Bierovce (`c69f397`).
- Denná predpoveď inzerovaná iba pri dostupných dátach (`196cf9f`).
- Spoločná predpoveď zo servera pre klientov (`154f7ae`).
- Svetové strany vetra a entita počasia (`fcf71d7`).
- Čas merania s časovým pásmom (`dc80b35`).
