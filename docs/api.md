# Klientske API LocalPWS

Tento dokument opisuje správanie klienta 0.3.3, zhodné s 0.3.2. Nezavádza novú verziu
serverového API. Verejné webové `/current`, `/history` ani zapisovacie
`/replay` nie sú rozhraniami tejto integrácie.

## Požiadavka

`GET https://<server>:<port>/api/v1/current`

- Hlavička `X-API-Key`: individuálny kľúč klienta.
- Formulár prijíma HTTPS origin bez cesty, parametrov, fragmentu a údajov
  používateľa. Prázdna cesta alebo `/` je povolená.
- Kľúč má 64 malých hexadecimálnych znakov; formulár odstráni okolité medzery.
- Klient overuje TLS, nesleduje presmerovania, má timeout 10 sekúnd
  a maximálnu veľkosť tela odpovede 128 KiB.
- Všetky entity používajú spoločný interval 30 sekúnd.

## Odpoveď 200

Príklad s vymyslenými meraniami:

```json
{
  "station_id": "FOSHKplugin",
  "observations": {
    "dateutc": "2027-01-01T12:00:00+00:00",
    "tempc": 4.2,
    "humidity": 81,
    "baromrelhpa": 1018.3,
    "winddir": 225,
    "windspeedkmh": 3.6,
    "garden_temp_2m": 3.9,
    "garden_temp_5cm": 2.7
  }
}
```

Koreň musí byť objekt, `station_id` musí byť presne `FOSHKplugin`
a `observations` musí byť neprázdny objekt. Klient ponechá iba:

- celé čísla s absolútnou hodnotou najviac 10^12;
- konečné desatinné čísla s rovnakou hranicou;
- neprázdne reťazce s najviac 128 znakmi.

Hodnoty `null`, boolean, zoznamy a vnorené objekty v meraniach odfiltruje.
Kontrola je všeobecná, nie podľa fyzikálneho rozsahu každého snímača.
Ak sa odfiltrujú všetky hodnoty, súčasný klient môže vrátiť prázdny výsledok.
Server preto musí posielať platné hodnoty so správnymi typmi a jednotkami.
Nové neznáme polia klient toleruje, ale senzor vytvorí iba pre podporované
kľúče uvedené v `FIELDS` v `sensor.py`.

| Pole | Typ a jednotka | Správanie |
|---|---|---|
| `tempc` | číslo, °C | Vonkajšia teplota stanice. |
| `garden_temp_2m` | číslo, °C | Outdoor temperature 2m. |
| `garden_temp_5cm` | číslo, °C | Outdoor temperature 5cm. |
| `humidity` | číslo, % | Vonkajšia vlhkosť. |
| `baromrelhpa` | číslo, hPa | Relatívny tlak. |
| `winddir` | číslo, stupne | Odvodený smer používa 16 svetových strán. |
| `windspeedkmh`, `windgustkmh` | číslo, km/h | Rýchlosť a náraz vetra. |
| `dateutc` | reťazec ISO 8601 | Čas s posunom sa prevedie do UTC; čas bez posunu sa interpretuje ako UTC. |

Prídavné teploty sú voliteľné. Chýbajúcu hodnotu server vynechá, nenahrádza
ju nulou. Nové podporované polia môžu vytvoriť entity aj po prvom načítaní.
Identifikátor senzora je `<config_entry_id>_<field_key>`; samotná zmena názvu
senzora preto nevyžaduje zmenu jeho identifikátora.

## Voliteľná predpoveď

Koreňový `forecast` môže byť objekt s `condition` a zoznamom `daily`.
Bez neho aktuálne merania fungujú, denná predpoveď sa neinzeruje.
Klient spracúva najviac prvých päť položiek `daily`.

| Pole dňa | Požiadavka klienta |
|---|---|
| `datetime` | ISO 8601 reťazec s časovým posunom, povinný pre prijatie dňa. |
| `condition` | Voliteľný podporovaný stav počasia HA; zoznam je v `weather.py`. |
| `native_temperature`, `native_templow` | Voliteľné konečné čísla v °C, absolútna hodnota najviac 10^6. |
| `native_precipitation` | Voliteľné konečné číslo v mm s rovnakou hranicou. Pre senzor dnešných zrážok musí byť nezáporné. |
| `precipitation_probability` | Voliteľné celé číslo 0–100, %. |

Dnešný deň pre odhad zrážok sa vyberá podľa `Europe/Bratislava`.
Predpoveď dodáva server; každý klient HA neposiela vlastný dotaz na Open-Meteo.

## Chyby a čerstvosť

| Odpoveď | Reakcia klienta |
|---|---|
| 401, 403 | Chyba autentifikácie a mechanizmus opätovného prihlásenia HA. |
| 429, 503 a ostatné stavy mimo 200 | Neúspešná aktualizácia; ďalší pokus riadi koordinátor HA. |
| Presmerovanie | Klient ho nesleduje a označí aktualizáciu za neúspešnú. |
| Chybný JSON, stanica alebo povinný obal | Neúspešná aktualizácia. |
| Timeout, chyba siete alebo TLS | Neúspešná aktualizácia. |

Pri neúspešnej aktualizácii sú entity koordinátora nedostupné. Pri úspešnej
odpovedi a chýbajúcom poli sú už vytvorené Loxone senzory nedostupné;
ostatné chýbajúce podporované polia vracajú neznámu hodnotu.
Klient sám neodmieta staré meranie podľa `dateutc`. Pôvodný serverový návrh
uvádza 503 po 45 sekundách bez úspešného načítania zdroja; aktuálnu serverovú
konfiguráciu treba overiť na prevádzkovanej inštancii.
