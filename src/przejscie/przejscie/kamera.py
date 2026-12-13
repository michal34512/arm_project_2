import numpy as np


def kolor(rgb, y):
    h, w = rgb.shape[:2]
    skala = 380 * w / 640 / (3.77 - y - 0.36)
    u = round(w / 2 - 2.6 * skala)
    promien = round(0.11 * skala)
    margines = 3 * promien
    for nazwa, wysokosc in [('czerwone', 2.45), ('zielone', 2.15)]:
        v = round(h / 2 - (wysokosc - 0.45) * skala)
        fragment = rgb[max(0, v-margines):v+margines+1,
                       max(0, u-margines):u+margines+1]
        r, g, b = fragment.astype(int).T
        a, drugi = (r, g) if nazwa == 'czerwone' else (g, r)
        jasne = (a > 165) & (a > drugi + 55) & (a > b + 30)
        plamka = jasne[:-1, :-1] & jasne[1:, :-1] & jasne[:-1, 1:] & jasne[1:, 1:]
        if np.count_nonzero(plamka) >= max(4, promien):
            return nazwa
    return 'brak'


class Swiatlo:
    def __init__(self):
        self.potwierdzone = False
        self.klatka = -100
        self.start = None
        self.zielone_od = None
        self.ostatnie_zielone = -100

    def aktualizuj(self, stan, t):
        self.klatka = t
        if stan == 'czerwone':
            self.potwierdzone = False
            self.start = t
            self.zielone_od = None
            self.ostatnie_zielone = -100
        elif stan == 'zielone':
            if self.zielone_od is None or t - self.ostatnie_zielone > 0.3:
                self.zielone_od = t
            self.ostatnie_zielone = t
            if self.start is not None and t - self.zielone_od >= 0.7:
                self.potwierdzone = True

    def pozostalo(self, t):
        if not self.potwierdzone:
            return 0.
        return max(0., self.start + 12. - t)

    def mozna_ruszyc(self, t, w_ruchu=False):
        limit = 11.6 if w_ruchu else 9.8
        return (self.potwierdzone and t - self.klatka <= 0.4
                and t - self.start <= limit)
