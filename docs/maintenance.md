# Kontroly a vydanie integrácie

## Automatické kontroly

V samostatnom virtuálnom prostredí s Pythonom 3.12 alebo novším:

```bash
python -m pip install -r requirements-dev.txt
python -m unittest discover -s tests -v
python -m compileall -q custom_components tests
```

Workflow `checks.yml` navyše overuje JSON súbory a zhodu anglického prekladu
so `strings.json`. Testy HTTP klienta používajú simulované odpovede a
nenadväzujú spojenie so skutočnou stanicou. Načítajú priamo `api.py`, aby
nevyžadovali celé HA. Nekontrolujú životný cyklus entít ani formuláre HA;
tie vyžadujú skúšku nižšie.

## Overenie vo vlastnom HA pred vydaním

Zaznamenajte verziu HA, verziu manifestu, presný commit a výsledok:

- Pridanie integrácie s platnou HTTPS adresou a individuálnym kľúčom.
- Odmietnutie nesprávnej adresy a kľúča, opätovné prihlásenie po výmene kľúča.
- Dve po sebe idúce aktualizácie, čas merania, jednotky a predpoveď.
- Oba senzory `Outdoor temperature 2m` a `Outdoor temperature 5cm`.
- Na skúšobnom serveri vynechanie a návrat jedného Loxone poľa:
  iba jeho senzor je nedostupný a po návrate má pôvodný identifikátor.
- Objavenie prídavného poľa až po prvom načítaní vytvorí jeho senzor.
- Na skúšobnom serveri 429/503 a následná úspešná odpoveď obnovia dostupnosť.
- Reštart HA a kontrola, že nevznikli duplicitné entity.

Chyby a výpadky simulujte mimo produkcie. Nepublikujte klientské kľúče.
Príkaz servera `localpws.py verify` nie je kontrola iba na čítanie:
vytvára dočasné kľúče a obnovuje APISIX. Patrí do údržbového okna.

## Vydanie

1. Skontrolujte diff, výsledky automatických kontrol a skúšku na HA.
2. Pri zmene funkčného kódu aktualizujte `manifest.json` a `CHANGELOG.md`;
   minimum HA v `hacs.json` upravte iba podľa skutočných požiadaviek.
   Samotné doplnenie dokumentácie nevyžaduje zvýšenie verzie klienta.
3. Zlúčte otestovanú vetvu. Pripravte GitHub Release s tagom zodpovedajúcim
   manifestu a s cieľom na presnom overenom commite. Existujúci tag neprepisujte.
4. Do poznámok uveďte zmeny, minimum HA a potrebné kroky používateľa.
   Ak ešte nebolo vydané 0.3.2, jeho prvé vydanie musí obsahovať aj doterajšie
   funkcie vrátane teplôt, nie iba nové dokumenty.
5. Publikujte až po úspešnom overení a skontrolujte ponúkanú aktualizáciu.

Samostatný backend ani web sa vydaním tejto integrácie nenasadia.
Prevádzkové konfigurácie, fronty, zálohy, certifikáty a prihlasovacie údaje
zostávajú mimo verejného repozitára.
