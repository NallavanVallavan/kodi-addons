# -*- coding: utf-8 -*-
"""Panchangam engine, pure Python (no dependencies).
Sun: Meeus ch.25; Moon: Meeus ch.47 (ELP-2000/82 truncated); Lahiri ayanamsa.
Times are Unix seconds (UTC). Local civil time comes from an offset function
offset(ts) -> seconds east of UTC (defaults to the device's local time zone)."""
import math
import time

D2R = math.pi / 180.0
NAK = 360.0 / 27.0
DAY = 86400.0


def mod(x, m):
    return x - m * math.floor(x / m)


def jd_utc(ts):
    return ts / DAY + 2440587.5


def delta_t(ts):
    y = 1970 + ts / (365.2425 * DAY)
    return 69.2 + 0.3 * (y - 2026)  # seconds; fine for 2000-2050


def jde(ts):
    return jd_utc(ts) + delta_t(ts) / DAY


def ayanamsa(ts):
    T = (jde(ts) - 2451545.0) / 36525.0
    T0 = (2435553.5 - 2451545.0) / 36525.0
    p = lambda t: (5029.0966 * t + 1.11113 * t * t - 0.000006 * t * t * t) / 3600.0
    return 23.245524743 + p(T) - p(T0)


# Earth heliocentric longitude, truncated VSOP87 (Meeus appendix III), units 1e-8 rad
VSOP_L = [
    [(175347046, 0, 0), (3341656, 4.6692568, 6283.07585), (34894, 4.6261, 12566.1517), (3497, 2.7441, 5753.3849),
     (3418, 2.8289, 3.5231), (3136, 3.6277, 77713.7715), (2676, 4.4181, 7860.4194), (2343, 6.1352, 3930.2097),
     (1324, 0.7425, 11506.7698), (1273, 2.0371, 529.691), (1199, 1.1096, 1577.3435), (990, 5.233, 5884.927),
     (902, 2.045, 26.298), (857, 3.508, 398.149), (780, 1.179, 5223.694), (753, 2.533, 5507.553),
     (505, 4.583, 18849.228), (492, 4.205, 775.523), (357, 2.92, 0.067), (317, 5.849, 11790.629),
     (284, 1.899, 796.298), (271, 0.315, 10977.079), (243, 0.345, 5486.778), (206, 4.806, 2544.314),
     (205, 1.869, 5573.143), (202, 2.458, 6069.777), (156, 0.833, 213.299), (132, 3.411, 2942.463),
     (126, 1.083, 20.775), (115, 0.645, 0.98), (103, 0.636, 4694.003), (102, 0.976, 15720.839),
     (102, 4.267, 7.114), (99, 6.21, 2146.17), (98, 0.68, 155.42), (86, 5.98, 161000.69),
     (85, 1.3, 6275.96), (85, 3.67, 71430.7), (80, 1.81, 17260.15)],
    [(628331966747, 0, 0), (206059, 2.678235, 6283.07585), (4303, 2.6351, 12566.1517), (425, 1.59, 3.523),
     (119, 5.796, 26.298), (109, 2.966, 1577.344), (93, 2.59, 18849.23), (72, 1.14, 529.69), (68, 1.87, 398.15),
     (67, 4.41, 5507.55), (59, 2.89, 5223.69), (56, 2.17, 155.42), (45, 0.4, 796.3), (36, 0.47, 775.52),
     (29, 2.65, 7.11), (21, 5.34, 0.98), (19, 1.85, 5486.78), (19, 4.97, 213.3), (17, 2.99, 6275.96),
     (16, 0.03, 2544.31)],
    [(52919, 0, 0), (8720, 1.0721, 6283.0758), (309, 0.867, 12566.152), (27, 0.05, 3.52), (16, 5.19, 26.3),
     (16, 3.68, 155.42), (10, 0.76, 18849.23), (9, 2.06, 77713.77), (7, 0.83, 775.52), (5, 4.66, 1577.34)],
    [(289, 5.844, 6283.076), (35, 0, 0), (17, 5.49, 12566.15), (3, 5.2, 155.42), (1, 4.72, 3.52)],
    [(114, 3.142, 0), (8, 4.13, 6283.08), (1, 3.84, 12566.15)],
    [(1, 3.14, 0)]]


def sun_tropical(ts):
    """Apparent geocentric longitude of the Sun, true equinox of date (degrees)."""
    T = (jde(ts) - 2451545.0) / 36525.0
    tau = T / 10.0
    L = 0.0
    for n, series in enumerate(VSOP_L):
        L += sum(a * math.cos(b + c * tau) for a, b, c in series) * tau ** n
    lon = L / 1e8 / D2R + 180.0
    om = (125.04452 - 1934.136261 * T) * D2R
    Ls = (280.4665 + 36000.7698 * T) * D2R
    Lm = (218.3165 + 481267.8813 * T) * D2R
    dpsi = (-17.20 * math.sin(om) - 1.32 * math.sin(2 * Ls) - 0.23 * math.sin(2 * Lm) + 0.21 * math.sin(2 * om)) / 3600.0
    return mod(lon - 0.09033 / 3600.0 + dpsi - 20.4898 / 3600.0, 360.0)


def nutation_lon(T):
    om = (125.04452 - 1934.136261 * T) * D2R
    Ls = (280.4665 + 36000.7698 * T) * D2R
    Lm = (218.3165 + 481267.8813 * T) * D2R
    return (-17.20 * math.sin(om) - 1.32 * math.sin(2 * Ls) - 0.23 * math.sin(2 * Lm) + 0.21 * math.sin(2 * om)) / 3600.0


# Meeus table 47.A: D, M, M', F, coefficient (1e-6 deg)
MOON_L = [
    (0, 0, 1, 0, 6288774), (2, 0, -1, 0, 1274027), (2, 0, 0, 0, 658314), (0, 0, 2, 0, 213618),
    (0, 1, 0, 0, -185116), (0, 0, 0, 2, -114332), (2, 0, -2, 0, 58793), (2, -1, -1, 0, 57066),
    (2, 0, 1, 0, 53322), (2, -1, 0, 0, 45758), (0, 1, -1, 0, -40923), (1, 0, 0, 0, -34720),
    (0, 1, 1, 0, -30383), (2, 0, 0, -2, 15327), (0, 0, 1, 2, -12528), (0, 0, 1, -2, 10980),
    (4, 0, -1, 0, 10675), (0, 0, 3, 0, 10034), (4, 0, -2, 0, 8548), (2, 1, -1, 0, -7888),
    (2, 1, 0, 0, -6766), (1, 0, -1, 0, -5163), (1, 1, 0, 0, 4987), (2, -1, 1, 0, 4036),
    (2, 0, 2, 0, 3994), (4, 0, 0, 0, 3861), (2, 0, -3, 0, 3665), (0, 1, -2, 0, -2689),
    (2, 0, -1, 2, -2602), (2, -1, -2, 0, 2390), (1, 0, 1, 0, -2348), (2, -2, 0, 0, 2236),
    (0, 1, 2, 0, -2120), (0, 2, 0, 0, -2069), (2, -2, -1, 0, 2048), (2, 0, 1, -2, -1773),
    (2, 0, 0, 2, -1595), (4, -1, -1, 0, 1215), (0, 0, 2, 2, -1110), (3, 0, -1, 0, -892),
    (2, 1, 1, 0, -810), (4, -1, -2, 0, 759), (0, 2, -1, 0, -713), (2, 2, -1, 0, -700),
    (2, 1, -2, 0, 691), (2, -1, 0, -2, 596), (4, 0, 1, 0, 549), (0, 0, 4, 0, 537),
    (4, -1, 0, 0, 520), (1, 0, -2, 0, -487), (2, 1, 0, -2, -399), (0, 0, 2, -2, -381),
    (1, 1, 1, 0, 351), (3, 0, -2, 0, -340), (4, 0, -3, 0, 330), (2, -1, 2, 0, 327),
    (0, 2, 1, 0, -323), (1, 1, -1, 0, 299), (2, 0, 3, 0, 294)]


def moon_tropical(ts):
    T = (jde(ts) - 2451545.0) / 36525.0
    T2, T3, T4 = T * T, T ** 3, T ** 4
    Lp = 218.3164477 + 481267.88123421 * T - 0.0015786 * T2 + T3 / 538841.0 - T4 / 65194000.0
    D = 297.8501921 + 445267.1114034 * T - 0.0018819 * T2 + T3 / 545868.0 - T4 / 113065000.0
    M = 357.5291092 + 35999.0502909 * T - 0.0001536 * T2 + T3 / 24490000.0
    Mp = 134.9633964 + 477198.8675055 * T + 0.0087414 * T2 + T3 / 69699.0 - T4 / 14712000.0
    F = 93.2720950 + 483202.0175233 * T - 0.0036539 * T2 - T3 / 3526000.0 + T4 / 863310000.0
    A1 = 119.75 + 131.849 * T
    A2 = 53.09 + 479264.290 * T
    E = 1 - 0.002516 * T - 0.0000074 * T2
    D, M, Mp, F = mod(D, 360) * D2R, mod(M, 360) * D2R, mod(Mp, 360) * D2R, mod(F, 360) * D2R
    s = 0.0
    for d, m, mp, f, c in MOON_L:
        e = E if abs(m) == 1 else (E * E if abs(m) == 2 else 1.0)
        s += c * e * math.sin(d * D + m * M + mp * Mp + f * F)
    s += 3958 * math.sin(mod(A1, 360) * D2R) + 1962 * math.sin(mod(Lp, 360) * D2R - F) + 318 * math.sin(mod(A2, 360) * D2R)
    return mod(Lp + s / 1e6 + nutation_lon(T), 360.0)


def positions(ts):
    ay = ayanamsa(ts)
    sun = mod(sun_tropical(ts) - ay, 360)
    moon = mod(moon_tropical(ts) - ay, 360)
    return sun, moon


def f_elong(ts):
    s, m = positions(ts)
    return mod(m - s, 360)


def f_moon(ts):
    return positions(ts)[1]


def f_yoga(ts):
    s, m = positions(ts)
    return mod(s + m, 360)


def f_sun(ts):
    return mod(sun_tropical(ts) - ayanamsa(ts), 360)


def cross(fn, target, t, direction, step_h, max_days):
    g = lambda x: mod(fn(x) - target + 180, 360) - 180
    s = step_h * 3600.0
    n = int(math.ceil(max_days * 24 / step_h))
    x = t
    if direction > 0:
        while n > 0 and not (g(x) < 0 <= g(x + s)):
            x += s
            n -= 1
        lo, hi = x, x + s
    else:
        while n > 0 and not (g(x - s) < 0 <= g(x)):
            x -= s
            n -= 1
        lo, hi = x - s, x
    for _ in range(40):
        if hi - lo <= 1:
            break
        mid = (lo + hi) / 2
        if g(mid) < 0:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def span(fn, width, t, step_h, max_days):
    idx = int(math.floor(fn(t) / width + 1e-9))
    return {'idx': idx,
            'start': cross(fn, mod(idx * width, 360), t, -1, step_h, max_days),
            'end': cross(fn, mod((idx + 1) * width, 360), t, 1, step_h, max_days)}


# ---------- sunrise / sunset ----------
def _sun_eq(ts):
    T = (jde(ts) - 2451545.0) / 36525.0
    lam = sun_tropical(ts) * D2R
    om = (125.04 - 1934.136 * T) * D2R
    eps = (23.439291 - 0.0130042 * T + 0.00256 * math.cos(om)) * D2R
    ra = math.atan2(math.cos(eps) * math.sin(lam), math.cos(lam)) / D2R
    dec = math.asin(math.sin(eps) * math.sin(lam))
    return mod(ra, 360), dec


def _gmst(ts):
    d = jd_utc(ts) - 2451545.0
    return mod(280.46061837 + 360.98564736629 * d, 360)


def sun_event(ts_guess, lat, lon, rising):
    """Iterate to the sunrise (rising=True) or sunset nearest ts_guess. Upper limb, refraction."""
    t = ts_guess
    for _ in range(6):
        ra, dec = _sun_eq(t)
        cosH = (math.sin(-0.833 * D2R) - math.sin(lat * D2R) * math.sin(dec)) / (math.cos(lat * D2R) * math.cos(dec))
        if cosH < -1 or cosH > 1:
            return None
        H0 = math.acos(cosH) / D2R
        target = -H0 if rising else H0
        H = mod(_gmst(t) + lon - ra + 180, 360) - 180
        diff = mod(target - H + 180, 360) - 180
        t += diff / 360.98564736629 * DAY
        if abs(diff) < 1e-4:
            break
    return t


# ---------- local time ----------
def device_offset(ts):
    return time.localtime(ts).tm_gmtoff


def civil_day(ts, off):
    return int(math.floor((ts + off(ts)) / DAY))


def local_midnight(ts, off):
    d = civil_day(ts, off)
    m = d * DAY - off(ts)
    return d * DAY - off(m)


def weekday(ts, off):
    return int(mod(civil_day(ts, off) + 4, 7))  # 0 = Sunday


def day_info(ts, lat, lon, off=device_offset):
    mid = local_midnight(ts, off)
    # guesses at local apparent 06:00 and 18:00, converted to UTC
    base = mid + off(mid) - lon * 240  # local mean solar midnight in UTC
    rise = sun_event(base + 6 * 3600, lat, lon, True)
    sset = sun_event(base + 18 * 3600, lat, lon, False)
    polar = rise is None or sset is None
    if polar:
        rise, sset = mid + 6 * 3600, mid + 18 * 3600
    prise = sun_event(base - DAY + 6 * 3600, lat, lon, True) or rise - DAY
    pset = sun_event(base - DAY + 18 * 3600, lat, lon, False) or sset - DAY
    wd = weekday(ts, off)
    dl = sset - rise
    part = dl / 8.0

    def seg(n):
        return {'start': rise + (n - 1) * part, 'end': rise + n * part}
    night_m = (rise - pset) / 15.0
    periods = {
        'brahma': {'start': rise - 2 * night_m, 'end': rise - night_m, 'good': True},
        'rahu': dict(seg([8, 2, 7, 5, 6, 4, 3][wd]), good=False),
        'yama': dict(seg([5, 4, 3, 2, 1, 7, 6][wd]), good=False),
        'gulika': dict(seg([7, 6, 5, 4, 3, 2, 1][wd]), good=False),
        'abhijit': {'start': rise + 7 * dl / 15, 'end': rise + 8 * dl / 15, 'good': True},
    }
    before = ts < rise
    return {'rise': rise, 'set': sset, 'prev_rise': prise, 'polar': polar, 'weekday': wd,
            'vedic_weekday': (wd - 1) % 7 if before else wd,
            'vedic_rise': prise if before else rise, 'periods': periods}


def snapshot(ts, tradition='amanta', off=device_offset):
    sun, moon = positions(ts)
    elong = mod(moon - sun, 360)
    tithi = span(f_elong, 12, ts, 2, 2)
    nak = span(f_moon, NAK, ts, 2, 2)
    yoga = span(f_yoga, NAK, ts, 2, 2)
    kar = span(f_elong, 6, ts, 2, 1.5)
    k = kar['idx']
    karana = 10 if k == 0 else (k - 50 if k >= 57 else (k - 1) % 7)
    nm1 = cross(f_elong, 0, ts, -1, 12, 32)
    nm2 = cross(f_elong, 0, ts, 1, 12, 32)
    r1, r2 = int(f_sun(nm1) // 30), int(f_sun(nm2) // 30)
    amanta = (r1 + 1) % 12
    adhika = r1 == r2
    krishna = tithi['idx'] >= 15
    masa = amanta
    if tradition == 'purnimanta' and krishna and not adhika:
        masa = (amanta + 1) % 12
    rashi = int(sun // 30)
    sank = cross(f_sun, rashi * 30, ts, -1, 24, 33)
    next_sank = cross(f_sun, mod((rashi + 1) * 30, 360), ts, 1, 24, 33)
    solar = tradition == 'tamil'
    lt = time.gmtime(ts + off(ts))
    gy, gm = lt.tm_year, lt.tm_mon
    if solar:
        shaka = gy - 79 if (gm <= 4 and rashi >= 9) else gy - 78
    else:
        shaka = gy - 79 if (gm <= 4 and amanta >= 8) else gy - 78
    return {'ts': ts, 'sun': sun, 'moon': moon, 'elong': elong, 'tithi': tithi, 'nak': nak,
            'yoga': yoga, 'kar': kar, 'karana': karana, 'pada': int(moon // (NAK / 4)) % 4 + 1,
            'moon_rashi': int(moon // 30), 'sun_rashi': rashi, 'paksha': 1 if krishna else 0,
            'masa': masa, 'amanta': amanta, 'adhika': adhika, 'new_moon': nm1,
            'sankranti': sank, 'next_sankranti': next_sank,
            'ayana': 0 if (rashi >= 9 or rashi <= 2) else 1,
            'ritu': rashi // 2 if solar else amanta // 2,
            'shaka': shaka, 'vikrama': shaka + 135, 'kali': shaka + 3179,
            'samvatsara': int(mod(shaka + 11, 60)), 'solar': solar}


def day_segments(ts, off=device_offset):
    """Every tithi, nakshatra-pada, yoga and karana change from local midnight to the next midnight."""
    mid = local_midnight(ts, off)
    end = local_midnight(mid + DAY + 7200, off)

    def run(fn, width, step_h, max_days):
        out, t = [], mid
        while True:
            sp = span(fn, width, t, step_h, max_days)
            out.append(sp)
            if sp['end'] >= end or len(out) > 12:
                return out
            t = sp['end'] + 1
    return {'start': mid, 'end': end, 'tithi': run(f_elong, 12, 2, 2), 'pada': run(f_moon, NAK / 4, 2, 2),
            'yoga': run(f_yoga, NAK, 2, 2), 'kar': run(f_elong, 6, 2, 1.5), 'rashi': run(f_moon, 30, 3, 4)}


def karana_of(k):
    return 10 if k == 0 else (k - 50 if k >= 57 else (k - 1) % 7)


# ---------- names (Devanagari source) ----------
def W(s):
    return s.split(',')


N = {
    'tithi': W('प्रतिपत्,द्वितीया,तृतीया,चतुर्थी,पञ्चमी,षष्ठी,सप्तमी,अष्टमी,नवमी,दशमी,एकादशी,द्वादशी,त्रयोदशी,चतुर्दशी,पूर्णिमा'),
    'tithi_loc': W('प्रथमायां,द्वितीयायां,तृतीयायां,चतुर्थ्यां,पञ्चम्यां,षष्ठ्यां,सप्तम्यां,अष्टम्यां,नवम्यां,दशम्यां,एकादश्यां,द्वादश्यां,त्रयोदश्यां,चतुर्दश्यां,पूर्णिमायां'),
    'nak': W('अश्विनी,भरणी,कृत्तिका,रोहिणी,मृगशिरा,आर्द्रा,पुनर्वसु,पुष्य,आश्लेषा,मघा,पूर्वफल्गुनी,उत्तरफल्गुनी,हस्त,चित्रा,स्वाती,विशाखा,अनुराधा,ज्येष्ठा,मूल,पूर्वाषाढा,उत्तराषाढा,श्रवण,धनिष्ठा,शतभिषा,पूर्वभाद्रपदा,उत्तरभाद्रपदा,रेवती'),
    'yoga': W('विष्कम्भ,प्रीति,आयुष्मान्,सौभाग्य,शोभन,अतिगण्ड,सुकर्मा,धृति,शूल,गण्ड,वृद्धि,ध्रुव,व्याघात,हर्षण,वज्र,सिद्धि,व्यतीपात,वरीयान्,परिघ,शिव,सिद्ध,साध्य,शुभ,शुक्ल,ब्रह्म,ऐन्द्र,वैधृति'),
    'karana': W('बव,बालव,कौलव,तैतिल,गरज,वणिज,विष्टि,शकुनि,चतुष्पाद,नाग,किंस्तुघ्न'),
    'masa': W('चैत्र,वैशाख,ज्येष्ठ,आषाढ,श्रावण,भाद्रपद,आश्वयुज,कार्तिक,मार्गशिर,पुष्य,माघ,फाल्गुन'),
    'rashi': W('मेष,वृषभ,मिथुन,कर्कटक,सिंह,कन्या,तुला,वृश्चिक,धनुस्,मकर,कुम्भ,मीन'),
    'rashi_masa': W('मेष,वृषभ,मिथुन,कटक,सिंह,कन्या,तुला,वृश्चिक,धनुर्,मकर,कुम्भ,मीन'),
    'vara': W('रविवार,सोमवार,मङ्गलवार,बुधवार,गुरुवार,शुक्रवार,शनिवार'),
    'vasara': W('भानु,इन्दु,भौम,सौम्य,गुरु,भृगु,स्थिर'),
    'paksha': W('शुक्ल,कृष्ण'),
    'ayana': W('उत्तरायण,दक्षिणायन'),
    'ayana_loc': W('उत्तरायणे,दक्षिणायने'),
    'ritu': W('वसन्त,ग्रीष्म,वर्ष,शरद्,हेमन्त,शिशिर'),
    'samvatsara': W('प्रभव,विभव,शुक्ल,प्रमोदूत,प्रजोत्पत्ति,आङ्गीरस,श्रीमुख,भाव,युव,धातृ,ईश्वर,बहुधान्य,प्रमाथि,विक्रम,वृष,चित्रभानु,स्वभानु,तारण,पार्थिव,व्यय,सर्वजित्,सर्वधारि,विरोधि,विकृति,खर,नन्दन,विजय,जय,मन्मथ,दुर्मुखि,हेविलम्बि,विलम्बि,विकारि,शार्वरि,प्लव,शुभकृत्,शोभकृत्,क्रोधि,विश्वावसु,पराभव,प्लवङ्ग,कीलक,सौम्य,साधारण,विरोधिकृत्,परिधावि,प्रमादि,आनन्द,राक्षस,नल,पिङ्गल,कालयुक्ति,सिद्धार्थि,रौद्रि,दुर्मति,दुन्दुभि,रुधिरोद्गारि,रक्ताक्षि,क्रोधन,अक्षय'),
    'tamil_month_en': W('Chithirai,Vaikasi,Aani,Aadi,Avani,Purattasi,Aippasi,Karthigai,Margazhi,Thai,Maasi,Panguni'),
    'tamil_month_ta': W('சித்திரை,வைகாசி,ஆனி,ஆடி,ஆவணி,புரட்டாசி,ஐப்பசி,கார்த்திகை,மார்கழி,தை,மாசி,பங்குனி'),
}
LABELS = {
    'tithi': ('तिथि', 'Tithi'), 'vara': ('वार', 'Weekday'), 'nak': ('नक्षत्र', 'Nakshatra'),
    'yoga': ('योग', 'Yoga'), 'karana': ('करण', 'Karana'), 'samvatsara': ('संवत्सर', 'Samvatsara'),
    'masa': ('मास', 'Month'), 'paksha': ('पक्ष', 'Paksha'), 'ritu': ('ऋतु', 'Ritu'), 'ayana': ('अयन', 'Ayana'),
    'rise': ('सूर्योदय', 'Sunrise'), 'set': ('सूर्यास्त', 'Sunset'), 'rahu': ('राहुकालम्', 'Rahu kalam'),
    'yama': ('यमगण्डम्', 'Yamagandam'), 'gulika': ('गुलिककालम्', 'Gulika kalam'),
    'abhijit': ('अभिजित्', 'Abhijit'), 'brahma': ('ब्राह्म मुहूर्त', 'Brahma muhurta'),
    'sk': ('सङ्कल्पम्', 'Sankalpam'), 'adhika': ('अधिक', 'Adhika'),
    'cap0': ('उद्देश्य', 'Intent'), 'cap1': ('काल', 'Cosmic time'), 'cap2': ('स्थान', 'Place'),
    'cap3': ('संवत्सर · ऋतु', 'Year and season'), 'cap4': ('मास · दिन', 'Month and day'), 'cap5': ('समापन', 'Closing'),
}


def tithi_name(i):
    return 'अमावास्या' if i == 29 else N['tithi'][i % 15]


def tithi_loc(i):
    return 'अमावास्यायां' if i == 29 else N['tithi_loc'][i % 15]


PLACES = {'india': 'जम्बूद्वीपे भरतवर्षे भरतखण्डे मेरोः दक्षिणदिग्भागे', 'americas': 'क्रौञ्चद्वीपे रमणकवर्षे'}


def sankalpam(s, vedic_weekday, place='india'):
    masa = (N['rashi_masa'][s['sun_rashi']] + ' मासे') if s['solar'] else \
        (('अधिक ' if s['adhika'] else '') + N['masa'][s['masa']] + ' मासे')
    return ['ममोपात्त समस्त दुरितक्षयद्वारा श्री परमेश्वर प्रीत्यर्थं', 'शुभे शोभने मुहूर्ते',
            'श्री महाविष्णोराज्ञया प्रवर्तमानस्य', 'अद्य ब्रह्मणः द्वितीय परार्धे', 'श्वेतवराह कल्पे',
            'वैवस्वत मन्वन्तरे', 'कलियुगे प्रथमपादे', PLACES.get(place, PLACES['india']),
            'अस्मिन् वर्तमाने व्यावहारिक ' + ('सौरमानेन' if s['solar'] else 'चान्द्रमानेन'),
            N['samvatsara'][s['samvatsara']] + ' नाम संवत्सरे', N['ayana_loc'][s['ayana']],
            N['ritu'][s['ritu']] + ' ऋतौ', masa, N['paksha'][s['paksha']] + ' पक्षे',
            tithi_loc(s['tithi']['idx']) + ' शुभतिथौ', N['vasara'][vedic_weekday] + ' वासर युक्तायां',
            N['nak'][s['nak']['idx']] + ' नक्षत्र युक्तायां', N['yoga'][s['yoga']['idx']] + ' योग',
            N['karana'][s['karana']] + ' करण युक्तायां', 'एवं गुण विशेषण विशिष्टायां अस्यां शुभतिथौ ।']


# ---------- transliteration ----------
OFFSET = {'te': 0x0C00, 'kn': 0x0C80, 'ml': 0x0D00, 'gu': 0x0A80, 'bn': 0x0980, 'or': 0x0B00}
FIX = {'bn': {'व': 'ব', 'ळ': 'ল'}}
VOW = {'अ': 'a', 'आ': 'ā', 'इ': 'i', 'ई': 'ī', 'उ': 'u', 'ऊ': 'ū', 'ऋ': 'ṛ', 'ॠ': 'ṝ', 'ए': 'e', 'ऐ': 'ai', 'ओ': 'o', 'औ': 'au'}
MAT = {'ा': 'ā', 'ि': 'i', 'ी': 'ī', 'ु': 'u', 'ू': 'ū', 'ृ': 'ṛ', 'ॄ': 'ṝ', 'े': 'e', 'ै': 'ai', 'ो': 'o', 'ौ': 'au'}
CON = {'क': 'k', 'ख': 'kh', 'ग': 'g', 'घ': 'gh', 'ङ': 'ṅ', 'च': 'c', 'छ': 'ch', 'ज': 'j', 'झ': 'jh', 'ञ': 'ñ',
       'ट': 'ṭ', 'ठ': 'ṭh', 'ड': 'ḍ', 'ढ': 'ḍh', 'ण': 'ṇ', 'त': 't', 'थ': 'th', 'द': 'd', 'ध': 'dh', 'न': 'n',
       'प': 'p', 'फ': 'ph', 'ब': 'b', 'भ': 'bh', 'म': 'm', 'य': 'y', 'र': 'r', 'ल': 'l', 'व': 'v', 'श': 'ś',
       'ष': 'ṣ', 'स': 's', 'ह': 'h', 'ळ': 'ḷ'}
OTHER = {'ं': 'ṁ', 'ः': 'ḥ', 'ँ': 'ṁ', 'ऽ': "'", '।': '|', '॥': '||'}
TA_C = {'क': 'க', 'ख': 'க', 'ग': 'க', 'घ': 'க', 'ङ': 'ங', 'च': 'ச', 'छ': 'ச', 'ज': 'ஜ', 'झ': 'ஜ', 'ञ': 'ஞ',
        'ट': 'ட', 'ठ': 'ட', 'ड': 'ட', 'ढ': 'ட', 'ण': 'ண', 'त': 'த', 'थ': 'த', 'द': 'த', 'ध': 'த', 'न': 'ந',
        'प': 'ப', 'फ': 'ப', 'ब': 'ப', 'भ': 'ப', 'म': 'ம', 'य': 'ய', 'र': 'ர', 'ल': 'ல', 'व': 'வ', 'श': 'ஶ',
        'ष': 'ஷ', 'स': 'ஸ', 'ह': 'ஹ', 'ळ': 'ள'}
TA_V = {'अ': 'அ', 'आ': 'ஆ', 'इ': 'இ', 'ई': 'ஈ', 'उ': 'உ', 'ऊ': 'ஊ', 'ऋ': 'ரு', 'ए': 'ஏ', 'ऐ': 'ஐ', 'ओ': 'ஓ', 'औ': 'ஔ'}
TA_M = {'ा': 'ா', 'ि': 'ி', 'ी': 'ீ', 'ु': 'ு', 'ू': 'ூ', 'ृ': '்ரு', 'े': 'ே', 'ै': 'ை', 'ो': 'ோ', 'ौ': 'ௌ', '्': '்'}


def iast(s):
    out, i = [], 0
    while i < len(s):
        ch = s[i]
        if ch in CON:
            out.append(CON[ch])
            nx = s[i + 1] if i + 1 < len(s) else ''
            if nx == '्':
                i += 1
            elif nx in MAT:
                out.append(MAT[nx]); i += 1
            else:
                out.append('a')
        elif ch in VOW:
            out.append(VOW[ch])
        else:
            out.append(OTHER.get(ch, ch))
        i += 1
    return ''.join(out)


def simple(s):
    x = iast(s).replace('ch', '\x02').replace('c', 'ch').replace('\x02', 'chh')
    for a, b in (('ā', 'a'), ('ī', 'i'), ('ū', 'u'), ('ṛ', 'ri'), ('ṝ', 'ri'), ('ṅ', 'n'), ('ñ', 'n'), ('ṭ', 't'),
                 ('ḍ', 'd'), ('ṇ', 'n'), ('ś', 'sh'), ('ṣ', 'sh'), ('ṁ', 'm'), ('ḥ', 'h'), ('ḷ', 'l')):
        x = x.replace(a, b)
    return ' '.join(w[:1].upper() + w[1:] for w in x.split(' '))


STOPS_DEV = set('कखगघचछजझटठडढतथदधपफबभ')
NASAL_DEV = set('ङञणनम')


def tamil(s):
    """Sanskrit in Tamil script, following common Tamil printing (சுபே, ப்ரஹ்மண:, முஹூர்த்தே)."""
    s = s.replace('श्र', 'स्र').replace('श्व', 'स्व')
    out = []
    n = len(s)
    for i, ch in enumerate(s):
        prev = s[i - 1] if i > 0 else ' '
        if ch == 'न':
            nxt2 = s[i + 2] if i + 2 < n else ''
            initial = prev in (' ', ',', '\u0001')
            before_dental = i + 1 < n and s[i + 1] == '्' and nxt2 != '' and nxt2 in 'तथदध'
            out.append('ந' if (initial or before_dental) else 'ன')
        elif ch == 'श':
            out.append('ச')
        elif ch in TA_C:
            out.append(TA_C[ch])
        elif ch in TA_V:
            out.append(TA_V[ch])
        elif ch in TA_M:
            out.append(TA_M[ch])
        elif ch in ('ं', 'ँ'):
            out.append('ம்')
        elif ch == 'ः':
            out.append(':')
        elif ch == 'ऽ':
            pass
        else:
            out.append(ch)
    t = ''.join(out)
    # ர் followed by a stop is written doubled: முஹூர்த்தே, வர்த்தமானே, பார்த்திப
    import re
    return re.sub(r'ர்([கசடதப])(?!்\1)', lambda m_: 'ர்' + m_.group(1) + '்' + m_.group(1), t)


def anusvara_style(s):
    """Telugu/Kannada print style: nasal + virama before a stop becomes anusvara (మన్వంతరే, చాంద్రమానేన)."""
    out = []
    i = 0
    while i < len(s):
        ch = s[i]
        if ch in NASAL_DEV and i + 2 < len(s) and s[i + 1] == '्' and s[i + 2] in STOPS_DEV:
            out.append('ं')
            i += 2
            continue
        out.append(ch)
        i += 1
    return ''.join(out)


def tr(s, script):
    if script in ('sa', '', None):
        return s
    if script == 'ta':
        return tamil(s)
    if script == 'iast':
        return iast(s)
    if script == 'en':
        return simple(s)
    if script in ('te', 'kn'):
        s = anusvara_style(s)
    d = OFFSET[script] - 0x0900
    fix = FIX.get(script, {})
    return ''.join(fix[c] if c in fix else (chr(ord(c) + d) if 0x0901 <= ord(c) <= 0x094D else c) for c in s)


def label(key, script):
    return LABELS[key][1] if script in ('en', 'iast') else tr(LABELS[key][0], script)


def sankalpam_lines(s, vedic_weekday, place='india'):
    """Recitation layout: [(caption, [line, ...])], line = [(devanagari_text, is_live), ...]."""
    n = N
    if s['solar']:
        masa = [(n['rashi_masa'][s['sun_rashi']], True), ('मासे', False)]
    else:
        masa = [(('अधिक ' if s['adhika'] else '') + n['masa'][s['masa']], True), ('मासे', False)]
    mana = 'सौरमानेन' if s['solar'] else 'चान्द्रमानेन'
    return [
        ('Intent', [[('ममोपात्त समस्त दुरितक्षयद्वारा', False)], [('श्री परमेश्वर प्रीत्यर्थं', False)],
                    [('शुभे शोभने मुहूर्ते', False)], [('श्री महाविष्णोराज्ञया प्रवर्तमानस्य', False)]]),
        ('Cosmic time', [[('अद्य ब्रह्मणः द्वितीय परार्धे', False)], [('श्वेतवराह कल्पे', False)],
                         [('वैवस्वत मन्वन्तरे', False)], [('कलियुगे प्रथमपादे', False)]]),
        ('Place', [[(PLACES.get(place, PLACES['india']), False)]]),
        ('Year and season', [[('अस्मिन् वर्तमाने व्यावहारिक ' + mana, False)],
                             [(n['samvatsara'][s['samvatsara']], True), ('नाम संवत्सरे', False)],
                             [(n['ayana_loc'][s['ayana']], True), (n['ritu'][s['ritu']], True), ('ऋतौ', False)]]),
        ('Month and day', [masa + [(n['paksha'][s['paksha']], True), ('पक्षे', False)],
                           [(tithi_loc(s['tithi']['idx']), True), ('शुभतिथौ', False)],
                           [(n['vasara'][vedic_weekday], True), ('वासर युक्तायां', False)],
                           [(n['nak'][s['nak']['idx']], True), ('नक्षत्र युक्तायां', False)],
                           [(n['yoga'][s['yoga']['idx']], True), ('योग', False),
                            (n['karana'][s['karana']], True), ('करण युक्तायां', False)]]),
        ('Closing', [[('एवं गुण विशेषण विशिष्टायां', False)], [('अस्यां शुभतिथौ ॥', False)]]),
    ]


def sankalpam_text(s, vedic_weekday, place, script):
    out = []
    for cap, lines in sankalpam_lines(s, vedic_weekday, place):
        out.append('\n'.join(tr(' '.join(t for t, _ in ln), script) for ln in lines))
    return '\n\n'.join(out)


# ---------- native display words ----------
try:
    from native import NATIVE
except ImportError:  # inside Kodi the module sits next to this file
    NATIVE = {}

CATS = ('tithi', 'nak', 'yoga', 'karana', 'masa', 'rashi', 'vara', 'paksha', 'ayana', 'ritu', 'samvatsara')


def src(cat, idx):
    """Devanagari source for a category item (tithi: 0-14, 15 = Amavasya)."""
    if cat == 'tithi':
        return 'अमावास्या' if idx == 15 else N['tithi'][idx]
    return N[cat][idx]


def tithi_cat(i):
    """engine tithi index 0-29 -> category index 0-15"""
    return 15 if i == 29 else i % 15


def disp(cat, idx, script):
    """Text to show for a category item in a script: native word if the language has one."""
    nat = NATIVE.get(script, {}).get(cat)
    if nat:
        return nat[idx]
    if cat == 'tmonth':
        return N['tamil_month_en'][idx]
    return tr(src(cat, idx), script)


def disp_label(key, script):
    if script in ('en', 'iast'):
        return LABELS[key][1]
    nat = NATIVE.get(script, {}).get('L', {})
    return nat.get(key) or tr(LABELS[key][0], script)
