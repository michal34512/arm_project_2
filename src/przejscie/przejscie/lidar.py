from dataclasses import dataclass
from statistics import median

import numpy as np
from scipy.spatial import cKDTree
from scipy.sparse.csgraph import connected_components


def grupy(xy):
    pola, indeks = np.unique(np.round(xy / 0.05), axis=0, return_inverse=True)
    drzewo = cKDTree(pola * 0.05)
    graf = drzewo.sparse_distance_matrix(drzewo, 0.32, output_type='coo_matrix')
    liczba, etykiety = connected_components(graf, directed=False)
    grupy_punktow = etykiety[indeks]
    for i in range(liczba):
        yield xy[grupy_punktow == i]


@dataclass
class Auto:
    pas: int
    x: float
    predkosc: float | None = None

    pomiary: tuple = ()
    pozycje: tuple = ()

    def aktualizuj(self, stary, dt):
        zmiana = stary.dystans - self.dystans
        if abs(zmiana) >= 18*dt + 0.3:
            return
        self.pomiary = stary.pomiary[-5:] + (zmiana / dt,)
        self.predkosc = median(self.pomiary[-5:])
        self.pozycje = (stary.pozycje or (stary.x,))[-6:] + (self.x,)

    @property
    def stoi(self):
        return (len(self.pozycje) == 7
                and max(self.pozycje) - min(self.pozycje) < 0.10
                and abs(self.x - self.pozycje[-3]) < 0.04)

    @property
    def hamuje(self):
        if len(self.pomiary) < 6:
            return False
        przed = median(self.pomiary[:3])
        teraz = median(self.pomiary[3:])
        return 0 <= teraz < przed - 0.2 and self.predkosc <= przed

    @property
    def dystans(self):
        return (-self.x if self.pas == 1 else self.x) - 2

    @property
    def czas_dojazdu(self):
        if len(self.pomiary) < 3 or self.dystans <= 0:
            return None
        ostatnie = self.pomiary[-3:]
        if min(ostatnie) <= 0 or max(ostatnie) - min(ostatnie) > 2:
            return None
        return self.dystans / max(ostatnie)

    def blokuje(self, y=-5.2, v=0., pozostalo=0.):
        if self.dystans < -8:
            return False
        koniec = 0. if self.pas == 1 else 3.5
        czas = (koniec + 0.36 - y + max(0., 1.6-v)**2 / (2*1.5)) / 1.6
        if self.dystans < 1:
            if self.dystans + 2 <= 0.82 or not self.stoi:
                return True
            return pozostalo < czas + 1.
        if self.stoi or self.hamuje:
            return False
        return self.czas_dojazdu is None or self.czas_dojazdu <= czas + 1.


def pas_zajety(pas, auta, y, v, pozostalo):
    kolejka = [auto for auto in auta if auto.pas == pas]
    for auto in sorted(kolejka, key=lambda a: a.dystans):
        if auto.blokuje(y, v, pozostalo):
            return True
        if auto.stoi and auto.dystans + 2 > 0.82:
            break
    return False


def przeszkoda(x, przod, v):
    blisko = (przod > 0.25) & (przod < 0.65 + 0.25*v + v*v/6)
    if np.any(blisko & (abs(x) <= 0.42)):
        return True
    bok = blisko & (abs(x) < 0.65)
    if np.count_nonzero(bok) < 3:
        return False
    xy = np.column_stack((x[bok], przod[bok]))
    odleglosci, _ = cKDTree(xy).query(xy, k=3)
    return bool(np.any(odleglosci[:, 2] < 0.12))


def wykryj(xyz, y, v, poprzednie, dt):
    punkty = xyz[np.isfinite(xyz).all(axis=1) & (abs(xyz[:, 2]) < 0.52)]
    przod = punkty[:, 0] + 0.05
    x = -punkty[:, 1]
    pieszy = przeszkoda(x, przod, v)

    auta = []
    for pas, srodek in [(1, -1.75), (2, 1.75)]:
        maska = abs(y + przod - srodek) < 1.22
        for grupa in grupy(np.column_stack((x[maska], przod[maska]))):
            poza = np.all(grupa[:, 0] > 3) or np.all(grupa[:, 0] < -3)
            if len(grupa) < (4 if poza else 5):
                continue
            dlugosc, szerokosc = np.ptp(grupa, axis=0)
            if poza and max(dlugosc, szerokosc) < 0.30:
                continue
            if not poza and dlugosc < 1.6 and szerokosc < 1.05:
                continue
            front = grupa[:, 0].max() if pas == 1 else grupa[:, 0].min()
            auta.append(Auto(pas, float(front)))
    if 0.02 < dt < 0.4:
        pary = [(abs(a.x-b.x), i, j) for i, a in enumerate(auta)
                for j, b in enumerate(poprzednie) if a.pas == b.pas]
        zajete = set()
        for _, i, j in sorted(pary):
            if j not in zajete and not auta[i].pomiary:
                auta[i].aktualizuj(poprzednie[j], dt)
                if auta[i].pomiary:
                    zajete.add(j)
    return auta, pieszy
