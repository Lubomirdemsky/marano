# Marano Pizzeria & Café — web

Statická jednostránková webstránka. Žiadny build nástroj, žiadne závislosti,
žiadny JavaScript framework. Nahrá sa na hosting a funguje.

## Čo tu je

```
site/
├── index.html        ← vygenerovaná stránka (toto sa nahráva na hosting)
├── template.html     ← kostra stránky (texty, sekcie, hlavička)
├── menu.json         ← jediný zdroj pravdy pre menu a ceny
├── build.py          ← vygeneruje index.html z template.html + menu.json
├── check_site.py     ← kontrola pred nasadením
├── styles.css        ← celý dizajn
├── main.js           ← iba vylepšenia (otvorené/zatvorené, animácie)
├── robots.txt
├── sitemap.xml
└── assets/img/       ← fotografie a favicony
```

## Úprava menu a cien

Ceny sa needitujú v HTML. Uprav `menu.json` a spusti:

```powershell
python build.py
```

Tým sa prepíše `index.html`. Formát jednej položky:

```json
{ "name": "Margherita", "desc": "Paradajková omáčka, mozzarella, olivový olej, bazalka",
  "meta": "500 g", "price": "7,90", "allergens": [1, 7] }
```

- `desc` a `meta` sú nepovinné
- `allergens` sú čísla 1–14 podľa európskeho zoznamu; prázdne pole `[]` = bez alergénu
- `"n"` je číslo položky (iba pizze ho majú)

## Kontrola pred nasadením

```powershell
python check_site.py
```

Skontroluje odkazy, obrázky, `alt` texty, duplicitné `id`, hierarchiu nadpisov,
`lang="sk"`, kódovanie diakritiky, CSP a prípadné tajné kľúče v kóde.
Musí skončiť s „All checks passed."

## Náhľad lokálne

```powershell
cd site
python -m http.server 8000
```

Potom otvor <http://localhost:8000>.

## Nasadenie na Websupport

Doména `marano.sk` je už zaregistrovaná a zatiaľ ukazuje parkovaciu stránku.
Nahraj **obsah** priečinka `site/` do webového priestoru cez FTP alebo správcu
súborov vo Websupporte — teda `index.html` priamo do koreňa, nie priečinok `site`.

Nahráva sa všetko okrem `template.html`, `build.py` a `check_site.py`.

## Dizajn

Farby sú prevzaté priamo z tlačeného menu:

| Token | Hodnota | Použitie |
|---|---|---|
| `--ink` | `#080808` | pozadie |
| `--paper` | `#F0F0EA` | hlavný text |
| `--red` | `#CF1F19` | akcent, tlačidlá |
| `--red-lift` | `#E8483C` | ceny a drobný červený text |
| `--paper-dim` | `#A8A8A0` | popisy |
| `--muted` | `#8A8A80` | doplnkové údaje |

Pôvodná červená z menu (`#DE241E`) dávala pri bielom texte kontrast 4,17:1, čo
neprejde WCAG AA. Preto je použitá o niečo tmavšia `#CF1F19` (4,75:1).
Všetkých 521 textových prvkov bolo overených — bez jedinej chyby kontrastu.

Typografia: **Anton** (nadpisy) + **Manrope** (text), cez Google Fonts.

## Bezpečnosť

- **CSP** v `<meta>`: `default-src 'self'`, `object-src 'none'`, `form-action 'none'`,
  `frame-src` iba Google Maps, `script-src 'self'` (žiadne inline skripty)
- žiadne inline `style=` ani `onclick=` atribúty
- všetky externé odkazy majú `rel="noopener noreferrer"`
- `Referrer-Policy: strict-origin-when-cross-origin`
- stránka nemá formuláre ani backend, takže nie je čo zneužiť na vstreknutie vstupu

## Otvorené otázky

Tieto veci treba potvrdiť pred zverejnením:

1. **Názov jednej kávy** — v menu je položka za 2,30 € medzi „Viedenská káva"
   a „Flat White", ktorej názov sa zo screenshotu nedal prečítať. Zatiaľ je
   uvedená ako „Káva".
2. **Dátum platnosti cien** — pätička menu hovorí „platné od …", ale dátum je
   nečitateľný. V JSON je `updated: "2025-09-12"`.
3. **Nedeľa** — menu uvádza iba Po–So. Stránka predpokladá, že v nedeľu je
   zatvorené. Treba potvrdiť.
4. **Platba kartou** — na stránke chýba, lebo to nie je v žiadnom podklade.
   Hostia to hľadajú ako prvé.
5. **Wolt a Bolt** — odkazy zatiaľ vedú na hlavné stránky dopravcov, nie priamo
   na podnik Marano. Doplň konkrétne odkazy, keď ich budeš mať.
6. **„Römerquello"** — v tlačenom menu je to napísané s dvoma „l". Pravdepodobne
   preklep; na webe je uvedené tak ako v predlohe.
7. **Alergény** — chýba posledná strana menu s legendou. Čísla 1–14 sú
   zrekonštruované podľa európskeho zoznamu a overené podľa troch poznámok
   priamo v menu (pivo = 1, Baileys = 7, sirupy = 12).
8. **Fotografie** — 5 fotografií je vytiahnutých z PDF, ktoré si stiahol
   z Facebooku. Sú to tvoje vlastné fotky, ale rozlíšenie je mobilné.
   Profesionálne fotky by stránku posunuli najviac.

## Pridanie profilu na Google

Po nasadení prihlás podnik na
[Google Business Profile](https://business.google.com/) a vlož adresu stránky.
Stránka už obsahuje `Restaurant` štruktúrované dáta (adresa, telefón, hodiny,
odkazy na sociálne siete), takže Google ich načíta automaticky.
