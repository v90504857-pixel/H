"""
story.py - Longewala, December 1971.   EVERYTHING story-specific lives here.
Times are seconds from the start of assets/voiceover.mp3.
T(i) / E(i) = start / end of the i-th SPOKEN word (forced-aligned to the audio, see _WT/_WE below), so every
event is tied to the exact word.  Coordinates are real (lon, lat); Longewala / Ramgarh positions and the
route line are approximate and illustrative.
"""
_WT = [0.0, 0.19, 0.6, 0.97, 1.3, 1.67, 1.91, 2.13, 2.43, 2.83, 3.15, 3.71, 3.92, 3.95, 4.47, 4.85, 5.2, 5.49, 5.52, 6.17, 6.52, 6.86, 6.96, 7.04, 7.22, 7.56, 7.89, 8.24, 8.93, 9.17, 9.82, 10.24, 10.38, 11.07, 11.12, 11.44, 11.8, 11.88, 11.96, 12.29, 12.63, 12.75, 13.26, 13.71, 14.23, 14.36, 14.43, 14.82, 14.88, 15.15, 15.29, 15.63, 15.95, 16.16, 16.52, 16.94, 17.06, 17.46, 17.84, 18.43, 18.74, 18.98, 19.41, 19.72, 19.82, 20.15, 20.41, 20.97, 21.12, 21.41, 21.6, 21.89, 22.41, 22.58, 22.69, 22.87, 23.13, 23.24, 23.67, 23.88, 24.4, 24.78, 25.17, 25.74, 26.15, 26.35, 26.84, 26.92, 27.54, 27.83, 27.97, 28.58, 28.78, 29.12, 29.22, 29.78, 29.89, 29.96, 30.15, 30.21, 30.58, 31.16, 31.28, 31.67, 32.12, 32.44, 32.98, 33.01, 33.46, 33.8, 33.89, 34.27, 34.4, 34.84, 35.0, 35.33, 35.42, 35.51, 35.92, 36.3, 36.48, 36.61, 36.7, 37.02, 37.23, 37.61, 37.97, 38.11, 38.54, 38.96, 39.05, 39.41, 40.06, 40.33, 40.73, 40.99, 41.51, 41.72, 41.88, 42.26, 42.4, 42.71, 43.16, 43.24, 43.51, 43.59, 43.99, 44.26, 44.58, 44.76, 45.0, 45.11, 45.55, 45.68, 46.46, 46.55, 46.83, 47.21, 47.49, 47.77, 48.09, 48.25, 48.5, 48.83, 48.97, 49.39, 49.71, 50.14, 50.23, 50.29, 50.65, 50.95, 51.33, 51.81, 51.88, 52.4, 52.84, 52.94, 53.26, 53.51, 53.62, 53.97, 54.31, 54.62, 54.92, 55.19, 55.58, 55.72, 56.31, 56.55, 57.1, 57.51, 57.95, 58.01, 58.33, 58.64, 58.72, 59.08, 59.68, 59.94, 60.29, 60.56, 61.1, 61.44, 61.55, 62.1, 62.27, 62.95, 63.2, 63.31, 63.55, 63.82, 64.18, 64.7, 64.79, 65.04, 65.28, 65.66, 66.1, 66.18, 66.53, 66.81, 67.12, 67.53, 67.86, 67.91, 68.44, 68.9, 69.5, 69.88, 70.23, 70.37, 70.97, 71.2, 71.82, 71.89, 72.34, 72.44, 72.88, 72.97, 73.1, 73.61, 73.72, 73.91, 74.11, 74.56, 74.81, 75.33, 75.76, 75.84, 76.22, 76.44, 76.74, 76.92, 76.98, 77.37, 77.86, 77.94, 78.35, 78.69, 79.24, 79.42, 79.71, 79.99, 80.6, 80.78, 81.12, 81.35]
_WE = [0.18, 0.59, 0.96, 1.29, 1.66, 1.9, 2.12, 2.42, 2.82, 3.14, 3.7, 3.91, 3.94, 4.46, 4.84, 5.19, 5.48, 5.51, 6.16, 6.51, 6.85, 6.95, 7.03, 7.21, 7.55, 7.88, 8.23, 8.92, 9.16, 9.81, 10.23, 10.37, 11.06, 11.11, 11.43, 11.79, 11.87, 11.95, 12.28, 12.62, 12.74, 13.25, 13.7, 14.22, 14.35, 14.42, 14.81, 14.87, 15.14, 15.28, 15.62, 15.94, 16.15, 16.51, 16.93, 17.05, 17.45, 17.83, 18.42, 18.73, 18.97, 19.4, 19.71, 19.81, 20.14, 20.4, 20.96, 21.11, 21.4, 21.59, 21.88, 22.4, 22.57, 22.68, 22.86, 23.12, 23.23, 23.66, 23.87, 24.39, 24.77, 25.16, 25.73, 26.14, 26.34, 26.83, 26.91, 27.53, 27.82, 27.96, 28.45, 28.77, 29.11, 29.21, 29.77, 29.88, 29.95, 30.14, 30.2, 30.57, 31.15, 31.27, 31.66, 32.11, 32.43, 32.97, 33.0, 33.45, 33.79, 33.88, 34.26, 34.39, 34.83, 34.99, 35.32, 35.41, 35.5, 35.91, 36.29, 36.47, 36.6, 36.69, 37.01, 37.22, 37.6, 37.96, 38.1, 38.53, 38.95, 39.04, 39.4, 40.05, 40.32, 40.72, 40.98, 41.5, 41.71, 41.87, 42.25, 42.39, 42.7, 43.15, 43.23, 43.5, 43.58, 43.98, 44.25, 44.57, 44.75, 44.99, 45.1, 45.54, 45.67, 46.45, 46.54, 46.82, 47.2, 47.48, 47.76, 48.08, 48.24, 48.49, 48.82, 48.96, 49.38, 49.7, 50.13, 50.22, 50.28, 50.64, 50.94, 51.32, 51.8, 51.87, 52.39, 52.83, 52.93, 53.25, 53.5, 53.61, 53.96, 54.3, 54.61, 54.91, 55.18, 55.57, 55.71, 56.3, 56.54, 57.09, 57.5, 57.94, 58.0, 58.32, 58.63, 58.71, 59.07, 59.67, 59.93, 60.28, 60.55, 61.09, 61.43, 61.54, 62.09, 62.26, 62.94, 63.19, 63.3, 63.54, 63.81, 64.17, 64.69, 64.78, 65.03, 65.27, 65.65, 66.09, 66.17, 66.52, 66.8, 67.11, 67.52, 67.85, 67.9, 68.43, 68.89, 69.49, 69.87, 70.22, 70.36, 70.83, 71.19, 71.81, 71.88, 72.33, 72.43, 72.87, 72.96, 73.09, 73.6, 73.71, 73.9, 74.1, 74.55, 74.8, 75.32, 75.75, 75.83, 76.21, 76.43, 76.73, 76.91, 76.97, 77.36, 77.85, 77.93, 78.34, 78.68, 79.23, 79.41, 79.7, 79.98, 80.59, 80.77, 81.11, 81.34, 82.01]


def T(i, off=0.0):
    return _WT[i] + off


def E(i, off=0.0):
    return _WE[i] + off


AUDIO_FILE = "voiceover.mp3"
VIDEO_END = 82.02
UNROLL_CUT = -180.0
HOOK_EASE = True
HOOK_BLUR = 2.0
AVATAR_CAP = (170, 40, 40)
CAPTION = dict(size=42, y=1060)
ROUTE_WIDTH = 0.7

# ------------------------------------------------------------------ places
L = (70.12, 27.52)      # Longewala post (approx.)
B = (69.97, 27.50)      # border (approx.)
START = (68.45, 28.20)  # where the Pakistani column starts (illustrative)
R = (70.55, 27.25)      # Ramgarh (approx.)
J = (70.91, 26.92)      # Jaisalmer


def P(i0, i1, text, hl=()):
    return (text, T(i0), E(i1), set(hl))


# ------------------------------------------------------------------ 1) PHRASES = captions + timing (word index ranges)
PHRASES = [
    P(0, 4, "In December 1971,", {"1971"}),                                              # 0
    P(5, 15, "about 120 Indian soldiers held a lonely desert post", {"120", "soldiers", "post"}),   # 1
    P(16, 20, "against a Pakistani armored column.", {"armored"}),                       # 2
    P(21, 26, "And they had just one job:", {"job"}),                                    # 3
    P(27, 29, "survive until sunrise.", {"survive", "sunrise"}),                         # 4
    P(30, 32, "This is Longewala,", {"longewala"}),                                      # 5
    P(33, 41, "a border post in the Thar Desert of Rajasthan,", {"thar", "rajasthan"}),  # 6
    P(42, 46, "16 kilometers from the border.", {"16"}),                                 # 7
    P(47, 57, "You see, the 1971 war began on December 3.", {"1971", "december", "3"}), # 8
    P(58, 61, "Pakistan's plan was bold:", {"plan"}),                                    # 9
    P(62, 66, "cross the border, take Longewala,", {"cross", "longewala"}),              # 10
    P(67, 77, "then push on toward Ramgarh and the air base at Jaisalmer.", {"ramgarh", "jaisalmer"}),  # 11
    P(78, 84, "A Pakistani brigade commander reportedly boasted of", {"boasted"}),       # 12
    P(85, 87, "breakfast at Longewala,", {"breakfast", "longewala"}),                    # 13
    P(88, 90, "lunch at Ramgarh,", {"lunch", "ramgarh"}),                                # 14
    P(91, 94, "and dinner at Jaisalmer.", {"dinner", "jaisalmer"}),                      # 15
    P(95, 100, "On the night of December 4,", {"night", "4"}),                           # 16
    P(101, 105, "an Indian patrol heard engines.", {"engines"}),                         # 17
    P(106, 117, "A large column of tanks and infantry was heading for the post.", {"tanks", "infantry"}),  # 18
    P(118, 128, "Estimates put it at around 2,000 troops and 40 tanks.", {"2,000", "40"}),  # 19
    P(129, 135, "The post's commander, Major Kuldip Singh Chandpuri,", {"kuldip", "singh", "chandpuri"}),  # 20
    P(136, 140, "could have retreated on foot.", {"retreated"}),                         # 21
    P(141, 145, "Instead, he chose to hold.", {"hold"}),                                 # 22
    P(146, 153, "All night, he asked for tanks and reinforcements.", {"tanks", "reinforcements"}),  # 23
    P(154, 159, "But help wasn't coming before dawn.", {"dawn"}),                        # 24
    P(160, 166, "His men fought with anti-tank weapons.", {"anti-tank"}),                # 25
    P(167, 175, "And the soft desert sand slowed the Pakistani tanks.", {"sand", "slowed"}),  # 26
    P(176, 181, "At first light on December 5,", {"december", "5"}),                     # 27
    P(182, 187, "Hawker Hunter jets arrived from Jaisalmer.", {"hawker", "hunter"}),     # 28
    P(188, 193, "No Pakistani aircraft protected the column.", {"no"}),                  # 29
    P(194, 206, "According to Indian accounts, about 36 Pakistani tanks were destroyed or abandoned,", {"36", "destroyed"}),  # 30
    P(207, 212, "along with over 100 vehicles,", {"100"}),                               # 31
    P(213, 219, "and about 200 soldiers were killed.", {"200", "killed"}),               # 32
    P(220, 223, "Two Indian soldiers died.", {"two", "died"}),                           # 33
    P(224, 231, "A Pakistani cavalry commander, Brigadier Z. A. Khan,", {"khan"}),       # 34
    P(232, 244, "later criticized the planning and leadership of the operation in his own memoir.", {"criticized", "memoir"}),  # 35
    P(245, 251, "Major Chandpuri received the Maha Vir Chakra.", {"maha", "vir", "chakra"}),  # 36
    P(252, 259, "And the battle inspired the Bollywood film Border.", {"bollywood", "border"}),  # 37
    P(260, 263, "120 soldiers.", {"120"}),                                               # 38
    P(264, 265, "1 night.", {"1"}),                                                      # 39
    P(266, 267, "One sunrise.", {"sunrise"}),                                            # 40
]

# ------------------------------------------------------------------ 2) ROUTE = Pakistan's plan (illustrative)
WAYPOINTS = [
    ("Start", START[0], START[1], "w"),
    ("Border", B[0], B[1], "w"),
    ("Longewala", L[0], L[1], "w"),
    ("Ramgarh", R[0], R[1], "w"),
    ("Jaisalmer", J[0], J[1], "w"),
]
ROUTE_SCHEDULE = [(T(58), "Start"), (T(64), "Border"), (T(66, 0.2), "Longewala"), (T(71, 0.1), "Ramgarh"), (T(77, 0.3), "Jaisalmer")]
ROUTE_HIDE = [(T(95), T(260))]     # line shown only while the plan is described
WALKER = None

# ------------------------------------------------------------------ 3) CAMERA  (t, lon, lat, zoom, rot, tilt)
CAMERA = [
    (0.00, 70.12, 27.52, 72, -38, 58),       # hook: extreme close-up
    (1.90, 70.05, 27.50, 14, 0, 36),         # lands as "120 soldiers" tag pops
    (4.00, 70.10, 27.52, 30, 12, 42),        # lonely desert post
    (6.40, 69.95, 27.55, 46, -10, 44),       # armored column from the west
    (8.30, 70.12, 27.52, 60, 8, 46),         # survive until sunrise
    (10.5, 70.12, 27.52, 66, -8, 48),        # Longewala
    (13.4, 70.05, 27.50, 90, -14, 50),       # 16 km to the border
    (15.0, 70.10, 27.52, 60, -6, 46),
    (16.7, 71.00, 28.00, 8.5, 12, 38),       # the war begins (wide)
    (18.3, 70.60, 27.70, 14, 6, 40),
    (19.5, 69.45, 27.85, 44, -14, 46),       # cross the border
    (20.6, 70.12, 27.52, 56, 8, 46),         # take Longewala
    (22.0, 70.50, 27.28, 56, -12, 46),       # Ramgarh
    (23.4, 70.90, 26.95, 56, 10, 46),        # Jaisalmer air base
    (24.9, 70.55, 27.30, 38, 0, 42),         # the boast
    (26.5, 70.12, 27.52, 80, -8, 46),        # breakfast at Longewala
    (27.8, 70.55, 27.25, 80, 10, 46),        # lunch at Ramgarh
    (29.2, 70.90, 26.95, 80, -10, 46),       # dinner at Jaisalmer
    (30.7, 70.12, 27.52, 50, 6, 48),         # night, Dec 4
    (32.6, 70.00, 27.55, 62, -10, 50),       # engines
    (34.8, 69.95, 27.55, 60, 12, 50),        # column of tanks
    (37.2, 70.12, 27.52, 70, -6, 48),        # estimates
    (39.2, 70.12, 27.52, 90, 6, 50),         # commander
    (42.0, 70.12, 27.52, 75, -12, 50),       # could have retreated
    (43.8, 70.12, 27.52, 105, 8, 52),        # chose to hold (hard zoom-in)
    (46.0, 70.10, 27.52, 80, -8, 50),        # asked for reinforcements
    (48.4, 70.00, 27.55, 70, 12, 48),        # anti-tank weapons
    (50.8, 69.90, 27.55, 55, -10, 46),       # soft sand
    (53.0, 70.12, 27.52, 52, 4, 44),         # first light
    (54.4, 70.91, 26.92, 80, -6, 46),        # jets leave Jaisalmer
    (55.9, 70.50, 27.20, 62, 12, 46),
    (57.2, 70.00, 27.55, 50, -8, 44),        # no air cover
    (59.0, 70.05, 27.50, 30, 8, 42),         # accounts / scoreboard
    (62.0, 70.10, 27.52, 24, -8, 40),
    (65.0, 70.10, 27.50, 20, 6, 38),
    (67.6, 70.00, 27.60, 16, -4, 36),
    (69.6, 69.60, 27.90, 22, -10, 42),       # Pakistani commander
    (72.6, 70.00, 27.60, 16, 8, 38),
    (74.6, 70.12, 27.52, 60, -6, 44),        # Chandpuri decorated
    (76.6, 70.12, 27.52, 70, 8, 46),
    (79.2, 70.12, 27.52, 40, 0, 40),
    (82.1, 70.12, 27.52, 40, 0, 40),
]

# ------------------------------------------------------------------ 4) EVENTS
RED, BLUE, GREEN, DRED, ROYAL = (210, 36, 46), (40, 150, 240), (30, 170, 80), (190, 30, 44), (50, 90, 190)
EVENTS = [
    # grade: night (Dec 4 night) and dawn (first light)
    dict(type="tint", t0=T(95), t1=T(176), fade=1.0, fade_in=1.2, mult=(0.48, 0.60, 0.92), vignette=0.5),
    dict(type="tint", t0=T(176), t1=T(184), fade=1.6, fade_in=1.0, mult=(1.04, 0.96, 0.82), add=(26, 14, 0), vignette=0.15),

    # ---- hook
    dict(type="badge", geo=L, t0=0.12, t1=2.2, fade=1.0, r=52, world=14, exp=1.15, rmin=20, rmax=270, shape="hex", spin=-34),
    dict(type="tag", text="DEC 1971", screen=(360, 170), t0=T(2), t1=3.8, size=96, rot=-3, mode="yellow"),
    dict(type="tag", text="120 SOLDIERS", geo=L, dy=-210, t0=T(6), t1=E(15), size=62, rot=-5, mode="red"),
    dict(type="icon", kind="hat", geo=L, dy=-60, t0=T(10), t1=E(29), r=56, fill=BLUE, world=30, rmin=40, rmax=70),
    dict(type="pin", geo=L, t0=T(13), t1=E(32)),
    dict(type="icon", kind="tank", geo=B, dx=-190, dy=-170, t0=T(18), t1=7.0, r=58, fill=RED, bob=4),
    dict(type="icon", kind="tank", geo=B, dx=0, dy=-190, t0=T(19), t1=7.0, r=58, fill=RED, bob=4, phase=1.0),
    dict(type="icon", kind="tank", geo=B, dx=190, dy=-170, t0=T(20), t1=7.0, r=58, fill=RED, bob=4, phase=2.0),
    dict(type="tag", text="1 JOB", screen=(360, 330), t0=T(24), t1=T(27), size=110, rot=-4, mode="yellow"),
    dict(type="tag", text="SURVIVE", screen=(360, 330), t0=T(27), t1=E(29, 0.4), size=100, rot=-3, mode="yellow"),
    dict(type="tag", text="UNTIL SUNRISE", screen=(360, 440), t0=T(28), t1=E(29, 0.4), size=58, rot=3, mode="red"),

    # ---- this is Longewala
    dict(type="tag", text="LONGEWALA", geo=L, dy=-190, t0=T(32), t1=E(46), size=78, rot=-4, mode="white"),
    dict(type="tag", text="THAR DESERT", geo=L, dy=170, t0=T(38), t1=E(41), size=60, rot=5, mode="yellow"),
    dict(type="tag", text="RAJASTHAN", geo=L, dy=260, t0=T(41), t1=E(41, 0.2), size=54, rot=-3, mode="blue"),
    dict(type="arrow", a=dict(geo=L), b=dict(geo=L, dx=-230, dy=70), gap=70, lift=0, t0=T(42), t1=E(46, 0.1), grow=1.0, label="16 KM", color=(255, 255, 255)),
    dict(type="tag", text="BORDER", geo=L, dx=-190, dy=140, t0=T(46), t1=E(46, 0.35), size=50, rot=-4, mode="red"),

    # ---- war begins
    dict(type="country", names=["Pakistan"], color=(220, 30, 40), alpha=0.42, t0=T(53), t1=E(57, 1.0)),
    dict(type="country", names=["India"], color=(40, 150, 240), alpha=0.30, t0=T(53, 0.15), t1=E(57, 1.0)),
    dict(type="tag", text="WAR BEGINS", screen=(360, 420), t0=T(53), t1=E(57), size=70, rot=-5, mode="red"),
    dict(type="tag", text="DEC 3, 1971", screen=(360, 170), t0=T(55), t1=E(57), size=92, rot=-3, mode="yellow"),

    # ---- Pakistan's plan
    dict(type="tag", text="PAKISTAN'S PLAN", screen=(360, 250), t0=T(58), t1=T(62, 0.1), size=56, rot=-3, mode="blue"),
    dict(type="tag", text="CROSS THE BORDER", geo=B, dy=-150, t0=T(62), t1=T(65), size=52, rot=-4, mode="white"),
    dict(type="tag", text="TAKE LONGEWALA", geo=L, dy=-180, t0=T(65), t1=T(71, 0.1), size=52, rot=4, mode="red"),
    dict(type="tag", text="RAMGARH", geo=R, dy=-140, t0=T(71), t1=T(74), size=64, rot=-4, mode="white"),
    dict(type="icon", kind="plane", geo=J, dy=-90, t0=T(74), t1=E(77, 1.2), r=58, fill=BLUE, world=30, rmin=44, rmax=70),
    dict(type="tag", text="JAISALMER", geo=J, dy=-210, t0=T(77), t1=E(77, 1.2), size=64, rot=3, mode="yellow"),

    # ---- the boast
    dict(type="icon", kind="hat", screen=(360, 540), t0=T(81), t1=E(94, 0.2), r=58, fill=RED),
    dict(type="bubble", lines=["BREAKFAST at Longewala,", "LUNCH at Ramgarh,", "DINNER at Jaisalmer."], screen=(360, 410), t0=T(84, 0.1), t1=E(94, 0.2), type_t0=T(84, 0.2), type_dur=3.3, w=560, h=230, size=34, dy_box=-270, highlight=[]),
    dict(type="tag", text="BREAKFAST", geo=L, dy=150, t0=T(85), t1=T(88), size=60, rot=-4, mode="yellow"),
    dict(type="tag", text="LUNCH", geo=R, dy=150, t0=T(88), t1=T(91), size=60, rot=4, mode="yellow"),
    dict(type="tag", text="DINNER", geo=J, dy=150, t0=T(92), t1=E(94, 0.2), size=60, rot=-3, mode="yellow"),

    # ---- the night of December 4
    dict(type="tag", text="NIGHT", screen=(360, 270), t0=T(97), t1=T(101), size=64, rot=3, mode="white"),
    dict(type="tag", text="DEC 4", screen=(360, 170), t0=T(99), t1=T(106), size=110, rot=-3, mode="yellow"),
    dict(type="icon", kind="hat", geo=L, dy=-90, t0=T(103), t1=T(129), r=56, fill=BLUE, world=60, rmin=44, rmax=64),
    dict(type="tag", text="ENGINES!", geo=L, dy=-230, t0=T(105), t1=T(108), size=66, rot=6, mode="red"),
    dict(type="icon", kind="tank", geo=L, dx=-290, dy=20, t0=T(110), t1=T(131), r=46, fill=RED, bob=4),
    dict(type="icon", kind="tank", geo=L, dx=-185, dy=20, t0=T(110, 0.2), t1=T(131), r=46, fill=RED, bob=4, phase=1.0),
    dict(type="icon", kind="tank", geo=L, dx=-80, dy=20, t0=T(110, 0.4), t1=T(131), r=46, fill=RED, bob=4, phase=2.0),
    dict(type="icon", kind="hat", geo=L, dx=-240, dy=125, t0=T(112), t1=T(131), r=42, fill=RED, bob=4, phase=0.5),
    dict(type="icon", kind="hat", geo=L, dx=-130, dy=125, t0=T(112, 0.25), t1=T(131), r=42, fill=RED, bob=4, phase=1.5),
    dict(type="tag", text="ESTIMATES", screen=(360, 230), t0=T(118), t1=T(131), size=46, rot=-2, mode="blue"),
    dict(type="counter", fmt="{n:,} TROOPS", final_fmt="~2,000 TROOPS", n0=0, n1=2000, screen=(360, 330), c0=T(123), c1=T(125, 0.3), t0=T(122), t1=T(131), size=62, rot=-2),
    dict(type="counter", fmt="{n} TANKS", final_fmt="~40 TANKS", n0=0, n1=40, screen=(360, 430), c0=T(127), c1=T(128, 0.2), t0=T(126), t1=T(131), size=62, rot=2),

    # ---- the commander
    dict(type="pin", geo=L, t0=T(129), t1=T(154)),
    dict(type="badge", geo=L, dy=-140, t0=T(130), t1=T(154), fade=0.4, r=46, world=70, exp=0.5, rmin=34, rmax=56, shape="circle"),
    dict(type="tag", text="MAJOR KULDIP SINGH", screen=(360, 250), t0=T(132), t1=T(141), size=42, rot=-2, mode="white"),
    dict(type="tag", text="CHANDPURI", screen=(360, 340), t0=T(135), t1=T(141), size=82, rot=2, mode="yellow"),
    dict(type="arrow", a=dict(geo=L, dx=40, dy=-30), b=dict(geo=L, dx=300, dy=-120), gap=0, t0=T(138), t1=T(142, 0.2), grow=0.9, label="RETREAT?", color=(255, 90, 90)),
    dict(type="tag", text="HOLD THE POST", screen=(360, 300), t0=T(143), t1=T(146, 0.3), size=60, rot=-3, mode="blue"),
    dict(type="icon", kind="check", geo=L, dy=120, t0=T(145), t1=T(154), r=52, fill=GREEN, world=105, rmin=40, rmax=60),

    # ---- asked for help, none came
    dict(type="tag", text="ALL NIGHT", screen=(360, 250), t0=T(146), t1=T(154), size=72, rot=-3, mode="yellow"),
    dict(type="icon", kind="tank", geo=L, dx=-150, dy=160, t0=T(151), t1=T(160), r=50, fill=BLUE, fill_to=RED, t_change=T(155), slash_t0=T(156)),
    dict(type="icon", kind="hat", geo=L, dx=-30, dy=160, t0=T(153), t1=T(160), r=50, fill=BLUE, fill_to=RED, t_change=T(155, 0.2), slash_t0=T(157)),
    dict(type="tag", text="NO HELP TILL DAWN", screen=(360, 350), t0=T(155), t1=T(160, 0.2), size=46, rot=-3, mode="red"),

    # ---- the fight
    dict(type="icon", kind="rifle", geo=L, dx=-70, dy=-120, t0=T(162), t1=T(167), r=52, fill=BLUE, world=70, rmin=40, rmax=60),
    dict(type="icon", kind="rifle", geo=L, dx=70, dy=-120, t0=T(162, 0.2), t1=T(167), r=52, fill=BLUE, world=70, rmin=40, rmax=60),
    dict(type="tag", text="ANTI-TANK WEAPONS", screen=(360, 300), t0=T(164), t1=T(168, 0.1), size=44, rot=-3, mode="white"),
    dict(type="tag", text="SOFT SAND", screen=(360, 300), t0=T(169), t1=T(176), size=84, rot=3, mode="yellow"),
    dict(type="tag", text="SLOWED", screen=(360, 430), t0=T(172), t1=T(176), size=70, rot=-4, mode="red"),
    dict(type="icon", kind="tank", geo=L, dx=-240, dy=90, t0=T(174), t1=T(178), r=48, fill=RED, bob=3),
    dict(type="icon", kind="tank", geo=L, dx=-130, dy=90, t0=T(175), t1=T(178), r=48, fill=RED, bob=3, phase=1.0),

    # ---- sunrise, jets
    dict(type="tag", text="AT FIRST LIGHT", screen=(360, 250), t0=T(177), t1=T(182), size=56, rot=-3, mode="white"),
    dict(type="tag", text="DEC 5", screen=(360, 170), t0=T(180), t1=T(188), size=110, rot=3, mode="yellow"),
    dict(type="icon", kind="plane", geo=J, dy=-140, t0=T(182), t1=T(188), r=58, fill=BLUE, world=80, rmin=44, rmax=64, bob=3),
    dict(type="icon", kind="plane", geo=J, dx=110, dy=-85, t0=T(183), t1=T(188), r=58, fill=BLUE, world=80, rmin=44, rmax=64, bob=3, phase=1.5),
    dict(type="arrow", a=dict(geo=J, dy=-60), b=dict(geo=L), gap=0, t0=T(182), t1=T(187, 0.5), grow=1.4, label="HUNTERS", color=(255, 255, 255)),
    dict(type="tag", text="HAWKER HUNTERS", screen=(360, 320), t0=T(182), t1=T(188), size=52, rot=-3, mode="yellow"),

    # ---- no air cover
    dict(type="tag", text="NO AIR COVER", screen=(360, 320), t0=T(188), t1=E(193), size=60, rot=3, mode="red"),
    dict(type="icon", kind="plane", geo=L, dx=-150, dy=100, t0=T(189), t1=E(193, 0.2), r=56, fill=BLUE, fill_to=RED, t_change=T(190), slash_t0=T(191)),

    # ---- scoreboard (Indian accounts)
    dict(type="icon", kind="tank", screen=(105, 250), t0=T(198), t1=E(223, 0.2), r=52, fill=DRED, slash_t0=T(204)),
    dict(type="counter", fmt="{n} TANKS", final_fmt="36 TANKS", n0=0, n1=36, screen=(420, 250), c0=T(199), c1=T(200, 0.4), t0=T(198), t1=E(223, 0.2), size=58, rot=0),
    dict(type="tag", text="DESTROYED OR ABANDONED", screen=(400, 312), t0=T(204), t1=E(223, 0.2), size=30, rot=0, mode="white"),
    dict(type="icon", kind="car", screen=(105, 410), t0=T(209), t1=E(223, 0.2), r=52, fill=DRED, slash_t0=T(212)),
    dict(type="counter", fmt="{n}+ VEHICLES", final_fmt="100+ VEHICLES", n0=0, n1=100, screen=(420, 410), c0=T(210), c1=T(211, 0.3), t0=T(209), t1=E(223, 0.2), size=50, rot=0),
    dict(type="icon", kind="skull", screen=(105, 560), t0=T(214), t1=E(223, 0.2), r=52, fill=DRED),
    dict(type="counter", fmt="~{n} KILLED", final_fmt="~200 KILLED", n0=0, n1=200, screen=(420, 560), c0=T(215), c1=T(216, 0.4), t0=T(214), t1=E(223, 0.2), size=58, rot=0),
    dict(type="icon", kind="hat", screen=(105, 710), t0=T(220), t1=E(223, 0.2), r=52, fill=ROYAL),
    dict(type="tag", text="2 INDIAN SOLDIERS", screen=(420, 710), t0=T(220), t1=E(223, 0.2), size=40, rot=0, mode="blue"),

    # ---- Brigadier Khan's memoir
    dict(type="tag", text="BRIG. Z. A. KHAN", screen=(360, 290), t0=T(228), t1=T(244, 0.1), size=46, rot=-2, mode="white"),
    dict(type="icon", kind="hat", screen=(360, 420), t0=T(227), t1=T(244, 0.1), r=58, fill=RED),
    dict(type="tag", text="CRITICIZED", screen=(360, 540), t0=T(233), t1=T(244, 0.1), size=64, rot=3, mode="red"),
    dict(type="tag", text="PLANNING", screen=(360, 640), t0=T(235), t1=T(244, 0.1), size=50, rot=-2, mode="blue"),
    dict(type="tag", text="LEADERSHIP", screen=(360, 730), t0=T(237), t1=T(244, 0.1), size=50, rot=2, mode="blue"),
    dict(type="icon", kind="passport", screen=(590, 420), t0=T(244), t1=T(245, 0.3), r=58, fill=ROYAL),

    # ---- Maha Vir Chakra, the film
    dict(type="pin", geo=L, t0=T(245), t1=T(260)),
    dict(type="badge", geo=L, dy=-140, t0=T(246), t1=T(260), fade=0.3, r=50, world=60, exp=0.5, rmin=36, rmax=60, shape="circle"),
    dict(type="tag", text="MAHA VIR CHAKRA", screen=(360, 300), t0=T(249), t1=E(251, 0.5), size=48, rot=-3, mode="yellow"),
    dict(type="icon", kind="check", geo=L, dy=120, t0=T(251), t1=T(260), r=52, fill=GREEN, world=70, rmin=40, rmax=60),
    dict(type="confetti", geo=L, dy=-60, t0=T(251), dur=1.8, count=80),
    dict(type="tag", text="BOLLYWOOD", screen=(360, 300), t0=T(257), t1=T(260, 0.1), size=70, rot=3, mode="white"),
    dict(type="tag", text="FILM: BORDER", screen=(360, 400), t0=T(259), t1=T(260, 0.1), size=60, rot=-3, mode="blue"),
]

# ------------------------------------------------------------------ 5) FINALE
FINALE = dict(t0=T(260), pills=[("120 SOLDIERS", T(260)), ("1 NIGHT", T(264)), ("ONE SUNRISE", T(266))],
              spin=(62, 24, 72, 27.5), spin_dur=2.8, route=True, home_pin=True)
