"""Where on a reef each thing grows.

Coral does not thin smoothly with depth. A reef has parts, the parts are in a
fixed order, and which part you are standing on decides not only how much coral
there is but what shape it is. Four metres down on the fore reef is eighty per
cent cover of tables and thickets; two metres down on the flat behind the crest
is a scoured rubble pavement with encrusting colonies and nothing standing more
than a hand's width off it. Same light, same water, twenty metres apart.

Three things decide it, and only one of them was in the first version:

  light      falls about ten per cent a metre in clear tropical water, so it
             sets the ceiling and nothing else does below twenty metres;
  wave       peaks in the top few metres and scours them, which is why the
             shallowest ground is not the richest and why nothing delicate
             grows there;
  substrate  coral needs rock. Sand collects in the low ground between spurs
             and on the flats beyond them, and coral cannot attach to it. This
             is the term that makes a plan view read as a reef rather than as a
             depth gradient — without it every contour looks the same all the
             way along, which is exactly what the first reef looked like.

Nothing here is specific to one site. It reads a heightfield and works out where
the reef's parts are from the ground itself, so it applies to surveyed terrain
and constructed terrain alike.
"""

from __future__ import annotations

import numpy as np

# Cover a reef can hold at a given depth, with rock under it and nothing else
# against it. Read off Caribbean and Red Sea fore-reef surveys: the peak is at
# four to ten metres, not at the surface, because the surface is where the waves
# are. Below twenty-five metres it is plates and sponges and falling.
# The curve has to reach nought, and it did not.
#
# It used to stop at sixty metres with four per cent, and `np.interp` clamps
# past the end of its table rather than continuing — so every depth below
# sixty metres came back four per cent, for ever. Thuwal Deep is five hundred
# and fifty metres down and was handed a coral ceiling of four per cent over
# five square kilometres of seabed, which is why a place built specifically to
# have no reef on it kept being given reef habitat.
#
# Zooxanthellate coral needs light and runs out of it. Mesophotic reefs reach
# about a hundred and fifty metres in the clearest water and nothing builds
# below that, so the curve goes to nought there. Between sixty and a hundred
# and fifty it is a taper and not a survey: nobody counted this and the shape
# is chosen, which matters little because no place on this platform sits in
# that band — what matters is that the end of it is nought rather than a
# clamp.
DEPTH_M = (0.0, 1.0, 2.5, 4.0, 8.0, 14.0, 20.0, 25.0, 30.0, 36.0, 60.0,
           100.0, 150.0)
COVER = (0.10, 0.42, 0.34, 0.76, 0.84, 0.74, 0.56, 0.42, 0.26, 0.15, 0.04,
         0.01, 0.0)

# A Red Sea lagoon is not a fore reef, and has its own curve.
#
# The curve above peaks at 0.76 to 0.84 between four and fourteen metres. In
# the Al Wajh lagoon, where Red Sea Global's reefs are, that is the *best*
# measured site and not the typical one. Atta, Coker, Sinclair-Taylor,
# DiBattista, Kattan, Monroe and Berumen, "Conspicuous and cryptic reef fishes
# from a unique and economically important region in the northern Red Sea",
# PLoS ONE 14(10):e0223365, 2019, doi 10.1371/journal.pone.0223365, ran three
# 25 m point-intercept transects at each of eight lagoon sites, 2.5 to 9 m, in
# early 2016 (their Table 5). Hard coral was 39.5% of the benthos (22 to 57%)
# with 31.8% sand under it, which is 58% (39 to 82%) of the ground that is not
# sand — the number comparable to this table, which is cover with rock under
# it. So the old peak is 1.4 times the lagoon's mean. Bruckner and Dempsey,
# "The status, threats, and resilience of reef-building corals of the Saudi
# Arabian Red Sea", in The Red Sea (Springer 2015) pp. 471-486, doi
# 10.1007/978-3-662-45201-1_27, have Al Wajh at "up to 80%" live cover at 2 to
# 10 m on Porites frameworks: a maximum, and where the old peak came from.
#
# And no bump at a metre. The old curve has 0.42 at 1 m over 0.34 at 2.5 m,
# for a crest scoured at 2.5 m. A lagoon's patch-reef tops are sheltered, its
# island shores at 0.5 to 1.5 m are sand, hardground and rubble with sparse
# seagrass (Chalastani et al., Front. Mar. Sci. 7:168, 2020, doi
# 10.3389/fmars.2020.00168), and the shallowest of Atta's sites, 2.5 m, had the
# least coral (22%, 39% on hard ground). So it rises to a peak at six to eight
# metres and comes down.
#
#   0 m    0.05   intertidal, exposed at low tide; the shores are not coral
#   1 m    0.15   patch-reef tops only                      (Chalastani 2020)
#   2.5 m  0.40   Umm Urumah west, 2.5 m: 39% on hard ground    (Atta 2019)
#   4 m    0.55   the 3.6 to 4.8 m sites: 35 to 57% of transect (Atta 2019)
#   6 m    0.60   the 5.6 to 5.7 m sites: 45 to 75% on hard ground
#                 (Atta 2019); 30 to 70% live cover at 0.5 to 10 m on the
#                 lagoon's eastern reefs                     (Chalastani 2020)
#   8 m    0.60   Sea Moth Grotto, 8.8 m: 40% on hard ground    (Atta 2019)
#   10 m   0.55   above the Saudi mean at about 10 m, 17.5% of transect over
#                 59 reefs (Gonzalez et al., Sci. Rep. 14:24229, 2024, doi
#                 10.1038/s41598-024-74956-7), which is a regional floor
#   14 m   0.42   cover "fell rapidly with depth"     (Bruckner & Dempsey 2015)
#                 and the lagoon is more turbid than an open reef
#   20 m   0.28   patch-reef flanks meeting the sand floor
#   25 m   0.18
#   30 m   0.10   the lagoon floor, about 30 m, mostly sediment (Atta 2019)
#   36 m   0.06   below the floor; only outside the lagoon
#   60 m and on   the old taper to nought at 150 m, kept
#
# Measured from 2.5 to 9 m, at eight sites, before the 2023 and 2024
# bleaching; chosen above and below that. All of it is per-site judgement
# written up in docs/plan/rsg-cameras/science/reef.md, section 7.
LAGOON_DEPTH_M = (0.0, 1.0, 2.5, 4.0, 6.0, 8.0, 10.0, 14.0, 20.0, 25.0, 30.0,
                  36.0, 60.0, 100.0, 150.0)
LAGOON_COVER = (0.05, 0.15, 0.40, 0.55, 0.60, 0.60, 0.55, 0.42, 0.28, 0.18,
                0.10, 0.06, 0.02, 0.005, 0.0)

# The most a stand may carry once the patchiness has lifted it.
#
# The patchiness multiplies the ceiling by up to about twice, so at 0.94 a
# reef's better stands were all pinned at near-total cover, which no lagoon
# transect shows. In the lagoon the best measured site was Tane's Delight at
# 82% of its hard ground (Atta 2019, Table 5), so a stand can be as good as
# that and no better. Elsewhere it stays where it was.
STAND_TOP = 0.94
LAGOON_STAND_TOP = 0.82

# How much of open sand is rock anyway.
#
# Not nought, because a sand flat does carry the odd head — a lump of rubble
# with something growing on it, a lone boulder. But small, and it was 0.02,
# which is not small enough: multiplied by a cover ceiling of 0.8 in the
# shallows and lifted by the patchiness, dead flat sand came out over the two
# per cent at which ground starts being counted as reef, and a fifth of a
# featureless plain was reef habitat again by a different route.
#
# Five in a thousand puts the most a sand flat can carry at about four parts
# in a thousand, which is a colony every couple of hundred square metres.
SAND_IS_STILL = 0.005

# Above this the water is shallow enough that the surf keeps the rock bare
# whatever its shape. Four metres, which is where the cover curve above peaks
# and starts coming down again for the same reason.
SCOURED_ABOVE_M = 4.0

# And the cover below which ground is not reef at all: sand with the odd head
# on it rather than a reef somebody would run a transect over.
#
# It lives here rather than in `reef`, which is the module that imports this
# one — the first attempt had it the other way about and the two imported each
# other, which worked or did not depending on which was loaded first. A
# threshold written twice is how there came to be two definitions of cover,
# and a threshold written once in a cycle is no better.
COVER_FLOOR = 0.02

# What grows there, by depth. The shallow end is built to survive being hit:
# encrusting sheets, low boulders, rubble. The middle is the postcard — tables
# and thickets. The deep end flattens out into plates and fans, which is what
# catching a tenth of the light does to a colony's shape.
#
# Each band is (deepest metre, weights by kind, the biggest a colony gets).
# Which reef. The shapes are the same everywhere; the mix is not.
#
# The bands below were read off Caribbean and Red Sea fore-reef surveys
# together, and used for every place on the platform. That is wrong in a way
# that shows: they are heavy in *fans* at depth, and a gorgonian sea fan is a
# Caribbean signature. The Red Sea has very few of them. What it has instead
# is Acropora tables on the slope and soft corals — Xenia, Sarcophyton,
# Dendronephthya — which are a different shape and a different colour.
#
# Al Fahal is the reef that made this worth fixing: sixty-seven of the
# sixty-eight dives on this platform happen there, and it was being drawn as
# a Caribbean reef.
ASSEMBLAGES = {}

BANDS = (
    (2.0, {"encrusting": 0.28, "rubble": 0.24, "massive": 0.20,
           "branching": 0.09, "finger": 0.09, "plume": 0.06,
           "sponge": 0.04}, 0.55),
    (4.5, {"massive": 0.17, "plume": 0.16, "branching": 0.15, "finger": 0.12,
           "encrusting": 0.10, "fan": 0.09, "rubble": 0.08, "sponge": 0.07,
           "brain": 0.06}, 1.70),
    (10.0, {"plume": 0.20, "fan": 0.16, "massive": 0.15, "branching": 0.11,
            "finger": 0.09, "sponge": 0.08, "brain": 0.07, "table": 0.06,
            "encrusting": 0.05, "rubble": 0.03}, 2.20),
    (18.0, {"fan": 0.20, "plume": 0.17, "massive": 0.13, "sponge": 0.10,
            "table": 0.10, "brain": 0.08, "branching": 0.07, "finger": 0.06,
            "encrusting": 0.06, "rubble": 0.03}, 2.20),
    (26.0, {"fan": 0.20, "table": 0.16, "sponge": 0.14, "plume": 0.13,
            "massive": 0.12, "encrusting": 0.10, "brain": 0.08,
            "branching": 0.07}, 2.00),
    (999.0, {"table": 0.24, "fan": 0.18, "sponge": 0.18, "encrusting": 0.16,
             "plume": 0.10, "massive": 0.08, "brain": 0.06}, 1.70),
)


# The Caribbean mix is the one above, named so a place can ask for it.
ASSEMBLAGES["caribbean"] = BANDS

# And the Red Sea, off what somebody counted on this reef.
#
# Al Fahal is a midshelf reef in the Thuwal group, surveyed by line intercept
# on ten-metre transects at two and ten metres — Khalil, Bouwmeester and
# Berumen, "Spatial variation in coral reef fish and benthic communities in
# the central Saudi Arabian Red Sea", PeerJ 5:e3410, 2017, doi
# 10.7717/peerj.3410, which surveyed nine reefs off Thuwal and found mean
# coral cover from 8.35% (±3.3) on the inshore Abu Shosha to 30.70% (±3.7) on
# the midshelf Al-Taweel. Al Fahal is one of the three midshelf reefs and had
# the most hard coral genera of any of the nine, at twenty-three.
#
# The author list here read "Roberts et al." for a fortnight. It was wrong:
# nobody of that name is on the paper. The title and the DOI were right, which
# is how it survived — a citation that resolves is not a citation that is
# correct, and this one was checked only when somebody went to the paper for a
# different number entirely.
#
# Transects in August 2024 put Porites, Pocillopora and Acropora at 63.8% of
# *coral cover* between them — Porites 34.6, Pocillopora 22.8, Acropora 6.4.
# Those are shares of the coral, not of the benthos.
#
# Turning genera into the shapes this platform draws:
#
#   Porites       massive. The great smooth boulders, and the single most
#                 abundant thing on the reef.
#   Pocillopora   branching, small and bushy rather than staghorn thickets.
#   Acropora      table on the slope, branching in the shallows. Tables are
#                 the shape a Red Sea fore reef is known for and the shape the
#                 Caribbean does not have at all.
#   the rest      Stylophora branching, Millepora and Montipora encrusting and
#                 plating, Favia and Platygyra brain, and soft corals which
#                 this palette draws as plumes.
#
# So: massive and branching carry the reef, tables appear on the slope and
# peak at ten to twenty metres, and fans nearly disappear.
ASSEMBLAGES["red-sea"] = (
    # The flat and the crest, scoured. Nothing delicate survives here.
    (2.0, {"encrusting": 0.26, "rubble": 0.22, "massive": 0.24,
           "branching": 0.16, "finger": 0.06, "plume": 0.04,
           "sponge": 0.02}, 0.55),
    # Upper fore reef: Porites boulders and Pocillopora, tables beginning.
    (4.5, {"massive": 0.28, "branching": 0.22, "encrusting": 0.12,
           "table": 0.10, "finger": 0.09, "plume": 0.08, "brain": 0.06,
           "rubble": 0.03, "sponge": 0.02}, 1.70),
    # The slope, which is the postcard: tables over boulders.
    (10.0, {"massive": 0.26, "table": 0.20, "branching": 0.16,
            "plume": 0.11, "encrusting": 0.09, "brain": 0.08,
            "finger": 0.05, "sponge": 0.04, "fan": 0.01}, 2.30),
    (18.0, {"table": 0.24, "massive": 0.21, "plume": 0.14,
            "encrusting": 0.12, "brain": 0.10, "branching": 0.08,
            "sponge": 0.07, "fan": 0.02, "rubble": 0.02}, 2.30),
    # Deeper, where light is a tenth and a colony spreads to catch it.
    (26.0, {"encrusting": 0.24, "table": 0.20, "massive": 0.16,
            "sponge": 0.14, "plume": 0.13, "brain": 0.08,
            "fan": 0.03, "branching": 0.02}, 2.00),
    (999.0, {"encrusting": 0.30, "sponge": 0.22, "table": 0.18,
             "massive": 0.14, "plume": 0.10, "fan": 0.04,
             "brain": 0.02}, 1.70),
)


# And Hawaii, which is the odd one of the three.
#
# Kāne'ohe Bay is two species and a third: *Porites compressa*, finger coral,
# which builds the bay's patch reefs; *Montipora capitata*, rice coral,
# encrusting and plating and sometimes branching; and *Porites lobata*, the
# lobe coral, massive. The two-thousand-fourteen baseline for the bay's
# mitigation bank put cover between 37.9 and 88.0 per cent across its reefs,
# which is high — these are not degraded reefs.
#
# What matters for a picture is the two shapes that are *missing*. The main
# Hawaiian islands have essentially no Acropora, so there are **no tables** —
# the shape the Red Sea slope is known for does not occur here at all. And
# there are no shallow gorgonian sea fans. An archipelago four thousand
# kilometres from anywhere has a short species list, and a reef drawn from a
# general idea of a reef gets it wrong in exactly the way a diver would
# notice first.
ASSEMBLAGES["hawaii"] = (
    # The reef flat and the tops of the patch reefs.
    (2.0, {"finger": 0.30, "encrusting": 0.24, "massive": 0.18,
           "rubble": 0.16, "branching": 0.08, "sponge": 0.04}, 0.55),
    # The sides of the patch reefs, which is where the finger coral is.
    (4.5, {"finger": 0.34, "encrusting": 0.22, "massive": 0.18,
           "branching": 0.12, "rubble": 0.06, "brain": 0.04,
           "sponge": 0.04}, 1.50),
    (10.0, {"finger": 0.28, "encrusting": 0.26, "massive": 0.20,
            "branching": 0.10, "sponge": 0.07, "brain": 0.05,
            "plume": 0.04}, 1.80),
    # The lagoon floor and below, where it goes to plates and sand.
    (18.0, {"encrusting": 0.32, "massive": 0.20, "finger": 0.16,
            "sponge": 0.14, "branching": 0.08, "plume": 0.06,
            "brain": 0.04}, 1.70),
    (26.0, {"encrusting": 0.36, "sponge": 0.22, "massive": 0.16,
            "plume": 0.12, "finger": 0.08, "brain": 0.06}, 1.50),
    (999.0, {"encrusting": 0.40, "sponge": 0.28, "massive": 0.14,
             "plume": 0.12, "brain": 0.06}, 1.30),
)


# And a Red Sea lagoon, which is not Al Fahal.
#
# The `red-sea` mix is Al Fahal's, where Pocillopora is 22.8% of the coral. In
# the Al Wajh lagoon it is under one per cent. Atta 2019's Table 5 (the
# lagoon transects the cover curve above is read from) gives the genera as
# shares of hard-coral cover: Porites 34%, Acropora 21%, Merulinidae 16%,
# Stylophora 14%, Montipora 9%, Agariciidae 2%, Galaxea 2%, Millepora 1%,
# Pocillopora 0.8% — four families are 95% of it. Soft coral is 5.0% of the
# benthos against 39.5% hard, so about a ninth of coral and soft coral
# together, and sponge 3.3%. Riegl, Bruckner, Rowlands, Purkis and Renaud
# (PLoS ONE 7(5):e38396, 2012, doi 10.1371/journal.pone.0038396) have Porites
# dominating lagoons and sheltered sides above twelve metres, and no fans.
#
# Into the shapes this platform draws, as shares of the hard coral at 2 to 10 m:
#
#   massive     0.30 of 0.87 = 34%   Porites
#   branching   0.22         = 25%   Stylophora 14, branching Acropora about
#                                    10, Pocillopora under 1 — the palette
#                                    draws all three as one shape
#   brain       0.15         = 17%   Merulinidae 16 and Galaxea
#   table       0.10         = 11%   the rest of the Acropora
#   encrusting  0.10         = 11%   Montipora 9, Agariciidae 2, Millepora 1
#
# with plume 0.08 for the soft corals and sponge 0.05. That mix is derived; the
# bands above and below it are chosen. Shallower is the scoured top of a patch
# reef, with Porites microatolls. Deeper follows the Gulf of Aqaba's colonies,
# 48% massive and 13% branching at 30 m and plates and crusts by 60 m (Kramer,
# Tamir, Eyal and Loya, Front. Mar. Sci. 7:615, 2020, doi
# 10.3389/fmars.2020.00615), which counts colonies rather than cover.
ASSEMBLAGES["red-sea-lagoon"] = (
    (2.0, {"massive": 0.30, "encrusting": 0.20, "rubble": 0.18,
           "branching": 0.14, "brain": 0.08, "plume": 0.06,
           "sponge": 0.04}, 0.55),
    # Patch-reef sides, and the band a lagoon's Atlas zones draw from.
    (4.5, {"massive": 0.30, "branching": 0.22, "brain": 0.15, "table": 0.10,
           "encrusting": 0.10, "plume": 0.08, "sponge": 0.05}, 1.70),
    # Porites frameworks, one to four metre colonies (Bruckner & Dempsey 2015).
    (10.0, {"massive": 0.30, "branching": 0.22, "brain": 0.15, "table": 0.10,
            "encrusting": 0.10, "plume": 0.08, "sponge": 0.05}, 2.30),
    (18.0, {"massive": 0.32, "encrusting": 0.16, "brain": 0.14,
            "branching": 0.10, "table": 0.10, "plume": 0.10,
            "sponge": 0.08}, 2.00),
    (26.0, {"massive": 0.30, "encrusting": 0.22, "sponge": 0.14,
            "plume": 0.12, "brain": 0.10, "branching": 0.06,
            "table": 0.06}, 1.80),
    (999.0, {"encrusting": 0.34, "sponge": 0.22, "massive": 0.18,
             "plume": 0.12, "table": 0.08, "brain": 0.06}, 1.50),
)

# The colony library a reef plants from, where it is not its own name: a
# lagoon in the Red Sea plants Red Sea colonies.
LIBRARY_OF = {"red-sea-lagoon": "red-sea"}


# And the deep, which is not a reef and must not be drawn as one.
#
# Five hundred metres down there is no light, so there is no zooxanthellate
# coral — nothing that builds a reef builds anything here. What is down there
# feeds on what falls: black corals standing in the current as whips and
# fans, sponges, and a sediment plain between them that is mostly empty.
#
# The Red Sea deep is among the least explored in the world. The Red Sea
# Decade Expedition's ROV surveys ran from thirty-eight metres to one
# thousand seven hundred and eighty-three, and found a hundred and forty-three
# taxa in fifty-three families — including black corals, which are the
# standing shapes at this depth.
#
# Two things about this mix. It has no depth structure worth the name, because
# nothing here is set by light: the bands are flat and the only reason there
# is more than one is that the palette wants them. And it is *sparse* — how
# sparse is set by the colony count a place is built with, not here, and for
# Thuwal Deep that is a few hundred a square kilometre against a reef's
# hundreds of thousands.
#
# And a holothurian, which is the fourth thing and not a coral at all. On a
# bathyal seabed it is the most conspicuous animal there is — in a great many
# deep-sea photographs it is the only thing in frame that is obviously alive —
# and it is what ploughs the trails `tools/sediment.py` puts in the mud. Until
# it was added the ground had the traces and nothing that could have made them.
#
# Placed by the same cover map as everything else, which is a known
# limitation: that map favours hard ground, and most holothurians are out on
# the open mud between. Fixing it means a second placement channel for the
# things that want soft ground, which this does not have yet.
ASSEMBLAGES["deep"] = (
    (2.0, {"sponge": 0.40, "encrusting": 0.31, "plume": 0.20,
           "holothurian": 0.09}, 0.80),
    (4.5, {"sponge": 0.39, "encrusting": 0.28, "plume": 0.21,
           "holothurian": 0.12}, 1.00),
    (10.0, {"sponge": 0.36, "plume": 0.26, "encrusting": 0.24,
            "holothurian": 0.14}, 1.20),
    (18.0, {"plume": 0.31, "sponge": 0.31, "encrusting": 0.24,
            "holothurian": 0.14}, 1.40),
    (26.0, {"plume": 0.32, "sponge": 0.31, "encrusting": 0.22,
            "holothurian": 0.15}, 1.60),
    # Everything Thuwal Deep actually is falls in this band: whips standing in
    # the current, sponges, crusts on whatever rock the sediment has not
    # buried, and sea cucumbers grazing across the mud between them.
    (999.0, {"plume": 0.34, "sponge": 0.31, "encrusting": 0.20,
             "holothurian": 0.15}, 1.80),
)


# What a kind cannot exceed whatever band it lands in, in metres of its
# longest dimension.
#
# A band's cap is a cap on *height*, which is the right cap for a table and a
# whip and no cap at all on a sea cucumber: a holothurian stands eight
# centimetres and lies half a metre, so a height cap of 1.8 m would let one
# grow to five times life size on the mud.
#
# Only for things whose size is set by the animal rather than by the light and
# the water. Psychropotes, the largest thing regularly filmed at these depths,
# is about forty centimetres of body; most bathyal species are five to
# twenty-five. Chosen at the top of that, so the biggest one drawn is a big
# one rather than an impossible one.
NO_BIGGER_THAN_M = {"holothurian": 0.45}


# How much coral each kind of ground the Allen Coral Atlas maps carries, the
# same for every place.
#
# The Atlas says what the bottom is made of at ten metres, which is the one
# thing the inference below (slope and relief of the seabed) can only guess at.
# So where the Atlas has mapped a square, its class sets the density, and the
# depth only shapes it: the share of `COVER`'s peak the light and the waves
# allow there.
#
# Where it has not mapped, which is water deeper than the satellite sees, the
# ground is thin unless it slopes like a reef edge. The inference used to
# stand there, and it calls level ground hard: the deep west half of Al
# Fahal, a plain at twenty to thirty-eight metres, was covered edge to edge.
# A reef's deep slope is steep and carries coral; a deep plain is sediment.
# So only the slope counts there, with the light's ceiling and the same
# clearings.
#
# These are chosen, not measured, and the place's record says so. The
# reasoning: "Coral/Algae" is ground where living cover dominates, and what is
# planted here stands for all of it (hard coral, soft coral, sponges); the
# Thuwal reefs' line transects found 8 to 31% hard coral alone (Khalil,
# Bouwmeester and Berumen 2017), so standing life at its densest is put a
# little under half. Rock is pavement with heads scattered on it; rubble
# carries the odd colony that took on a stable piece; sand, mats and seagrass
# carry almost none.
ATLAS_DENSITY = {
    "Coral/Algae": 0.45,
    "Rock": 0.18,
    "Rubble": 0.06,
    "Seagrass": 0.01,
    "Microalgal Mats": SAND_IS_STILL,
    "Sand": SAND_IS_STILL,
}

# And in a Red Sea lagoon, less.
#
# "Coral/Algae" is hard ground carrying more than one per cent coral *or*
# algae (Lyons et al., "New global area estimates for coral reefs from
# high-resolution mapping", Cell Rep. Sustain. 1:100015, 2024, doi
# 10.1016/j.crsus.2024.100015) — the satellite cannot tell the two apart, so a
# Coral/Algae square can be mostly turf. Atta 2019's 39.5% transect mean is
# close to 0.45, but those transects were laid on reef; a Coral/Algae polygon
# in the lagoon also takes in algal hardground (54 km² of it in RSG's habitat
# map) and "sparse coral assemblage", which is twice the area of the dense
# (171 against 84 km², Chalastani 2020). Rock is bare hard ground, so a tenth.
# Chosen, from docs/plan/rsg-cameras/science/reef.md section 5.
LAGOON_ATLAS_DENSITY = {**ATLAS_DENSITY, "Coral/Algae": 0.35, "Rock": 0.10}


# Which reef keeps which cover rules: the curve by depth, the Atlas's density
# by class, and the most a stand may reach. A reef not named here keeps the
# fore-reef rules every place was built with.
COVER_RULES = {
    None: {"depthM": DEPTH_M, "cover": COVER, "atlasDensity": ATLAS_DENSITY,
           "standTop": STAND_TOP},
    "red-sea-lagoon": {"depthM": LAGOON_DEPTH_M, "cover": LAGOON_COVER,
                       "atlasDensity": LAGOON_ATLAS_DENSITY,
                       "standTop": LAGOON_STAND_TOP},
}


def cover_rules(assemblage: str | None = None) -> dict:
    """The cover rules for a named reef, or the fore-reef ones."""
    return COVER_RULES.get(None if assemblage is None else str(assemblage).lower(),
                           COVER_RULES[None])

# Which part of the reef picks the mix, where the Atlas says which part this is.
#
# The bands below each assemblage are by depth, and depth alone puts a reef
# flat at two metres and a lagoon floor at two metres in the same band. They
# are not the same place: the flat is scoured, the lagoon is sheltered and
# grows patch reefs. So a zone names the band of its own assemblage to draw
# from (0 the scoured top, 1 the upper fore reef, 2 the slope), or None to
# keep drawing by depth, which is what a slope is.
ATLAS_ZONE_BAND = {
    "Reef Crest": 0,
    "Outer Reef Flat": 0,
    "Inner Reef Flat": 0,
    "Terrestrial Reef Flat": 0,
    "Shallow Lagoon": 1,
    "Deep Lagoon": 1,
    "Back Reef Slope": 1,
    "Plateau": 2,
    "Sheltered Reef Slope": None,
    "Reef Slope": None,
    "Patch Reefs": 1,
}


# How much of the ground is the reef's dead framework, by what the Atlas says
# it is: rugged rock and rubble under the living colonies and between them.
# Chosen, not measured. Sand and seagrass have none.
FRAMEWORK_SHARE = {
    "Coral/Algae": 0.55,
    "Rock": 0.6,
    "Rubble": 0.3,
    "Microalgal Mats": 0.05,
}


def framework_share(ground: dict, benthic, want) -> np.ndarray:
    """The share of each cell that is reef framework: by the Atlas class where
    it mapped, and elsewhere as far as coral grows there (a reef edge the
    Atlas missed has its rock too)."""
    from_coral = np.clip(np.asarray(want) * 1.2, 0.0, 0.6)
    if benthic is None:
        return from_coral * np.clip(ground["hard"], 0.0, 1.0)
    benthic = np.asarray(benthic)
    share = np.array([FRAMEWORK_SHARE.get(str(b), 0.0) if b else np.nan
                      for b in benthic.ravel()]).reshape(benthic.shape)
    return np.where(np.isfinite(share), share, from_coral)


def atlas_cover(ground: dict, benthic, rng, patchiness: float = 1.0):
    """`cover`, with the Atlas's class setting the density wherever it mapped.

    `benthic` is the Atlas class name of every cell ('' where it mapped
    nothing). Returns the cover wanted, and which cells the Atlas decided;
    the rest carry coral only as far as they slope like a reef edge."""
    benthic = np.asarray(benthic)
    rules = ground.get("rules", COVER_RULES[None])
    density = np.array([rules["atlasDensity"].get(str(b), np.nan) if b else np.nan
                        for b in benthic.ravel()]).reshape(benthic.shape)
    mapped = np.isfinite(density)
    # One field of clearings for both, so an Atlas patch is a set of stands
    # and clearings like any other ground, and the seam where the Atlas stops
    # mapping does not change the pattern.
    patch = _patch(ground, rng, patchiness)
    # Nothing below three degrees, all of it by twelve: a reef's drop-off is
    # steeper than ten, and `rough`'s own ramp (full at six) still gave Al
    # Fahal's deep plain, level to a degree, a fifth of the coral a slope gets
    # and so more colonies a square kilometre than the mapped reef.
    edge = np.clip((ground["slope"] - 3.0) / 9.0, SAND_IS_STILL, 1.0)
    top = rules["standTop"]
    unmapped = np.clip(ground["ceiling"] * edge * ground["standing"] * patch, 0.0, top)
    light = ground["ceiling"] / max(rules["cover"])
    from_atlas = np.clip(np.nan_to_num(density) * light * ground["standing"] * patch, 0.0, top)
    return np.where(mapped, from_atlas, unmapped), mapped


def zone_bands(geomorphic) -> np.ndarray:
    """The band each cell's Atlas zone draws from, -1 where it draws by depth."""
    g = np.asarray(geomorphic)
    out = np.full(g.shape, -1, dtype=int)
    for name, band in ATLAS_ZONE_BAND.items():
        if band is not None:
            out[g == name] = band
    return out


def bands_for(assemblage: str | None):
    """The mix for a named reef, or the one this platform started with."""
    if assemblage is None:
        return BANDS
    try:
        return ASSEMBLAGES[str(assemblage).lower()]
    except KeyError:
        raise KeyError(
            f"no assemblage called {assemblage!r}; "
            f"there is {', '.join(sorted(ASSEMBLAGES))}") from None


def _blur(field, metres: float, step: float):
    """Smoothed over about that many metres.

    Counted in metres rather than in passes. Repeating a four-neighbour average
    k times spreads it over roughly the square root of k samples, not k — so
    "twenty metres" asked for as twenty passes reaches about six, and a
    high-pass built on it sees almost nothing. Which is what happened: the term
    meant to tell a spur from a groove came out at one half everywhere.
    """
    passes = int(round(2.0 * (metres / max(step, 1e-6)) ** 2))
    passes = max(1, min(passes, 400))
    for _ in range(passes):
        field = 0.25 * (np.roll(field, 1, 0) + np.roll(field, -1, 0)
                        + np.roll(field, 1, 1) + np.roll(field, -1, 1))
    return field


def describe(height, across: float, picture=None, known=None,
             assemblage: str | None = None) -> dict:
    """Read a seabed and say what kind of ground each square metre of it is.

    `picture` is the place photographed from above, when there is one, as rows
    of RGB. Where it exists it is believed over the inference: whether ground
    is rock or sand is a thing a picture of it shows directly, and working it
    out from the slope instead is guessing at something already observed. Sand
    is the brightest thing on a reef from above — it reflects where coral and
    rock absorb — so the darker half of a lit seabed is the living half.
    """
    depth = -np.asarray(height, dtype="float64")
    rows, columns = depth.shape
    step = across / max(1, columns - 1)

    dy, dx = np.gradient(depth, across / max(1, rows - 1), step)
    slope = np.degrees(np.arctan(np.hypot(dx, dy)))

    # How high this ground stands above what is around it, over about forty
    # metres. Positive is a spur, a head, a ridge — somewhere the current runs
    # over and the sand does not settle. Negative is a groove or a hollow, which
    # is where the sand goes.
    stands = -(_blur(depth, 2.5, step) - _blur(depth, 22.0, step))

    # Rock or sand.
    #
    # Rock has texture and sand does not. That is the whole discriminator
    # available in a bathymetry, and it is the one used: ground that is rough
    # at the grid's own scale, or that stands proud of what is around it, is
    # swept and stays hard; ground that is smooth and level is sand.
    #
    # This line used to read `0.88 + stands / 1.5`, on the argument — written
    # in the comment above it — that "flat ground is pavement, not half sand".
    # That is true standing *on a reef*, and these are not reefs, they are
    # kilometre boxes drawn around reefs. With an 0.88 pedestal under it,
    # `hard` averaged 0.85 across every site and fell below 0.2 on less than
    # one per cent of Al Fahal, so `zonation.cover` called 94 to 98 per cent of
    # every site reef habitat. Nothing downstream could then deliver the cover
    # its own map asked for: Al Fahal needed eleven million colonies for a
    # ceiling of four hundred thousand and came out twenty-eight times short,
    # and because cover was being measured inside the stands the colonies do
    # land in, it measured as though it had worked.
    #
    # Al Fahal is the case that makes it plain. A quarter of that site is
    # perfectly level at exactly 21.6 m, which is not seabed — it is where
    # Sentinel-2 stopped being able to see, and everything past it was clipped
    # to the limit. Under the old line that plateau was 88% hard and carried
    # about 44% coral. It is the flattest ground on the site and now it is
    # sand, which is the least wrong thing to call a number a sensor could not
    # read.
    #
    # **What this cannot do.** At six metres a sample a real coral pavement is
    # smoothed as flat as sand, so a coarse site with no habitat map will
    # under-call its hard ground. That is the safe direction — it under-claims
    # reef rather than inventing it — and the answer is a habitat map rather
    # than a cleverer inference, which is what B3 says Al Fahal needs.
    rough = np.clip(slope / 6.0, 0.0, 1.0)
    proud = np.clip(stands / 0.8, 0.0, 1.0)
    # And the shallowest water is scoured whatever the shape is: a reef crest
    # in the surf holds no sediment. This came from `make-site`, which had a
    # second hardness of its own — see the note on `describe` — and it is the
    # one thing that model knew and this one did not.
    # Added rather than floored, which is how `make-site` had it and is the
    # weaker and truer claim. As a floor at 0.55 this said every shallow thing
    # is rock, and shallow flat ground is a reef flat *or* a lagoon floor —
    # both exist and nothing here can tell them apart. Red Sea, which is a
    # composed site with most of its ground above four metres, went to 99% reef
    # habitat on that one line: the fix for sand being unable to be sand,
    # undone in the shallows.
    crest = np.clip((SCOURED_ABOVE_M - depth) / 3.0, 0.0, 1.0)
    hard = np.clip(np.maximum(rough, proud) + 0.35 * crest,
                   SAND_IS_STILL, 1.0)

    # A place that knows what it is made of says so, and is believed over any
    # of the above.
    #
    # Called `known` and not `hard`, which is what it was called first: the
    # local `hard` is computed a dozen lines above this, so a parameter of the
    # same name was overwritten before it was ever read and the place's own
    # map was silently ignored. The test caught it; a render would not have. A survey's habitat polygons are one such; a composed reef
    # is another — `fringing.build` lays its parts down by name and hands back
    # which of them are rock, and inferring it instead read that reef's sand
    # terrace as reef and called the site 98.5% habitat.
    if known is not None:
        given = np.asarray(known, dtype="float64")
        if given.shape != depth.shape:
            at = (np.linspace(0, given.shape[0] - 1, depth.shape[0]).astype(int)[:, None],
                  np.linspace(0, given.shape[1] - 1, depth.shape[1]).astype(int)[None, :])
            given = given[at]
        hard = np.clip(given, SAND_IS_STILL, 1.0)
    elif picture is not None:
        seen = _hard_from_picture(picture, depth.shape)
        if seen is not None:
            # Two thirds the picture, one third the shape. Not all of the
            # picture, because at ten metres a pixel a patch of coral smaller
            # than a tennis court averages away into the sand around it, and
            # the shape still knows that ground standing proud is swept.
            hard = np.clip(0.67 * seen + 0.33 * hard, 0.02, 1.0)

    # Which reef this is decides the curve: a lagoon has its own.
    rules = cover_rules(assemblage)
    ceiling = np.interp(depth, rules["depthM"], rules["cover"])

    # A wall sheds everything that lands on it.
    standing = np.clip(1.0 - (slope - 45.0) / 25.0, 0.12, 1.0)

    return {"depth": depth, "slope": slope, "stands": stands,
            "hard": hard, "ceiling": ceiling, "standing": standing,
            "step": step, "rules": rules}


def _hard_from_picture(picture, shape):
    """How much of each cell is not sand, from the light coming off it."""
    picture = np.asarray(picture, dtype="float64")
    if picture.ndim == 3 and picture.shape[0] == 3:
        picture = np.transpose(picture, (1, 2, 0))
    if picture.ndim != 3 or picture.shape[2] < 3:
        return None
    if picture.shape[:2] != tuple(shape):
        rows = (np.arange(shape[0]) * picture.shape[0] // shape[0]).clip(0, picture.shape[0] - 1)
        cols = (np.arange(shape[1]) * picture.shape[1] // shape[1]).clip(0, picture.shape[1] - 1)
        picture = picture[np.ix_(rows, cols)]
    brightness = picture[..., :3].mean(axis=2)
    lit = brightness > 1.0                    # anything the sun reached at all
    if lit.sum() < 50:
        return None
    # Stretched against this reef's own sand rather than an absolute: how
    # bright a seabed photographs depends on the water over it, and a threshold
    # that works at Looe Key is wrong at twenty metres in the Red Sea.
    sand, dark = np.percentile(brightness[lit], 85), np.percentile(brightness[lit], 15)
    if sand - dark < 1e-6:
        return None
    return np.clip((sand - brightness) / (sand - dark), 0.0, 1.0)


# What the bottom between the colonies is made of, and what each of those
# actually looks like at arm's length, white balanced. Not the coral: the
# colonies are their own geometry with their own materials, so this is the
# substrate they sit on — which is the part that was coming out black.
#
# Carbonate sand is very pale and slightly warm; rubble is a tan of broken
# skeleton; pavement is rock under turf and algae, which is the darkest and the
# only one with much green in it.
SUBSTRATE = {
    "sand":     (226, 214, 188),
    "rubble":   (176, 162, 138),
    "pavement": (126, 122, 100),
}


def substrate_colour(height, across: float, picture=None):
    """The seabed's own colour, from what the ground is rather than from a
    photograph of it.

    A satellite picture of a reef is not an albedo map: the light in it has
    been down through fifteen metres of water and back, and a renderer that
    treats it as the bottom's own colour attenuates it a second time — the
    ground goes black under coral that is lit, which is exactly what the first
    reef dive looked like.

    Taking the water back out is possible and is not enough. Red is gone in
    four metres, so over a reef in fifteen the red band holds no bottom signal
    at all and there is nothing there to recover. What the surviving bands do
    say, clearly, is *where* things are: sand is the brightest thing on a reef
    from above and pavement the darkest.

    So the picture classifies and the class carries the colour. Brightness
    inside a class still modulates it, because a reef is not three flat
    colours and the picture knows about the metre-scale variation even where
    it cannot say what colour it is.
    """
    ground = describe(height, across, picture=picture)
    hard = ground["hard"]
    rows, columns = hard.shape

    # Three ways to be bottom, as weights that sum to one everywhere. Sand
    # where nothing is hard, pavement where everything is, rubble between —
    # which is what rubble actually is.
    sand = np.clip(1.0 - hard * 1.6, 0.0, 1.0)
    pavement = np.clip((hard - 0.45) / 0.4, 0.0, 1.0)
    rubble = np.clip(1.0 - sand - pavement, 0.0, 1.0)
    total = np.maximum(1e-6, sand + rubble + pavement)

    colour = np.zeros((rows, columns, 3), dtype="float64")
    for weight, kind in ((sand, "sand"), (rubble, "rubble"), (pavement, "pavement")):
        for band in range(3):
            colour[..., band] += (weight / total) * SUBSTRATE[kind][band]

    if picture is not None:
        seen = _hard_from_picture(picture, hard.shape)
        if seen is not None:
            # Keep the metre-scale variation the picture does know about,
            # gently: a fifth either way, so a reef has grain without the
            # picture's own cast coming back with it.
            lit = np.asarray(picture, dtype="float64")
            if lit.ndim == 3 and lit.shape[0] == 3:
                lit = np.transpose(lit, (1, 2, 0))
            if lit.shape[:2] != hard.shape:
                r = (np.arange(rows) * lit.shape[0] // rows).clip(0, lit.shape[0]-1)
                c = (np.arange(columns) * lit.shape[1] // columns).clip(0, lit.shape[1]-1)
                lit = lit[np.ix_(r, c)]
            grey = lit[..., :3].mean(axis=2)
            wet = grey > 1.0
            if wet.sum() > 50:
                middle = np.median(grey[wet])
                grain = np.clip(1.0 + 0.2 * (grey - middle) / max(1.0, middle), 0.8, 1.2)
                colour *= grain[..., None]

    return np.clip(colour, 0, 255).astype("uint8")


def cover(ground: dict, rng, patchiness: float = 1.0):
    """How much of each square metre the coral should cover.

    The ceiling the depth allows, times how much of the ground is rock, times
    the patchiness a reef has — coral recruits beside coral, so it comes in
    stands with clearings between them and never as an even lawn.
    """
    wanted = ground["ceiling"] * ground["hard"] * ground["standing"]
    top = ground.get("rules", COVER_RULES[None])["standTop"]
    return np.clip(wanted * _patch(ground, rng, patchiness), 0.0, top)


def _patch(ground: dict, rng, patchiness: float = 1.0):
    """Two scales of clearing: stands of a few metres, and reaches of a hundred
    where a reef is simply better or worse than the reef next to it."""
    rows, columns = ground["depth"].shape
    step = ground["step"]

    def blobs(metres, strength):
        cells = max(2, int(round(rows * step / metres)))
        seed = rng.normal(0, 1, (cells, cells))
        up_r = (np.arange(rows) * cells // rows).clip(0, cells - 1)
        up_c = (np.arange(columns) * cells // columns).clip(0, cells - 1)
        field = _blur(seed[np.ix_(up_r, up_c)], metres / 3.0, step)
        return field / (field.std() or 1.0) * strength

    return 1.0 + patchiness * (blobs(24.0, 0.34) + blobs(110.0, 0.26))


# How much of a site may be reef habitat before the inference is not to be
# believed.
#
# A reef is a structure and a site is a box drawn around it, so most of a box
# is the sand, rubble and open water the reef sits in. When this said 94 to 98
# per cent for all three grown places nobody noticed, because nothing was
# looking: the number was only ever used as a denominator inside the builder
# and it made every reef quietly unbuildable at the cover it asked for.
#
# Two thirds is deliberately loose. It is not a claim about what fraction of a
# reef site is reef — that varies enormously, and a bay full of patch reefs
# really can be most of its box. It is the point past which a *derived*
# habitat has stopped discriminating and is just saying yes everywhere.
TOO_MUCH_OF_A_SITE = 0.66


def is_it_all_reef(want, surveyed: bool = False) -> dict:
    """Whether a derived habitat has stopped telling reef from sand.

    Said rather than raised, because a site legitimately can be mostly reef
    and this cannot tell the difference between that and a broken inference.
    What it can do is refuse to be silent about it.
    """
    share = float((want > COVER_FLOOR).mean())
    return {
        "habitatShareOfSite": round(share, 4),
        "believable": bool(surveyed or share <= TOO_MUCH_OF_A_SITE),
        "why": (("the place says what it is made of — a survey's habitat "
                 "polygons, or a composed reef's own parts — rather than this "
                 "working it out from the shape. %.0f%% of the site is reef "
                 "habitat and that is a fact about the place, not an "
                 "inference that failed to discriminate." % (100 * share))
                if surveyed else
                "derived from the shape of the seabed" if share <= TOO_MUCH_OF_A_SITE
                else ("derived, and it calls %.0f%% of this site reef habitat. "
                      "A reef is a structure and a site is a box drawn around "
                      "it; an inference that says yes to two thirds of a box "
                      "has stopped discriminating. This place needs a habitat "
                      "map." % (100 * share))),
    }


def community(depths, rng, bands=None, zone_band=None):
    """Which kind of coral each colony is, and how big it may get.

    Sampled per colony from the band it landed in, rather than from one mix for
    the whole site. One mix is how a reef ends up with staghorn thickets on the
    crest where the waves break them and boulder heads at thirty metres where
    there is no light to build them with.
    """
    bands = BANDS if bands is None else bands
    # Every kind in the palette, not only the ones this assemblage uses, so a
    # reef's prototypes line up with its weights whichever mix it was grown
    # from.
    kinds = sorted({kind for mix in ASSEMBLAGES.values()
                    for _, weights, _ in mix for kind in weights})
    index = {kind: i for i, kind in enumerate(kinds)}

    edges = np.array([deepest for deepest, _, _ in bands])
    band = np.searchsorted(edges, np.asarray(depths), side="left")
    band = np.clip(band, 0, len(bands) - 1)
    # Where the Atlas says which part of the reef this is, that part's band.
    if zone_band is not None:
        zone_band = np.asarray(zone_band)
        band = np.where(zone_band >= 0, np.clip(zone_band, 0, len(bands) - 1), band)

    table = np.zeros((len(bands), len(kinds)))
    caps = np.zeros(len(bands))
    for b, (_, weights, cap) in enumerate(bands):
        for kind, weight in weights.items():
            table[b, index[kind]] = weight
        table[b] /= table[b].sum()
        caps[b] = cap

    # One draw each, against the cumulative weights of its own band.
    running = np.cumsum(table, axis=1)
    picked = (running[band] < rng.random(len(band))[:, None]).sum(axis=1)
    return kinds, np.clip(picked, 0, len(kinds) - 1), caps[band]


def best_ground(ground: dict, cover, across: float,
                between=(8.0, 18.0), off_bottom: float = 3.0):
    """Where on this site a dive should begin.

    The middle of a site is the right answer only when the site is uniform, and
    a reef is the opposite of uniform — its whole point is that the parts are
    different. On real ground the middle can be, and at Looe Key is, three
    metres of surf-scoured reef flat.

    So: the best reef inside the depth band a vehicle actually works in, far
    enough from the edge to fly in any direction, and with room underneath.

    `between` is a reef-diving band and it is the right one for every place on
    this platform that is a reef. It is not right for a place that is not.
    Thuwal Deep runs from five hundred and nineteen metres to six hundred and
    thirty-eight, so no cell on it was ever inside eight to eighteen, this
    returned None, and the site fell back to the start meant for ground with
    nothing growing on it — on a site carrying twenty thousand colonies. Every
    frame it has ever produced was of empty mud, and the record beside them
    said, in so many words, "there is no reef here to begin at".

    A band that contains none of the site is not a band, it is a filter that
    rejected everything. When that happens the site's own middle half of its
    depth range is used instead: a vehicle works where the place is.
    """
    depth = ground["depth"]
    rows, columns = depth.shape
    step = across / max(1, columns - 1)

    inside = (depth >= between[0]) & (depth <= between[1])
    why = "the band a vehicle works a reef in, %g to %g m" % between
    if not inside.any():
        low, high = (float(np.percentile(depth, 25)),
                     float(np.percentile(depth, 75)))
        inside = (depth >= low) & (depth <= high)
        why = ("the middle half of this site's own depths, %.0f to %.0f m: "
               "nothing here is between %g and %g, which is the band a reef "
               "is dived in and not a band this place has"
               % (low, high, between[0], between[1]))
    good = np.where(inside, cover, 0.0)
    # Not against the edge: a start point ten metres from the boundary is a
    # start point with one direction to go.
    margin = max(2, int(round(0.12 * rows)))
    edge = np.zeros_like(good)
    edge[margin:-margin, margin:-margin] = 1.0
    good = good * edge
    # Judged over a neighbourhood rather than a cell, so the answer is a good
    # area and not the single luckiest square metre in a bad one.
    good = _blur(good, 12.0, step)
    if good.max() <= 0:
        return None

    row, column = np.unravel_index(int(good.argmax()), good.shape)
    x = -across / 2 + column * step
    y = -across / 2 + row * step
    floor = float(-depth[row, column])
    return {
        "at": [round(float(x), 1), round(float(y), 1),
               round(floor + off_bottom, 1)],
        "depthM": round(float(depth[row, column]), 1),
        "coverThere": round(float(cover[row, column]), 2),
        "within": why,
    }
