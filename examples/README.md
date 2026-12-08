# Primeri: zadaci iz Zbirke u FieldLab-u

Svaki primer je jedan zadatak iz Zbirke (*Zbirka zadataka iz Osnova elektrotehnike, I deo:
Elektrostatika*, ETF Beograd), urađen u FieldLab-u. Zadatak je ukratko prepričan na početku
fajla, a fajl računa ono što zadatak traži i crta sistem. Brojevi zadataka su kao u Zbirci;
tekst zadataka i rešenja iz Zbirke ovde nisu prepisani.

Svi rezultati se automatski proveravaju prema rešenjima iz Zbirke (`tests/test_gallery.py`).

Primeri idu redom kao gradivo: Kulonov zakon, pa polje naelektrisanih tela, pa potencijal.

## Zadatak 4: sila na treće naelektrisanje

[`zadatak_004.py`](zadatak_004.py): tri tačkasta naelektrisanja u ravni i sila kojom prva dva
deluju na treće, u brojevima.

Pokazuje: `PointCharge`, jedinice (`pC`, `m`), `System.force_on`, sloj `forces`.

![Zadatak 4](slike/zadatak_004.png)

## Zadatak 9 (i 47): polje i potencijal tri naelektrisanja u prostoru

[`zadatak_009.py`](zadatak_009.py): tri naelektrisanja na koordinatnim osama; polje i njegov
intenzitet u tački M(a, a, a) i potencijal u koordinatnom početku, kao formule u Q i a.

Pokazuje: parametre (`Param`) i rezultate kao formule, `System.E`, `System.V`, `.magnitude`,
tačke (`point`) i vektor polja u zadatoj tački.

![Zadatak 9](slike/zadatak_009.png)

## Zadatak 19: polje na osi naelektrisanog štapa

[`zadatak_019.py`](zadatak_019.py): ravnomerno naelektrisan štap dužine 2a i polje na njegovoj
osi, van štapa, kao formula u x0, i vrednosti u x0 = ±2a.

Pokazuje: `LineSegment`, promenljivu (`Var`) i računanje formule za zadatu vrednost (`E(x0=...)`),
presek `z=0` sa linijama polja i ekvipotencijalama.

![Zadatak 19](slike/zadatak_019.png)

## Zadatak 27 (i 55): polje i potencijal na osi kružne konture

[`zadatak_027.py`](zadatak_027.py): ravnomerno naelektrisana kružna kontura; polje i potencijal
na njenoj osi kao formule u z, i tačke na osi u kojima je polje najjače (z = ±a/√2).

Pokazuje: `Ring` sa podužnom gustinom `Q_prime`, dalji rad sa formulom u sympy-ju (izvod i
nule), presek `x=0` kroz osu konture.

![Zadatak 27](slike/zadatak_027.png)

## Zadatak 28: polje polukružnog vlakna

[`zadatak_028.py`](zadatak_028.py): ravnomerno naelektrisan polukrug i polje na njegovoj osi;
polje ima i bočnu, y-komponentu, jer je vlakno samo s jedne strane.

Pokazuje: `Arc` sa uglovima u stepenima (`deg`), vektore polja u više tačaka, 3D prikaz.

![Zadatak 28](slike/zadatak_028.png)

## Kako se preuzimaju i pokreću

Primeri nisu deo instaliranog paketa: preuzmi ih sa GitHub-a. Možeš preuzeti ceo repozitorijum
(dugme **Code → Download ZIP**, ili `git clone https://github.com/zorban/fieldlab.git`) i koristiti
folder `examples/`, ili otvoriti jedan primer, kliknuti **Download raw file** i sačuvati ga u
svoj folder sa zadacima. Svaki primer je samostalan: koristi samo FieldLab, ne i druge primere.

FieldLab mora biti instaliran sa crtanjem (vidi [uputstvo za instalaciju](../docs/instalacija.md)).
Onda, u terminalu, u folderu sa primerom:

```
python zadatak_004.py
```

Primer prvo ispiše rezultate, pa otvori prozor sa slikom koja se okreće i zumira mišem. Pored
prozora, u terminalu, je Python prompt u kome su `s` (sistem), `view` i ostala imena iz primera
(na primer `q3`, `Q`, `a`); tu možeš računati, dodavati slojeve i posle `refresh()` ih videti u
prozoru. Primer se može pokrenuti i dugmetom ▷ u VS Code-u. Prozor se zatvara mišem ili sa
`exit()` u promptu.

Primer je dobra polazna tačka za sličan zadatak: kopiraj ga, promeni podatke u `make_system()`
i ono što se računa u `results()`.
