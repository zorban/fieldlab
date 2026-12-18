# Instalacija FieldLab-a

Ovo uputstvo te vodi od praznog računara do prvog računa i prvog 3D crteža.

**Želiš prvo da probaš?** [FieldLab online](https://zorban.github.io/fieldlab/) radi u pregledaču, i na
telefonu, bez instalacije: napišeš program, pokreneš ga i okrećeš sliku. Za slike i video zapise u
fajlu potrebna je instalacija.

## Automatska instalacija

Jedna skripta instalira sve: Python, FieldLab, Manim (crtanje), IPython i mali LaTeX (TinyTeX).
Treba ti internet, oko 2 GB na disku i 5 do 15 minuta.

**Windows.** Otvori PowerShell (Start → ukucaj `powershell` → Enter), nalepi ovu komandu i pritisni
Enter. Lozinka nije potrebna.

```
irm https://raw.githubusercontent.com/zorban/fieldlab/main/install/install.ps1 | iex
```

**macOS i Linux.** Otvori Terminal, nalepi ovu komandu i pritisni Enter. Na macOS-u lozinka nije
potrebna. Na Linux-u može da zatraži lozinku tvog računara; dok je kucaš, ništa se ne vidi.

```
curl -LsSf https://raw.githubusercontent.com/zorban/fieldlab/main/install/install.sh | bash
```

**Iz zip-a.** Ako si od nastavnika dobio/la fajl `fieldlab-install.zip`, raspakuj ga, pa:

- **Windows:** dvaput klikni na `install.bat` (u raspakovanom folderu, ne u samom zip-u). Ako
  Windows prikaže plavi prozor *Windows protected your PC*, klikni **More info**, pa **Run anyway**.
- **macOS i Linux:** otvori Terminal, ukucaj `bash` i razmak, prevuci fajl `install.sh` u prozor
  Terminala i pritisni Enter.

Na kraju skripta nacrta probnu 3D scenu, pa „Gotovo!” znači da sve zaista radi. U tvom korisničkom
folderu je tada novi folder `fieldlab-project`:

| | |
|---|---|
| `my_problem.py` | tvoj prvi program; menjaj ga slobodno |
| `examples/` | urađeni zadaci iz Zbirke |
| `media/` | slike i video zapisi koje pravi Manim |
| ostalo | podešavanja i biblioteke; ne diraj |

Otvori **nov** terminal i pokreni:

```
$ cd ~/fieldlab-project
$ uv run my_problem.py
```

`uv run` pokreće program sa Python-om iz tog foldera, pa ništa ne moraš da aktiviraš. U ostatku
uputstva piše `python zadatak.py`; u ovom folderu umesto toga kucaj `uv run zadatak.py`. U VS
Code-u: *File → Open Folder* → `fieldlab-project`, otvori program i klikni ▷.

- **Još jedan projekat:** pokreni skriptu sa imenom novog foldera, na primer `kolokvijum`. Drugi put
  traje kratko, jer je sve već preuzeto.

  ```
  # Windows
  iex "& { $(irm https://raw.githubusercontent.com/zorban/fieldlab/main/install/install.ps1) } kolokvijum"
  # macOS i Linux
  curl -LsSf https://raw.githubusercontent.com/zorban/fieldlab/main/install/install.sh | bash -s kolokvijum
  ```

  Iz raspakovanog zip-a: `.\install.bat kolokvijum`, odnosno `bash install.sh kolokvijum`.
- **Dodatna biblioteka**, na primer Jupyter: `uv add jupyterlab`, pa `uv run jupyter lab`.
- **Nova verzija FieldLab-a:** pokreni istu komandu ponovo (ili skriptu iz novog zip-a). Tvoji
  fajlovi ostaju.
- **Nešto nije uspelo?** Pokreni skriptu još jednom; završeni koraci se ne kvare. Ako opet ne uspe,
  pošalji nastavniku fajl `install.log` iz foldera projekta.
- **Uklanjanje:** obriši folder projekta i TinyTeX (`~/.TinyTeX` na Linux-u, `~/Library/TinyTeX` na
  macOS-u, `%APPDATA%\TinyTeX` na Windows-u). `uv cache clean` briše preuzete biblioteke.

Ako korisničko ime na Windows-u ima slova č, ć, š, ž ili đ, folder je `C:\fieldlab-project`, jer
LaTeX sa takvim putanjama ume da ima problema.

Kada je instalacija gotova, pređi na [Prvi zadatak](#prvi-zadatak).

---

## Ručna instalacija

Ostatak ovog dela ti treba samo ako hoćeš da sve instaliraš korak po korak, na primer uz Python i
LaTeX koje već imaš. Treba ti oko pola sata (najviše odlazi na preuzimanje LaTeX-a).

FieldLab ima dva dela:

- **računanje** (`E`, `V`, `U`, sile, formule) radi čim instaliraš Python i FieldLab;
- **crtanje** (3D scene i animacije) dodatno traži Manim i LaTeX.

Ako ti za sada treba samo računanje, pređi na odeljak
[Samo računanje](#samo-računanje-bez-crtanja).

## Šta ti treba

| Alat | Za šta služi |
|---|---|
| Python **3.13** (radi i 3.12) | jezik u kome pišeš zadatke |
| Git | preuzimanje FieldLab-a sa GitHub-a |
| LaTeX (MiKTeX, MacTeX ili TeX Live) | formule i natpisi sa slovima č, ć, š, ž, đ |

> **Zašto baš Python 3.13?** Manim zavisi od biblioteka pisanih u C-u (pycairo, manimpango).
> Za Python 3.13 na Windows-u one dolaze gotove, a za 3.14 još ne, pa bi instalacija pokušala
> da ih prevodi i verovatno pala. Ako već imaš 3.14, instaliraj 3.13 pored njega; mogu da žive
> zajedno.

U komandama ispod, `$` označava komandnu liniju (Terminal); ne kucaš ga.

---

## Windows

1. **Python 3.13.** Najlakše iz PowerShell-a:

   ```
   $ winget install Python.Python.3.13
   ```

   Ili preuzmi instalaciju sa <https://www.python.org/downloads/> i tokom instalacije štikliraj
   **Add python.exe to PATH**.

2. **Git:**

   ```
   $ winget install Git.Git
   ```

3. **MiKTeX** (LaTeX):

   ```
   $ winget install MiKTeX.MiKTeX
   ```

   Zatim otvori **MiKTeX Console**, idi na *Settings* i za *You can choose whether missing packages
   are to be installed on-the-fly* izaberi **Always install missing packages on-the-fly**.
   Bez toga će te MiKTeX prvi put prekidati prozorima za svaki paket koji fali.

4. **Zatvori i ponovo otvori PowerShell**, da bi video nove programe.

5. **Virtuelno okruženje** (zasebna fascikla za FieldLab i njegove biblioteke):

   ```
   $ py -3.13 -m venv $HOME\fieldlab-env
   $ $HOME\fieldlab-env\Scripts\Activate.ps1
   ```

   Ako PowerShell odbije da pokrene skriptu, jednom pokreni
   `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` pa probaj ponovo.
   Kada je okruženje aktivno, na početku reda piše `(fieldlab-env)`.

Dalje idi na [Instalacija FieldLab-a](#instalacija-fieldlab-a-1).

---

## macOS

1. **Homebrew**, ako ga nemaš: uputstvo na <https://brew.sh>.

2. **Python, Git i biblioteke za crtanje:**

   ```
   $ brew install python@3.13 git cairo pango pkg-config
   ```

   Na starijem macOS-u Homebrew ovo prevodi iz izvornog koda, pa može da traje i sat vremena.
   Skripta s početka ovog uputstva ne koristi Homebrew i gotova je za nekoliko minuta.

3. **LaTeX.** Najjednostavnije je MacTeX (veliki je, oko 5 GB):

   ```
   $ brew install --cask mactex-no-gui
   ```

   Posle instalacije zatvori i ponovo otvori Terminal.

4. **Virtuelno okruženje:**

   ```
   $ python3.13 -m venv ~/fieldlab-env
   $ source ~/fieldlab-env/bin/activate
   ```

Dalje idi na [Instalacija FieldLab-a](#instalacija-fieldlab-a-1).

---

## Linux

Na Linux-u se pycairo i manimpango uvek prevode iz izvornog koda, pa su potrebni i paketi za
razvoj (`-dev`).

**Debian / Ubuntu:**

```
$ sudo apt update
$ sudo apt install python3 python3-venv python3-dev build-essential pkg-config \
      libcairo2-dev libpango1.0-dev git fonts-dejavu \
      texlive texlive-latex-extra texlive-fonts-recommended lmodern dvisvgm
```

**Fedora:**

```
$ sudo dnf install python3 python3-devel gcc pkgconf-pkg-config cairo-devel pango-devel \
      git dejavu-sans-fonts texlive-scheme-medium
```

Proveri verziju: `python3 --version` mora biti 3.12 ili 3.13. Ako tvoja distribucija ima samo
neku drugu verziju, instaliraj [uv](https://docs.astral.sh/uv/) i u koraku ispod koristi
`uv venv --seed --python 3.13 ~/fieldlab-env` umesto `python3 -m venv ...`
(`--seed` dodaje `pip` u okruženje).

**Virtuelno okruženje:**

```
$ python3 -m venv ~/fieldlab-env
$ source ~/fieldlab-env/bin/activate
```

---

## Instalacija FieldLab-a

U aktivnom virtuelnom okruženju (na početku reda piše `(fieldlab-env)`):

```
$ python -m pip install --upgrade pip
$ pip install "fieldlab[viz] @ git+https://github.com/zorban/fieldlab"
```

Ovo traje nekoliko minuta (na Linux-u i macOS-u se tada prevode pycairo i manimpango).

> **Već imaš stariju verziju?** Ponovo instaliraj FieldLab sa dodatkom `viz`, jer crtanje
> sada koristi i paket contourpy:
>
> ```
> $ pip install --upgrade "fieldlab[viz] @ git+https://github.com/zorban/fieldlab"
> ```

### Provera

```
$ python -m fieldlab.doctor --viz
```

Svaki red treba da počinje sa `[OK]`. Red sa `[MISSING]` ili `[WARN]` kaže šta fali i kako da
to popraviš.

### Prvi 3D crtež

```
$ python -m fieldlab.viz.hello
```

Posle desetak sekundi ispisuje putanju do videa, na primer
`media/videos/480p15/HelloFieldLab.mp4`. Otvori ga: treba da vidiš koordinatne ose, crveno i
plavo naelektrisanje i natpis „Električno polje — č ć š ž đ”. Ako su sva slova tu, LaTeX je
podešen kako treba.

---

## Samo računanje (bez crtanja)

Ako ti trebaju samo brojevi i formule, dovoljan je Python (3.12 ili 3.13) i Git:

```
$ pip install "fieldlab @ git+https://github.com/zorban/fieldlab"
$ python -m fieldlab.doctor
```

`doctor` će za Manim i LaTeX ispisati `[WARN]`; to je u redu dok ne crtaš.

---

## Prvi zadatak

Napravi fajl `zadatak_004.py` (zadatak 4 iz prve glave Zbirke: tri tačkasta naelektrisanja):

```python
from fieldlab import PointCharge, System
from fieldlab.units import m, pC


def main():
    a = 0.2 * m
    s = System(medium="air")
    s.add(PointCharge(20 * pC, at=(-a, 0, 0), name="Q1"))
    s.add(PointCharge(20 * pC, at=(a, 0, 0), name="Q2"))
    q3 = s.add(PointCharge(-50 * pC, at=(0, 2 * a, 0), name="Q3"))
    print(s.force_on(q3))


if __name__ == "__main__":
    main()
```

```
$ python zadatak_004.py
F = (0, -8.04e-11, 0) N
```

> **Zašto `if __name__ == "__main__":`?** Kada FieldLab traži formulu za neravnomerno
> raspoređeno naelektrisanje, sympy integral računa u posebnom procesu (da bi mogao da ga prekine
> ako traje predugo). Na Windows-u i macOS-u taj proces ponovo učitava tvoj fajl, pa kod mora da
> bude unutar ovog `if`-a. U Jupyter-u ovo ne treba.

---

## Prva slika

Dopuni `zadatak_004.py` tako da i nacrta sistem:

```python
from fieldlab import PointCharge, System
from fieldlab.units import m, pC


def main():
    a = 0.2 * m
    s = System(medium="air")
    s.add(PointCharge(20 * pC, at=(-a, 0, 0), name="Q1"))
    s.add(PointCharge(20 * pC, at=(a, 0, 0), name="Q2"))
    q3 = s.add(PointCharge(-50 * pC, at=(0, 2 * a, 0), name="Q3"))
    print(s.force_on(q3))

    view = s.view()
    view.field_lines()
    view.forces(on=q3)
    view.show()                                # brza slika, sama se otvara
    print(view.render("zadatak_004.mp4"))      # video: naelektrisanja, linije polja, sila


if __name__ == "__main__":
    main()
```

```
$ python zadatak_004.py
F = (0, -8.04e-11, 0) N
/home/marko/zadaci/zadatak_004.mp4
```

`view.show()` za nekoliko sekundi napravi sliku `media/fieldlab_preview.png` i otvori je (u
Jupyter-u se slika pojavi ispod ćelije). `view.render(...)` pravi video `.mp4` (ili `.gif`, ili
sliku `.png` ili `.svg`) i ispisuje gde je sačuvan; to traje oko pola minuta. Na videu se pojave
naelektrisanja, pa linije polja, pa sila na Q3, a kamera na kraju obiđe ceo sistem.

Presek u ravni `z = 0` (sa ekvipotencijalnim linijama i vektorima polja):

```python
    view = s.view(cross_section="z=0")
    view.field_lines()
    view.equipotentials(labels=True)
    view.field_vectors()
    view.forces(on=q3)
    view.show()
```

**Ćirilica ili latinica.** Reči na slici (legenda, naslovi) su podrazumevano na ćirilici, a
oznake i formule (`Q₁`, `F`, `z = 0`) su latinične, kao u Zbirci. Za latinicu napiši
`s.view(alphabet="latin")`, ili jednom, na početku programa ili sveske:

```python
import fieldlab

fieldlab.settings.alphabet = "latin"
```

**Veličina teksta.** Imena naelektrisanja i sila su najveća, a vrednosti potencijala i brojevi
na osama najmanji, da se ono važno vidi prvo. `s.view(text_size="large")` uveća sav tekst 1,25
puta (za projektor), a `"small"` ga smanji na 0,8; `"medium"` je podrazumevana veličina. Broj od
0,5 do 3 je faktor: `text_size=2` udvostruči sav tekst. Za sve slike u programu ili svesci:

```python
import fieldlab

fieldlab.settings.text_size = "large"
```

U promptu pored prozora (ispod) `view.text_size = "large"` pa `refresh()` ponovo nacrta prozor
sa većim tekstom.

**Debljina i providnost linija.** Svaki sloj prima `width=` (debljina) i `opacity=`
(neprovidnost), pa polje može da bude tiho, a sila da se ističe:

```python
    view = s.view()
    view.field_lines(width="thin", opacity=0.5)
    view.forces(on=q3, width="thick")
    view.show()
```

`width` je `"thin"` (tanko), `"normal"` (podrazumevano) ili `"thick"` (debelo): linije i strelice
su 0,6, 1 i 1,6 puta deblje; može i broj od 0,25 do 4. `opacity` je broj veći od 0 i najviše 1
(puna boja), a 0,5 je napola providno. Linije polja i ekvipotencijale su podrazumevano 0,7, da se
naelektrisanja i sile bolje vide; `view.field_lines(opacity=1)` ih crta punom bojom. Ostali slojevi
su podrazumevano puni. Oznake sloja (vrednosti potencijala,
oznake sila) imaju istu providnost, a u legendi se vidi debljina i providnost sloja.
`view.point(...)` prima samo `opacity=`, a `field_vectors`, `field_lines`, `equipotentials` i
`forces` primaju oba. Ponovni poziv istog metoda dodaje još jedan sloj, ne menja prvi: posle
`view.field_lines()` poziv `view.field_lines(width="thick")` nacrta linije još jednom.

**Uklanjanje slojeva.** `view.remove("field_lines")` uklanja sve slojeve koje je dodao
`field_lines`; isto važi za `"field_vectors"`, `"equipotentials"`, `"forces"` i `"point"`.
`view.clear()` uklanja sve slojeve, a naelektrisanja, ose i naslov ostaju. Sloj se menja tako što
se ukloni i doda ponovo: `view.remove("field_lines").field_lines(width="thin")`. Uklanjaju se svi
slojevi te vrste: posle `view.forces(on=q1)` i `view.forces(on=q2)`, `view.remove("forces")`
uklanja oba, a `view.forces(on=q1)` vraća jedan. `print(view)` ispisuje slojeve redom kojim su
dodati, kao pozive koji su ih napravili (na primer `forces(on=Q3)`). Taj spisak opisuje slojeve, a
nije uvek kod za kopiranje: izvori su navedeni po imenu, a tačke zadate sa `at=` kao broj tačaka.

**Ose.** `s.view(axes=False)` crta sliku bez osa: bez linija osa, podeoka, brojeva na osama i
oznaka osa, i u 3D prikazu i u preseku. Sve ostalo, i legenda i naslov, ostaje. `view.axes = False`
ih kasnije isključi, a `view.axes = True` vrati; `view.clear()` ne menja ovaj izbor, a
`print(view)` napiše "without axes" kada su ose isključene. U prozoru taster `a` isključuje i
uključuje ose.

**Legenda.** `s.view(legend=False)` crta sliku bez legende, a `view.legend = False` i
`view.legend = True` je kasnije isključe i uključe, kao i ose: `print(view)` tada napiše "without
legend", a u prozoru taster `l` isključuje i uključuje legendu. U preseku slika više ne mora da
ostavi mesta za legendu, pa može biti nacrtana malo veća.

**Imena.** `s.view(labels=False)` crta tela bez njihovih imena, a `view.labels = False` i
`view.labels = True` ih kasnije isključe i uključe: `print(view)` tada napiše "without names", a u
prozoru taster `n` isključuje i uključuje imena. Imena obeleženih tačaka, oznake sila i vrednosti
potencijala pripadaju svojim slojevima i ostaju.

**Naslov.** `s.view(show_title=False)` crta sliku bez naslova, i onog zadatog sa `view.title(...)`
i podrazumevanog naslova preseka. `view.show_title = False` i `view.show_title = True` ga kasnije
isključe i uključe, a tekst naslova se pamti; `print(view)` tada napiše "without title", a u
prozoru taster `t` isključuje i uključuje naslov. (Ime nije `title`, jer `view.title("...")`
zadaje tekst.)

**Slike za ispit.** Slike su napravljene za ekran: svetlo na crnom. `s.view(theme="print")` crta
istu sliku za papir: bela pozadina, crn tekst i oznake, tamnosive ose, a linije polja,
ekvipotencijale, vektori i sile u tamnijim bojama koje se dobro vide na belom. Pozitivna
naelektrisanja ostaju crvena, a negativna plava. Za ispit ili zbirku snimi je kao `.svg`:

```python
    view = s.view(theme="print")
    view.field_lines()
    view.forces(on=q3)
    view.render("zadatak_004.svg")
```

`.svg` je ista slika kao `.png`, ali od vektorskih oblika, pa ostaje oštra u svakoj veličini u
Word-u, LibreOffice-u, Inkscape-u ili pregledaču (u LaTeX-u sa paketom `svg` ili posle
pretvaranja u PDF). U vektorskom programu delove slike možeš pomeriti, obrisati ili im promeniti
boju. Slova su nacrtana kao oblici, a ne kao tekst koji se kuca, pa slika svuda izgleda isto, i na
računaru bez tih fontova. `quality=` menja samo nazivnu veličinu slike. `.svg` u temi `"print"`
nema pozadinu, pa se kroz nju vidi papir; u temi `"screen"` zadržava crnu pozadinu.
`fieldlab.settings.theme = "print"` crta sve slike u programu na belom, `view.theme = "print"`
menja jednu sliku kasnije, a `theme="screen"` je podrazumevani izgled.

## Prozor sa mišem

Umesto slike ili videa, `view.window()` otvara prozor u kome sistem okrećeš i uveličavaš mišem.
Program nastavlja tek kada zatvoriš prozor. Ništa se ne snima.

```python
from fieldlab import PointCharge, System
from fieldlab.units import m, pC

a = 0.2 * m
s = System(medium="air")
s.add(PointCharge(20 * pC, at=(-a, 0, 0), name="Q1"))
s.add(PointCharge(20 * pC, at=(a, 0, 0), name="Q2"))
q3 = s.add(PointCharge(-50 * pC, at=(0, 2 * a, 0), name="Q3"))

view = s.view()
view.field_lines()
view.forces(on=q3)
view.window()
```

| | 3D prikaz | Presek |
|---|---|---|
| vuci levim tasterom | okreće kameru oko sistema | pomera ravan |
| vuci srednjim ili desnim tasterom | pomera sistem | pomera ravan |
| točkić | uveličava i umanjuje | uveličava oko mesta gde je miš |
| `r` | vraća početni pogled | vraća početni pogled |
| `a` | isključuje i uključuje ose | isključuje i uključuje ose |
| `l` | isključuje i uključuje legendu | isključuje i uključuje legendu |
| `n` | isključuje i uključuje imena tela | isključuje i uključuje imena tela |
| `t` | isključuje i uključuje naslov | isključuje i uključuje naslov |
| `q` ili ✕ na prozoru | zatvara prozor | zatvara prozor |

Ravan preseka se nikad ne naginje. Naslov i legenda ostaju na mestu.

**Komande pored prozora.** Kada program pokreneš iz komandne linije
(`python zadatak_004.py`) ili dugmetom ▷ u VS Code-u, u terminalu se, dok je prozor otvoren,
otvori i Python prompt. U njemu su tvoje promenljive (`s`, `q3`, ...) i `view`:

```
In [1]: s.force_on(q3)
In [2]: view.equipotentials()
In [3]: refresh()      # ponovo nacrta prozor; kamera ostaje gde je bila
In [4]: view           # spisak slojeva
Out[4]:
View of 3 sources in 3D, layers:
  field_lines()
  forces(on=Q3)
  equipotentials()
In [5]: view.remove("field_lines")
In [6]: refresh()      # prozor bez linija polja
In [7]: view.axes = False
In [8]: refresh()      # prozor bez osa (isto radi taster a)
In [9]: exit()         # zatvara prozor (i zatvaranje prozora završava prompt)
```

`view.theme = "print"` pa `refresh()` pokaže sliku na belom, kakva će biti odštampana, a
`view.render("slika.svg")` u promptu je snimi.

Prompt traži IPython, koji automatska instalacija već sadrži. Uz ručnu ga dodaj sa
`pip install ipython` (u aktivnom okruženju; uz Jupyter je već instaliran). Bez njega se otvori samo prozor, uz poruku kako da ga instaliraš.

Iz Jupyter-a se otvara samo prozor. Ćelija radi dok ne zatvoriš prozor, a prozor se ponekad
otvori iza pregledača. Prompt možeš
uključiti ili isključiti sam: `view.window(prompt=True)` ili `view.window(prompt=False)`.

Prozor radi samo na računaru za kojim sediš (treba mu ekran i OpenGL 3.3). Ako se pojavi
`DisplayError`, koristi `view.show()` ili `view.render("slika.png")` (vidi *Česte greške*).

## Primeri

U folderu [`examples/`](../examples/README.md) su zadaci iz Zbirke urađeni u FieldLab-u: tačkasta
naelektrisanja (zadaci 4 i 9), štap (19), kružna kontura (27) i polukrug (28). Svaki primer je
jedan kratak fajl sa objašnjenjem; ispiše rezultate (proverene prema rešenjima iz Zbirke) i otvori
prozor sa promptom. Automatska instalacija ih stavlja u folder `examples/`, a inače ih tu stavi
`python -m fieldlab.start`. Pokreni, na primer, `python zadatak_027.py`; više o njima piše u [`examples/README.md`](../examples/README.md). Dobra su polazna tačka
za sličan zadatak.

---

## VS Code

1. Instaliraj VS Code i u njemu ekstenziju **Python** (Microsoft).
2. Otvori fasciklu u kojoj držiš zadatke (*File → Open Folder*).
3. `Ctrl+Shift+P` → **Python: Select Interpreter** → izaberi `fieldlab-env`
   (ako ga nema na listi: *Enter interpreter path* i izaberi
   `fieldlab-env\Scripts\python.exe` na Windows-u, odnosno `fieldlab-env/bin/python` drugde).
4. Otvori `zadatak_004.py` i klikni ▷ (*Run Python File*) gore desno.

## Jupyter

U aktivnom okruženju:

```
$ pip install jupyterlab ipykernel
$ python -m ipykernel install --user --name fieldlab --display-name "FieldLab"
$ jupyter lab
```

U novoj svesci izaberi kernel **FieldLab**. Isti kernel vidi i VS Code kada otvoriš `.ipynb` fajl.

---

## Česte greške

**`pip` javlja grešku pri prevođenju `pycairo` ili `manimpango`**
(`Dependency "cairo" not found`, `pkg-config not found`, `pango` …).
Fale paketi za razvoj: na Linux-u ponovo pokreni `apt`/`dnf` komandu iznad, na macOS-u
`brew install cairo pango pkg-config`. Na Windows-u proveri da koristiš Python **3.13**
(`python --version`); za 3.14 gotovi paketi još ne postoje.

**`No module named 'fieldlab'` ili `No module named 'manim'`.**
Virtuelno okruženje nije aktivno, ili VS Code / Jupyter koristi drugi Python. Aktiviraj ga
ponovo (korak *Virtuelno okruženje*) ili izaberi pravi interpreter / kernel.

**`doctor` kaže da fali `latex` ili `dvisvgm`, a instaliran(a) si ga.**
Komandna linija ne vidi nove programe dok je ne zatvoriš i ponovo otvoriš. Na Windows-u ponekad
treba i odjava sa naloga.

**`jupyter lab` u pregledaču traži lozinku (*Password or token*).**
To nije lozinka tvog naloga, već jednokratni token koji Jupyter pravi pri svakom pokretanju.
U terminalu u kome si pokrenuo/la `jupyter lab` potraži red
`http://localhost:8888/lab?token=…` i otvori ceo taj link (ili u polje upiši samo deo posle
`token=`). Ako je ispis odskrolovao, `jupyter server list` ga ponovo ispisuje. Za stalnu
lozinku umesto tokena pokreni jednom `jupyter lab password`.

**Video se napravi, ali umesto slova đ (ili č, ć, š, ž) stoji prazno mesto ili greška.**
Fali LaTeX paket `lmodern` ili podrška za T1 kodiranje: na Debian/Ubuntu
`sudo apt install lmodern texlive-fonts-recommended`; u MiKTeX-u uključi automatsku instalaciju
paketa (Windows, korak 3).

**`404 Not Found` ili `Repository not found` pri instalaciji sa GitHub-a.**
Proveri da li je adresa tačno prepisana. Ako GitHub nije dostupan, koristi
[automatsku instalaciju](#automatska-instalacija) iz zip-a: u njemu je i FieldLab.

**`view.window()` javlja `DisplayError`.**
Prozor ne može da se otvori: nema ekrana (rad preko SSH-a, na serveru, u WSL-u bez desktopa)
ili grafička kartica nema OpenGL 3.3 (stari računari, virtuelne mašine). Prozor nije obavezan:
`view.show()` pravi sliku, a `view.render("slika.png")` ili `view.render("video.mp4")` je snima.
