FieldLab - instalacija
======================

Instalira sve što treba za zadatke iz elektrostatike: Python, FieldLab, Manim (crtanje),
IPython i mali LaTeX (TinyTeX). Treba ti internet, oko 2 GB na disku i 5 do 15 minuta.


WINDOWS

1. Raspakuj zip: desni klik na njega, pa "Extract All...".
2. U raspakovanom folderu dvaput klikni na install.bat.
   Ako Windows prikaže plavi prozor "Windows protected your PC", klikni
   "More info", pa "Run anyway".


macOS i LINUX

1. Raspakuj zip.
2. Otvori Terminal, ukucaj  bash  i jedan razmak, prevuci fajl install.sh u prozor
   Terminala i pritisni Enter.
   Računar može da traži tvoju lozinku; dok je kucaš, ništa se ne vidi.


KADA PIŠE "Gotovo!"

U tvom korisničkom folderu je novi folder fieldlab-project:

   my_problem.py   tvoj prvi program: menjaj ga slobodno
   examples        urađeni zadaci iz Zbirke

Otvori nov terminal i pokreni:

   cd ~/fieldlab-project
   uv run my_problem.py

Otvoriće se prozor u kome sistem okrećeš mišem. U VS Code-u: File > Open Folder, izaberi
fieldlab-project, otvori my_problem.py i klikni na trougao gore desno.


AKO NEŠTO NE USPE

Pokreni instalaciju još jednom; završeni koraci se ne kvare. Ako opet ne uspe, pošalji
nastavniku fajl install.log iz foldera fieldlab-project.

NOVA VERZIJA: raspakuj novi zip i pokreni instalaciju ponovo. Tvoji fajlovi ostaju.
