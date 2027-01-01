# LocalPWS

<img src="custom_components/localpws/brand/icon.png" alt="Meteo Bierovce" width="96" height="96">

LocalPWS pridá do Home Assistanta senzory z meteorologickej stanice
sprístupnenej cez LocalPWS API. Integrácia načíta dostupné merania a vytvorí
senzory automaticky.

Integrácia vyžaduje **Home Assistant 2026.11.0 alebo novší**. Verzia klienta
je **0.3.3**. Všetky entity zdieľajú jeden dotaz každých **30 sekúnd**.
Home Assistant potrebuje odchádzajúci HTTPS prístup na adresu a port od
prevádzkovateľa; používateľ u seba nemusí presmerovať prichádzajúci port.

## Inštalácia cez Home Assistant Marketplace

<!-- ha-marketplace:exclude-start -->
[![Otvoriť LocalPWS v Home Assistant Marketplace](https://my.home-assistant.io/badges/marketplace_repository.svg)](https://my.home-assistant.io/redirect/marketplace_repository/?owner=mareklin&repository=localpws-home-assistant&category=integration)
<!-- ha-marketplace:exclude-end -->

1. V Home Assistante otvorte **Nastavenia → Marketplace → Pridať z odkazu
   (Add from link)**.
2. Vložte URL tohto GitHub repozitára. Pri prvej inštalácii vlastného repozitára
   vás Home Assistant požiada o pripojenie GitHub účtu.
3. Otvorte **LocalPWS** v Marketplace a kliknite na **Inštalovať**.
4. V sprievodcovi zadajte HTTPS adresu a individuálny API kľúč od
   prevádzkovateľa stanice. Zadajte samotnú adresu servera vrátane portu, ak
   ho prevádzkovateľ uviedol. Cestu `/api/v1/current` doplní integrácia.

Senzory nájdete v **Nastavenia → Zariadenia a služby → LocalPWS**.
Ak sa sprievodca neotvorí automaticky, na rovnakej stránke vyberte
**Pridať integráciu** a vyhľadajte **LocalPWS**.

## Smer vetra a predpoveď

Senzor **Wind Direction - Cardinal** zobrazuje jeden zo 16 smerov vetra,
napríklad NNE pri 27°. Entita počasia LocalPWS zobrazuje aktuálne merania
stanice. Päťdňová predpoveď a ikona počasia pochádzajú zo servera LocalPWS,
ktorý pre Veľké Bierovce načítava [Open-Meteo](https://open-meteo.com/).

Predpoveď sa zobrazí automaticky po aktualizácii servera a integrácie
v entite počasia s predvoleným názvom **Veľké Bierovce**.
Použiť ju môžete v detaile entity alebo v karte **Predpoveď počasia**.
Zdroj predpovede: Open-Meteo (CC BY 4.0). LocalPWS prevádza kódy počasia
na stavy Home Assistanta.

## Prídavné teploty a dostupnosť

Ak server poskytuje polia `garden_temp_2m` a `garden_temp_5cm`, integrácia
vytvorí senzory **Outdoor temperature 2m** a **Outdoor temperature 5cm**
v °C. Pribudnú aj vtedy, keď sa polia objavia až po prvom načítaní.
Pri výpadku príslušného poľa je jeho už vytvorený senzor nedostupný;
po obnovení dát sa použije tá istá entita. Počet senzorov závisí od polí,
ktoré server skutočne poskytuje.

## API kľúč a diagnostika

Po výmene alebo odvolaní kľúča môže Home Assistant ponúknuť opätovné
prihlásenie. Do výzvy vložte nový individuálny kľúč. URL servera ostáva
rovnaká. Kľúče nevkladajte do URL, hlásení chýb ani verejných snímok.

| Stav | Postup |
|---|---|
| 401 alebo 403 | Overte platnosť kľúča a stav klienta u prevádzkovateľa. Klient tieto odpovede spracúva ako chybu prihlásenia. |
| 429 | Počkajte na ďalšie načítanie; prevádzkovateľ preverí limit a počet klientov. |
| 503 | Prevádzkovateľ preverí adaptér a zdrojové merania. |
| Timeout alebo chyba TLS | Overte adresu, port, sieť a certifikát. |

Neúspešné načítanie označí entity za nedostupné. Správanie servera pri
zastaraných údajoch musí zabezpečiť jeho adaptér; klient vek merania sám
nekontroluje.

## Rozsah projektu

Tento repozitár obsahuje klienta HA pre autorizované **`/api/v1/current`**.
Verejný web používa samostatné rozhranie **`/current` a `/history`**.
Do formulára HA nezadávajte verejné webové API ako náhradu klientskeho
servera: používa iný dátový kontrakt.

Adaptér FOSHK/Loxone, APISIX, publisher, odosielacia SQLite fronta,
Cloudflare Worker, D1/R2 a Pages web sa spravujú samostatne. Historický
archív ani webové témy sa cez túto integráciu neinštalujú.

- [Kontrakt klientskeho API](docs/api.md)
- [História verzií](CHANGELOG.md)
- [Kontroly a vydanie](docs/maintenance.md)

## Ikona a aktualizácia

Integrácia obsahuje rovnakú ikonu ako [bierovce.sk](https://bierovce.sk/).
Súbory `brand/icon.png` a `brand/icon@2x.png` sa inštalujú spolu s klientom;
pri zobrazení ikony HA nemusí pristupovať na web meteostanice.
Po aktualizácii na 0.3.3 reštartujte Home Assistant. Ak ostane pôvodný
obrázok, obnovte stránku alebo znovu otvorte aplikáciu.

## Pre prevádzkovateľa

Zverejnite obsah tohto balíka v koreňovom priečinku verejného repozitára.
Na skúšobnú inštaláciu stačí pridať repozitár z odkazu. Prvýkrát ho overte
vo vlastnom Home Assistante, potom odošlite odkaz používateľom. URL servera
a individuálne API kľúče odovzdajte mimo repozitára.
