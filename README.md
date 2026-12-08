# LocalPWS

LocalPWS pridá do Home Assistanta senzory z meteorologickej stanice
sprístupnenej cez LocalPWS API. Integrácia načíta dostupné merania a vytvorí
senzory automaticky.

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

## Pre prevádzkovateľa

Zverejnite obsah tohto balíka v koreňovom priečinku verejného repozitára.
Na skúšobnú inštaláciu stačí pridať repozitár z odkazu. Prvýkrát ho overte
vo vlastnom Home Assistante, potom odošlite odkaz používateľom. URL servera
a individuálne API kľúče odovzdajte mimo repozitára.
