"""Putting coral where coral would be.

Where each square metre of ground can hold is worked out in zonation.py, from
light, wave energy and whether the ground is rock or sand. What is here is the
planting: how many colonies that cover needs, which of them go where, and what
shape each one is.

Two things changed after the first reef was flown over and looked at from
above. Colonies used to be drawn from one mix for the whole site, which put
staghorn thickets on the crest where the waves break them and boulder heads at
thirty metres where there is no light to build them with; they are now drawn
from the mix for the depth they landed at. And the count used to be given, with
the resulting cover discovered afterwards; it is now worked out from the cover
that is wanted and the size the colonies actually came out, because cover goes
as count times size squared and nobody estimates that correctly by looking.

Every colony is grown, so no two are the same, and they are placed through a
point instancer: a million colonies cost what fifty do, because fifty is how
many distinct ones there are.
"""

from __future__ import annotations

import math
import pathlib

import numpy as np

import coral
import scanned
import zonation


def plant(where: pathlib.Path, height, across: float, seed: int,
          how_many: int, picture=None, reference: pathlib.Path | None = None,
          cover_from: str | None = None,
          assemblage: str | None = None, hard=None,
          knows_its_own: bool = False, atlas: dict | None = None) -> dict:
    """Grow a reef onto a seabed, and write it beside it.

    `reference` is a place's fetched corpus. Where it holds a scan of a colony
    of some growth form, that scan is used for that form instead of a grown
    shape. Museum specimens are dry skeletons, so they give the form, and the
    colour still comes from photographs of the reef itself.
    """
    # Where the density came from, and it has to come from somewhere.
    #
    # Everything below works out how much coral a square metre holds from the
    # depth, the hardness of the ground and a patchiness, which is a *model*
    # and not a measurement. That is a reasonable way to build a reef nobody
    # has counted; it is not a reasonable thing to publish without saying so.
    # Three of this platform's places carried densities from this model —
    # 44,000, 500,000 and 1.4 million colonies a square kilometre — against
    # the 83,055 that somebody actually counted at Looe Key, and nothing in
    # the record said which of the four was the measured one.
    if not cover_from:
        raise ValueError(
            "say where this reef's density comes from: a survey, or that it "
            "was chosen. A reef built without an answer to that is a number "
            "somebody will later cite as a measurement.")

    rng = np.random.default_rng(seed)
    rows, columns = height.shape
    depth = -height

    # What kind of ground this is, everywhere.
    # `hard` is what the place says it is made of, where it knows: habitat
    # polygons from a survey, or a composed reef's own parts. Believed over
    # the inference, and over the picture, because it is not a guess.
    #
    # It also has to be the *same* ground the seabed is painted with. It was
    # not: make-site read the composition's hardness and this inferred its
    # own, so Red Sea's coral was planted on a sand terrace the very same
    # pipeline had drawn as sand a hundred lines earlier.
    ground = zonation.describe(height, across, picture=picture, known=hard,
                                assemblage=assemblage)
    zone = None
    if atlas is not None:
        for key in ("benthic", "geomorphic"):
            if np.shape(atlas[key]) != height.shape:
                raise ValueError(f"the Atlas {key} map is {np.shape(atlas[key])}, the seabed {height.shape}")
        want, atlas_mapped = zonation.atlas_cover(ground, atlas["benthic"], rng)
        zone = zonation.zone_bands(atlas["geomorphic"])
    else:
        want = zonation.cover(ground, rng)

    # Below the light the cover map is correctly empty, and that is not the
    # same as there being nothing to plant.
    #
    # `zonation`'s depth curve reaches nought at a hundred and fifty metres
    # because zooxanthellate coral runs out of light and stops. At Thuwal
    # Deep, five hundred and fifty metres down, it therefore asks for no coral
    # anywhere — correctly, and the first time it did, this function returned
    # `{"colonies": 0}` and the place came back with no reef at all. What
    # lives down there is azooxanthellate: black corals, sponges, crusts, and
    # they attach to rock. So the field the colonies are placed against
    # becomes the hard ground rather than the light, and how many of them
    # there are is the count the place was built with — a choice, which its
    # own `--cover-from` says in so many words.
    #
    # `want` itself is left alone. It is the light's answer and the light's
    # answer is nought; a map quietly rewritten to say otherwise is how a
    # place ends up claiming five square kilometres of reef half a kilometre
    # below the last of the sunlight.
    below_the_light = want.sum() <= 0
    if below_the_light:
        rock = ground["hard"]
        if rock.max() <= 0:
            return {"colonies": 0}
        # Scaled to the floor `here` clamps at anyway, so the stands come out
        # the same size they always did and only *where* they are changes.
        plant_on = rock / rock.max() * 0.04
    else:
        plant_on = want

    step_x = across / max(1, columns - 1)
    step_y = across / max(1, rows - 1)

    # How solid each kind is inside its own outline. A branching colony's
    # extent is mostly gaps — you can see the sand through it — and counting its
    # bounding ellipse as covered ground overstates a staghorn thicket by about
    # three times. A boulder is nearly all boulder.
    # A gorgonian is nearly all hole — you can see the reef through a sea fan,
    # and counting its outline as covered ground would say a field of them was
    # a pavement.
    solidity = {"branching": 0.32, "fan": 0.14, "plume": 0.20, "sponge": 0.80,
                "finger": 0.55, "massive": 0.88, "brain": 0.90, "table": 0.80,
                "rubble": 0.62, "encrusting": 0.75,
                # A sea cucumber is a solid body with a smooth outline: what
                # it covers is very nearly the ellipse it lies in.
                "holothurian": 0.92}

    # Colonies the size colonies are, against a vehicle 0.46 m long. On a
    # Caribbean fore reef most of what you swim past is between a fist and a
    # metre, with old boulder heads a good deal bigger.
    #
    # These are larger than the first pass, and deliberately: cover goes as
    # count times size squared, and a reef of 60% cover built from hand-sized
    # colonies needs seven million of them over a square kilometre. That is the
    # true number and it is not a number this pipeline can write to a text USD.
    # Colonies at their real size need about a third as many.
    sizes = {"branching": 0.95, "massive": 0.70, "table": 0.55,
             "brain": 0.62, "finger": 0.60, "rubble": 0.30,
             "encrusting": 0.34,
             # The gorgonians stand as tall as anything on the reef and are
             # most of its silhouette. A sea fan at eighty centimetres is a
             # seedling; a metre and a bit is an ordinary one.
             "fan": 1.15, "plume": 0.95, "sponge": 0.60,
             # The prototype's own scale, which for this one is a body
             # dimension rather than a colony's reach: `holothurian()` reads
             # it as the animal's girth and builds four or five of it in
             # length. Capped at its real length by NO_BIGGER_THAN_M.
             "holothurian": 0.11}
    # A table two metres across is a table; the same multiplier on a plate that
    # is already three metres wide gives a seven metre sheet, and a handful of
    # those fill the view and read as scenery flats.
    per_kind = {"branching": 1.0, "rubble": 1.0, "encrusting": 0.36,
                "finger": 1.0, "massive": 0.9, "table": 0.55,
                "brain": 0.9, "fan": 0.9, "plume": 0.9, "sponge": 0.9,
                # Small, and kept small by its own cap below rather than by
                # the band's: an animal's length is set by the animal.
                "holothurian": 0.30}

    bands = zonation.bands_for(assemblage)
    kinds = sorted({kind for mix in zonation.ASSEMBLAGES.values()
                    for _, weights, _ in mix for kind in weights})
    variants = 6

    # Which growth forms somebody has scanned. A scan carries the corallite
    # structure and the growth banding that no amount of noise on a blob
    # produces, and it is the difference between a colony and a painted stone.
    scans = scanned.found_in(reference) if reference is not None else {}
    # Two variants in three of a scanned form are scans, and each is a
    # different specimen; the rest are grown. One specimen is one colony that
    # happened to be collected, and a field of sixty identical boulders is as
    # wrong as a field of sixty blobs in a way that is harder to spot. The
    # grown ones stay because no museum has scanned the long tail.
    from_a_scan = 0

    # The coral library for this reef's assemblage, where one has been built
    # (tools/coral-library): colonies made at the detail of a photograph and
    # decimated to plant by the million. A kind it has is planted from it; a
    # kind it does not (sea fans, sponges, rubble) is grown here as before.
    library, library_dir = _library(assemblage)
    prototypes, colours, surfaces, from_library = [], [], [], 0
    painted = {}                        # prototype index -> colour per point, for library colonies
    for kind in kinds:
        here = scans.get(kind, [])
        shelf = (library or {}).get("kinds", {}).get(kind, [])
        for at in range(variants):
            size = sizes[kind] * rng.uniform(0.7, 1.4)
            if here and at % 3 != 2:
                prototypes.append(
                    scanned.as_a_colony(here[from_a_scan % len(here)], size))
                from_a_scan += 1
                colours.append(coral.a_colour(rng, kind))
                surfaces.append((corallite_for(kind), True))
            elif shelf:
                entry = shelf[at % len(shelf)]
                # As wide as the grown colony of this size would be, so the
                # footprint the cover sums rely on is the one they were
                # calibrated with; by height, the flatter library shapes came
                # out two metres across.
                grown_points, _ = coral.grow_one(kind, np.random.default_rng(seed + at), size)
                width = float(max(np.ptp(grown_points[:, 0]), np.ptp(grown_points[:, 1])))
                points, faces, per_point = _from_library(library_dir / entry["file"], width)
                prototypes.append((points, faces))
                painted[len(prototypes) - 1] = per_point
                colours.append(tuple(entry["colour"]))
                surfaces.append((entry.get("corallite"), False))
                from_library += 1
            else:
                prototypes.append(coral.grow_one(kind, rng, size))
                colours.append(coral.a_colour(rng, kind))
                surfaces.append((corallite_for(kind), True))

    # Measured on what is above the seabed. A scan keeps its buried base, which
    # is wider than the colony that grows out of it; counting that as covered
    # ground would have the reef hit its cover target with fewer colonies than
    # the survey saw.
    footprint = np.zeros(len(prototypes))
    for i, (points, _) in enumerate(prototypes):
        if len(points):
            up = points[points[:, 2] >= 0.0]
            if len(up) < 3:
                up = points
            width = float(np.ptp(up[:, 0]))
            breadth = float(np.ptp(up[:, 1]))
            footprint[i] = (np.pi * (width / 2) * (breadth / 2)
                            * solidity[kinds[i // variants]])

    # Capped on how tall it stands, not how wide it is. A sea fan is a metre
    # and a half of height on a thirty centimetre footprint, and capping its
    # width lets it grow to three metres tall on a reef crest.
    widths = np.array([max(1e-3, float(points[:, 2].max()))
                       for points, _ in prototypes])
    # And how long each one lies, for the things a height cap does not cap.
    #
    # A sea cucumber is eight centimetres tall and half a metre long, so the
    # deep band's 1.8 m ceiling on height is no ceiling at all on it: the
    # first draw would have put five-times-life-size holothurians on the mud.
    # `zonation.NO_BIGGER_THAN_M` says what an animal's own size is, and this
    # is the measurement that cap applies to.
    lies = np.array([max(1e-3, float(max(np.ptp(points[:, 0]),
                                         np.ptp(points[:, 1]))))
                     for points, _ in prototypes])
    own_size = np.array([zonation.NO_BIGGER_THAN_M.get(kinds[i // variants], 0.0)
                         for i in range(len(prototypes))])
    kind_scale = np.array([per_kind[k] for k in kinds])

    def a_draw(at_depth, rng, at_zone=None):
        """Which prototype each colony is, how big, and what it covers."""
        _, which_kind, cap = zonation.community(at_depth, rng, bands, zone_band=at_zone)
        which = which_kind * variants + rng.integers(0, variants, len(at_depth))
        scale = rng.uniform(0.65, 1.8, len(at_depth)) * kind_scale[which_kind]
        # No bigger than the band allows. A three metre table belongs on the
        # fore reef, not on a crest scoured to the rock every winter.
        scale = np.minimum(scale, cap / widths[which])
        # And no bigger than the animal itself gets, whatever band it is in.
        has_own = own_size[which] > 0
        if has_own.any():
            scale = np.where(
                has_own,
                np.minimum(scale, own_size[which] / lies[which]),
                scale)
        return which, scale, footprint[which] * scale ** 2

    # How many colonies that cover needs.
    #
    # Measured from a trial draw rather than predicted from average sizes,
    # because the average is not what gets planted: kinds are drawn per depth
    # band and then capped, and the two together moved the real figure by a
    # factor of three. Predicting it is how the same reef came out at 48%, 67%
    # and 99% cover on three consecutive builds without anybody meaning it to.
    # Colonies are scattered, not tiled, so some of them land on each other.
    # Area A of colonies dropped at random over ground G covers 1 - exp(-A/G)
    # of it, not A/G — to cover half the ground you need seven tenths of it in
    # colonies, and to cover nine tenths you need more than twice. Planting the
    # naive area and measuring afterwards loses about two fifths of the cover,
    # every time, which is what it did.
    wanted_area = float((-np.log1p(-want) * step_x * step_y).sum())
    trial_rows, trial_columns = np.unravel_index(
        rng.choice(plant_on.size, size=20000,
                   p=(plant_on / plant_on.sum()).ravel()),
        plant_on.shape)
    each_covers = float(a_draw(depth[trial_rows, trial_columns],
                               np.random.default_rng(seed + 1),
                               None if zone is None else zone[trial_rows, trial_columns])[2].mean())
    needed = wanted_area / max(each_covers, 1e-6)
    how_many_asked = int(how_many)
    short_by = needed / max(float(how_many), 1.0)

    # Below the light the cover map is not the authority, and must not cap.
    #
    # `zonation`'s depth curve reaches nought at a hundred and fifty metres,
    # because zooxanthellate coral runs out of light and stops. On a place
    # below that the map correctly asks for no coral at all — and the cap
    # `min(how_many, needed)` then reduced Thuwal Deep from the twenty
    # thousand colonies it was built with to a thousand.
    #
    # Nothing down there is set by light: that is the first sentence of the
    # `deep` assemblage and it is the entire point of the place. What grows
    # there is azooxanthellate — black corals, sponges, crusts — and how much
    # of it there is was *chosen*, which the place's own `--cover-from` says
    # in so many words. So a count asked for on a site the map has nothing to
    # say about is a count, not a ceiling.
    if not below_the_light:
        how_many = int(min(how_many, max(1000, needed)))

    # In stands, not sprinkled.
    #
    # Coral recruits next to coral: a colony breaks, the fragment lands beside
    # it and grows, and the reef builds outward from what is already there. So
    # places are chosen for a thicket and colonies are dropped around each one,
    # which is what makes cover continuous where it is present rather than thin
    # everywhere — the failure mode that reads as ornaments on a beach.
    per_stand = 8
    stands = max(1, how_many // per_stand)
    flat = (plant_on / plant_on.sum()).ravel()
    picked = rng.choice(flat.size, size=stands, p=flat)
    stand_row, stand_column = np.unravel_index(picked, want.shape)
    # Anywhere in the cell it was picked in, not on the grid's own point: a
    # stand on the point drew the colonies in rows a cell apart, which a plan
    # view of every place showed as a lattice.
    centre_x = -across / 2 + (stand_column + rng.uniform(-0.5, 0.5, stands)) * step_x
    centre_y = -across / 2 + (stand_row + rng.uniform(-0.5, 0.5, stands)) * step_y

    belongs = np.repeat(np.arange(stands), per_stand)[:how_many]
    if belongs.size < how_many:
        belongs = np.concatenate(
            [belongs, rng.integers(0, stands, how_many - belongs.size)])

    # How wide a stand is: as wide as its colonies need in order to reach the
    # cover that ground was asked for, and no wider.
    #
    # A fixed couple of metres was fine while colonies were hand-sized and
    # became nonsense when they were grown to full size — twenty-two colonies a
    # metre across inside a two metre circle is ten of them in the same place.
    # It measured as ninety per cent cover over a fifth of the site, which is
    # both numbers being wrong in opposite directions at once.
    here = np.clip(plant_on[stand_row, stand_column], 0.04, 0.94)
    reach = np.sqrt(per_stand * each_covers / (np.pi * here)) * 0.62
    spread = rng.normal(0, 1.0, (how_many, 2)) * reach[belongs][:, None]
    x = np.clip(centre_x[belongs] + spread[:, 0], -across / 2, across / 2)
    y = np.clip(centre_y[belongs] + spread[:, 1], -across / 2, across / 2)

    # Sat on the seabed under wherever it actually landed, not under the middle
    # of its stand — a colony two metres away can be half a metre lower.
    column = np.clip(((x + across / 2) / step_x).astype(int), 0, columns - 1)
    row = np.clip(((y + across / 2) / step_y).astype(int), 0, rows - 1)
    # On the surface that is drawn, not on the corner of the cell it is in.
    # It was the corner: on Al Fahal's 5.9 m cells and a twenty-degree reef
    # slope that put the colonies a metre under the drawn seabed on average,
    # and most of the reef was underground in every dive.
    z = seabed_at(height, across, x, y) - 0.04   # bedded in, not balanced on top

    # What shape each one is, decided by the depth it landed at rather than by
    # one mix for the whole site.
    which, scale, covered_by = a_draw(depth[row, column], rng, None if zone is None else zone[row, column])
    turn = rng.uniform(0, 2 * math.pi, how_many)

    # The surface of a coral at the scale of its polyps, and the material that
    # reads it. Both live with the place: a published package has to carry
    # everything it is drawn from.
    import shutil

    import corallite
    kinds_of = [kinds[i // variants] for i in range(len(prototypes))]
    for form in sorted({f for f, _ in surfaces if f}):
        corallite.write(form, where / "textures")
    shutil.copy(pathlib.Path(__file__).resolve().parent.parent
                / "catalog" / "materials" / "coral_tissue.mdl",
                where / "coral_tissue.mdl")

    # The reef's framework: the dead rock, old heads and cemented rubble that
    # most of a real reef is between its living colonies, where the ground is
    # hard. A seabed left flat between the colonies is what made the dives
    # look like ornaments on sand. Drawn from the library's "rock", in the
    # same instancer, and not coral: no part of the cover above counts it.
    framework = None
    all_at = (prototypes, colours, kinds_of, x, y, z, which, scale, turn, surfaces, painted)
    if (library or {}).get("kinds", {}).get("rock"):
        share = zonation.framework_share(ground, None if atlas is None else atlas["benthic"], want)
        laid = lay_framework(share, height, across, rng, library, library_dir)
        first = len(prototypes)
        all_at = (prototypes + laid["prototypes"], colours + laid["colours"],
                  kinds_of + ["rock"] * len(laid["prototypes"]),
                  np.concatenate([x, laid["x"]]), np.concatenate([y, laid["y"]]),
                  np.concatenate([z, laid["z"]]), np.concatenate([which, first + laid["which"]]),
                  np.concatenate([scale, laid["scale"]]), np.concatenate([turn, laid["turn"]]),
                  surfaces + [(None, False)] * len(laid["prototypes"]),
                  {**painted, **{first + k: c for k, c in laid["painted"].items()}})
        framework = {**laid["record"], "firstPrototype": first}
        print(f"    {laid['record']['pieces']:,} pieces of reef framework on the hard ground")

    (where / "coral.usda").write_text(_instancer(*all_at))
    listed = write_colonies(where, all_at[3], all_at[4], all_at[7], all_at[7], all_at[8], all_at[6], all_at[2])

    # How much of the ground this actually covers.
    #
    # A single number over "the reef" is not a measurement, because it depends
    # entirely on how generously the reef is defined — a loose threshold makes a
    # dense reef look thin and a tight one saturates at a hundred per cent
    # whatever the count is. Both happened. What a diver means by cover is
    # local: stand somewhere on the reef, look down, and see how much of the
    # ground is coral.
    #
    # Worked out by `cover_over` above, which `tools/deliver` also calls on the
    # colonies it reads back out of the published USD. Two independent inputs,
    # one definition: if they disagree the file does not contain the reef this
    # function says it built. They used to disagree by up to half as much
    # again, and the reason was that there were two *definitions*.
    # The reef this is cover of: the habitat `zonation.cover` drew, which is
    # the ground these colonies were planted into and the ground a transect
    # would have been run on.
    # The reef this is cover of. Where the light reaches, the habitat the
    # cover map drew; below it, the hard ground, because what lives down there
    # attaches to rock and is not placed by light.
    if below_the_light:
        habitat = float((ground["hard"] > 0.5).sum()) * step_x * step_y
    else:
        habitat = float((want > COVER_FLOOR).sum()) * step_x * step_y
    # And whether that habitat is believable, said out loud. A derived map
    # that calls two thirds of a box reef has stopped discriminating, and
    # every number downstream of it — the cover target, the colonies it costs,
    # the cover finally measured — is a number about the box.
    # `surveyed` here means "this habitat is not an inference", and a
    # hardness map handed in is not enough on its own: a seabed continued past
    # its sensor knows what that quarter of itself is and is still guessing at
    # the rest. `knows_its_own` is the caller saying the whole map is known.
    believable = zonation.is_it_all_reef(
        want, surveyed=picture is not None or knows_its_own)
    if below_the_light:
        believable = {
            "habitatShareOfSite": round(
                float((ground["hard"] > 0.5).mean()), 4),
            "believable": True,
            "why": ("below the light: the cover map asks for no coral here "
                    "and is right to, so the habitat is the hard ground that "
                    "azooxanthellate growth attaches to and the colony count "
                    "is the one this place was built with rather than one "
                    "derived from a map of light"),
        }
    elif not believable["believable"]:
        print(f"  reef habitat: {believable['why']}")
    measured = cover_over(
        x, y, covered_by, across, ground_m2=habitat,
        ground_is=("the hard ground this place's growth attaches to: it is "
                   "below the light and its cover map is empty, correctly"
                   if below_the_light else
                   "the reef habitat this place was planted into, which is "
                   "what a transect figure is cover of"))
    cover = measured["cover"]
    thick = measured["thicketM2"]

    asked_for = float(np.average(want, weights=want > 0.02)) if (want > 0.02).any() else 0.0
    # Where a dive begins: judged on the colonies actually planted, not on the
    # cover map asked for. The map said 94% at Al Fahal's start and the dives
    # opened on sand: the colonies a cell can afford are not what it asks for.
    rows_, columns_ = want.shape
    step_ = across / max(1, columns_ - 1)
    planted = np.zeros(want.shape)
    np.add.at(planted, (np.clip(np.round((y + across / 2) / step_).astype(int), 0, rows_ - 1),
                        np.clip(np.round((x + across / 2) / step_).astype(int), 0, columns_ - 1)), covered_by)
    begin = zonation.best_ground(ground, np.minimum(planted / (step_ * step_), 1.0), across)
    if begin:
        begin["judgedOn"] = "the colonies planted, by their area in each cell"
    return {"colonies": int(how_many), "prototypes": len(prototypes), **listed,
            # What each prototype *is*, by its index in the instancer, and how
            # much ground one of them covers at scale one.
            #
            # Said rather than left to be worked out. `tools/deliver` has to
            # put a growth form and a plan area on every colony in a CSV
            # somebody will open in a spreadsheet, and its first version
            # reverse-engineered both from the USD: it assumed the prototype
            # index was kind times variants plus variant, and it read the
            # kinds off `reef.kinds`, which on a surveyed place is a
            # *histogram* and not a list. Every row came out labelled "low" or
            # "unknown" and every footprint was a hundred times too small.
            #
            # A file that has to be reverse-engineered by the tool that ships
            # it is a file that will be reverse-engineered wrong.
            "prototypeKinds": [kinds[i // variants] for i in range(len(prototypes))]
                              + (["rock"] * framework["prototypes"] if framework else []),
            "prototypeAreaM2": [round(float(one), 6) for one in footprint]
                               + (framework["areaM2AtScaleOne"] if framework else []),
            "framework": framework,
            "variantsEach": variants,
            # Nothing here is a measurement. A colony's size is a draw against
            # a prototype's size, and a colony inventory out of this place
            # must not claim otherwise — which is the whole point of saying it
            # here rather than letting the exporter assume.
            "sizesAre": "grown",
            "sizesFrom": "a draw against the prototype's own size, capped by "
                         "the depth band; nobody measured any of these",
            # How many of the shapes came from a scan rather than a grower,
            # so a place's page can say what its coral is made of and nobody
            # has to take a render's word for it.
            "fromScans": from_a_scan,
            # How many came from the coral library, and which one: its
            # shapes are made by generators, not measured, and it says so.
            "fromLibrary": ({"prototypes": from_library, "path": str(library_dir),
                             "made": library.get("made"), "commit": library.get("commit"),
                             "how": library.get("how")} if from_library else None),
            "scannedForms": sorted(scans),
            "cover": {
                "asked": round(asked_for, 5),
                # Five places, not three.
                #
                # `tools/deliver` measures this again off the published USD
                # and holds the two against each other to one per cent, and at
                # Thuwal Deep's three per cent cover the third decimal place
                # *is* one per cent: 0.0326 written as 0.033 failed the check
                # on its own rounding. A record whose precision is coarser
                # than the test it has to pass is a record that fails for no
                # reason, and the first instinct is to loosen the test.
                "whereItGrows": round(cover, 5),
                "perSquareKm": round(how_many / max(1e-9, (across / 1000) ** 2)),
                "from": cover_from,
                # Nothing that comes out of this function is measured. The
                # cover is worked out from the depth and the ground; only a
                # survey can say what is actually there, and a survey does not
                # come through here.
                "measured": False,
            },
            "coverAskedFor": round(asked_for, 5),
            # Whether the colony budget could actually pay for the cover that
            # was asked for, and by how much it fell short if not.
            #
            # `how_many` is a ceiling somebody types on the command line and
            # `needed` is what the cover map costs. When the ceiling binds,
            # the reef is built at whatever density the budget allows and the
            # cover asked for is simply not delivered — and until the
            # denominator was fixed nothing could see it, because cover was
            # being measured inside the stands where it *is* what was asked
            # for. Al Fahal asks for 43% over eight and a half square
            # kilometres of mapped habitat, which costs nine million
            # colonies; it was given four hundred thousand.
            "habitatFrom": believable,
            "coverPaidFor": {
                "belowTheLight": bool(below_the_light),
                "coloniesAsked": int(how_many_asked),
                "coloniesNeeded": int(round(needed)),
                "shortBy": round(short_by, 2),
                "paid": bool(below_the_light or short_by <= 1.0),
                "why": ("below the light, where the cover map asks for no "
                        "coral and the colony count is a choice rather than "
                        "a budget" if below_the_light else
                        "the colony ceiling binds: this reef is built at the "
                        "density the budget allows and not at the cover its "
                        "map asks for" if short_by > 1.0 else
                        "the budget covers what the map asks for"),
            },
            "beginAt": begin,
            # Which rules set the density and the mix, so a place built from
            # the Atlas says so, and says the numbers are chosen.
            "coverRules": ({
                "from": "the Allen Coral Atlas where it mapped this seabed, the inference "
                        "from depth and ground where it did not",
                "atlasMappedShare": round(float(atlas_mapped.mean()), 4),
                "densityByClass": ground["rules"]["atlasDensity"],
                "bandByZone": zonation.ATLAS_ZONE_BAND,
                "densitiesAre": "chosen, the same for every place of one kind of "
                                "reef (a Red Sea lagoon has its own); shaped by "
                                "depth through the cover curve's share of its peak",
            } if atlas is not None else {
                "from": "the inference from depth, light and ground, everywhere"}),
            "points": int(sum(len(p) for p, _ in prototypes)),
            "coverWhereItGrows": round(cover, 5),
            "reefAreaM2": int(round(measured["reefGroundM2"])),
            "denseAreaM2": int(thick),
            # How it was measured, so a deliverable computing the same number
            # off the published file can be held against this one rather than
            # quietly reporting a different statistic under the same word.
            "coverMeasuredBy": {
                "over": measured["groundFrom"],
                "statistic": "all the colony area over all the reef habitat, "
                             "saturated as 1 - exp(-A/G) because colonies are "
                             "scattered rather than tiled",
                # What a diver standing on an occupied patch sees, which on a
                # patchy reef is a good deal more and is not the same claim.
                "localCover": round(measured["localCover"], 5),
                "medianCover": round(measured["medianCover"], 5),
                "occupiedM2": int(round(measured["occupiedM2"])),
                "cellM": measured["cellM"],
                "piledUp": round(measured["piledUp"], 5),
                # The number `tools/deliver` holds the published file against.
                # It has no threshold and no denominator in it, which cover
                # has both of, so it is the one that can be checked rather
                # than merely compared.
                "colonyAreaM2": round(measured["colonyAreaM2"], 1),
                "biggerThanACell": measured["biggerThanACell"],
            }}


def _smooth_normals(points, faces):
    """Vertex normals, averaged from the faces that meet there.

    Without them a colony is shaded facet by facet and a boulder coral looks
    like a cut gem — which is what the first dense reef looked like: right
    shapes, right colours, and every one of them a polyhedron.
    """
    normals = np.zeros_like(points, dtype="float64")
    a, b, c = points[faces[:, 0]], points[faces[:, 1]], points[faces[:, 2]]
    face = np.cross(b - a, c - a)
    for corner in range(3):
        np.add.at(normals, faces[:, corner], face)
    length = np.linalg.norm(normals, axis=1, keepdims=True)
    length[length < 1e-12] = 1.0
    return normals / length


def _triples(values) -> str:
    return ", ".join("(%.4g, %.4g, %.4g)" % (a, b, c) for a, b, c in values)


# How much of its own colour a colony emits.
#
# `UsdPreviewSurface` has no subsurface term, and coral is translucent tissue
# over a white aragonite skeleton: light goes in, scatters, and leaves nearby,
# which is why a living colony looks lit from inside and a dead one looks like
# a stone. A few per cent of its own colour, emitted, stands in for that.
#
# There is an MDL material now — catalog/materials/coral_tissue.mdl — and this
# is what is left for renderers that cannot read one. It is a cheat, and it is
# the honest cheat: the alternative for those renderers is a painted rock.
TISSUE_GLOW = 0.055

# Wet, not chalk. Roughness 0.82 is a dry bone; tissue under water is nearer a
# half, and the highlight that comes with it is most of what says "under water"
# rather than "on a shelf".
WET = 0.52

# How much tissue is on the skeleton. One is a healthy colony and nought is
# bare aragonite; a bleached reef is this number falling, which is a thing this
# platform should be able to show and cannot yet say a measured value for.
#
# What is left of the mix at 0.85 is fifteen per cent bare skeleton over the
# whole colony, and against a tissue colour of 0.26 that is enough grey to
# read as a washed-out colony rather than a living one.
ALIVE = 0.94

# And how much light goes right through, per growth form, because it is a
# property of the shape and not of coral.
#
# A branch tip and the edge of a plate pass light, and that lit rim is the
# first thing an eye uses to tell coral from rock. A boulder passes none: it
# is thirty centimetres of aragonite. Giving a boulder transmission on a closed
# mesh does not make it glow, it makes the bright sand behind it come through,
# and an olive colony rendered as a pale grey pebble — which is what the first
# pass did, and is the bleached look this material exists to stop.
# The names are both vocabularies: the growth forms tools/reef.py grows, and
# the kinds tools/benthos reports off a survey, which are what a photogrammetric
# DEM can actually distinguish.
THROUGH = {"massive": 0.0, "brain": 0.0, "encrusting": 0.05,
           "finger": 0.12, "branching": 0.30, "table": 0.35,
           "fan": 0.45, "plume": 0.40, "sponge": 0.10, "rubble": 0.0,
           # A holothurian is a bag of water and muscle several centimetres
           # thick. Nothing goes through it, and the thin-edge glow that makes
           # a sea fan read as tissue would make this read as jelly.
           "holothurian": 0.0,
           "low": 0.0, "stony": 0.0, "head": 0.0}
THROUGH_BY_DEFAULT = 0.0


# How much of the ground a reef covers, worked out one way for everybody.
#
# There were two of these and they disagreed by up to half as much again.
#
# `tools/reef.py` binned every colony into a *one metre* cell by its centre,
# summed the areas, kept the cells above two per cent and took the **median**,
# clipped at one. `tools/deliver` summed every colony's area, divided by the
# count of those cells and saturated it — a **mean**. Al Fahal came out 44.2%
# one way and 52.7% the other, Thuwal Deep 12.1% and 18.3%, and Red Sea the
# other way about. Nothing was broken: they were two different statistics of
# two different binnings wearing the same word.
#
# Both binnings also had the same fault under them. A cell one metre across is
# smaller than the colonies in it, so a three-metre table put seven square
# metres into a single cell and six of them were lost to the clip, while its
# neighbours — which it is physically standing over — got nothing.
#
# So: one function. A colony is spread over the cells it actually covers
# rather than dropped in the one its centre is in, as a square of the same
# area, which makes the overlap a product of two box intersections and exact
# to compute. Cells are five metres, which is larger than all but a handful of
# colonies and is about the resolution of the habitat maps these places are
# built against. Within a cell colonies are scattered rather than tiled, so
# what they cover is 1 - exp(-A/G) and not A/G — the same arithmetic the
# planting uses to decide how many to plant.
#
# What comes back is the mean over the ground that has any reef on it, which
# is what a diver means by "cover on this reef", and the median beside it,
# because the two differ exactly where a reef is patchy and that is worth
# seeing rather than choosing between.
COVER_CELL_M = 5.0
# Below this a cell is bare ground rather than thin reef. Two per cent of a
# five-metre cell is half a square metre. Defined in `zonation`, which is the
# module that decides what ground is reef, and imported here so there is one
# of it.
COVER_FLOOR = zonation.COVER_FLOOR
# And above this a cell is thicket rather than scattered heads — close enough
# together to be an obstacle rather than a thing to fly past.
COVER_THICKET = 0.45


def cover_over(x, y, area, across: float, cell_m: float = COVER_CELL_M,
               ground_m2: float | None = None,
               ground_is: str | None = None) -> dict:
    """What a reef of these colonies covers, and over how much ground.

    `x` and `y` are metres from the middle of the site, `area` each colony's
    plan area in square metres. Everything is in metres and nothing here knows
    what a growth form is.

    **`ground_m2` is the reef, and it has to be passed in.** How much of the
    ground a reef covers is a fraction, and the only hard part of it is the
    denominator: a transect figure is cover along a line a diver put *on the
    reef*, so the comparable number is colony area over reef habitat.

    Deriving the reef from where the colonies happen to be does not work, and
    it fails in both directions. Cells of one metre are smaller than the
    colonies, so a three-metre table claims one square metre of reef and the
    cover reads high. Cells of five metres are bigger than almost all of them,
    so a single colony claims twenty-five and on a sparse reef the cover reads
    low — Al Fahal came out at 9.7% that way against a planting target of
    43.2%, and both numbers were computed from the same colonies.

    The place already knows its reef: `zonation.cover` draws the habitat that
    the colonies are then planted into, and that area is what gets recorded
    and passed back in here. Without it this still returns a number, from the
    cells the colonies occupy, and says in `groundFrom` that it had to guess.
    """
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    area = np.asarray(area, dtype=float)
    n = max(1, int(round(float(across) / float(cell_m))))
    piled = np.zeros((n, n))
    if x.size == 0:
        return {"cellM": float(cell_m), "cells": int(piled.size),
                "reefGroundM2": float(ground_m2 or 0.0), "occupiedM2": 0.0,
                "groundFrom": "there are no colonies",
                "grid": piled, "cover": 0.0, "localCover": 0.0,
                "medianCover": 0.0, "thicketM2": 0.0,
                "piledUp": 0.0, "colonyAreaM2": 0.0, "biggerThanACell": 0}

    # A square of the same area, so the overlap with a cell is a product of
    # two one-dimensional intersections. A colony wider than a cell is
    # clamped — there are a handful on the biggest reefs and spreading one
    # further would need its real outline, which this does not have.
    side = np.sqrt(np.maximum(area, 0.0))
    too_big = int((side > cell_m).sum())
    side = np.minimum(side, cell_m)
    half = side / 2.0

    # Into the corner-origin frame the grid is indexed in.
    left = (x + across / 2.0) - half
    bottom = (y + across / 2.0) - half
    lo_c = np.floor(left / cell_m).astype(int)
    lo_r = np.floor(bottom / cell_m).astype(int)

    # At most two cells in each direction, because a side is never more than a
    # cell. `np.add.at` rather than `+=` because many colonies land in one cell
    # and buffered addition would keep only the last of them.
    for dc in (0, 1):
        column = lo_c + dc
        edge = column * cell_m
        wide = np.clip(np.minimum(left + side, edge + cell_m)
                       - np.maximum(left, edge), 0.0, None)
        for dr in (0, 1):
            row = lo_r + dr
            floor_edge = row * cell_m
            tall = np.clip(np.minimum(bottom + side, floor_edge + cell_m)
                           - np.maximum(bottom, floor_edge), 0.0, None)
            share = wide * tall
            inside = ((column >= 0) & (column < n) & (row >= 0) & (row < n)
                      & (share > 0))
            if inside.any():
                np.add.at(piled, (row[inside], column[inside]), share[inside])

    ground = float(cell_m) * float(cell_m)
    covered = 1.0 - np.exp(-piled / ground)
    reef = covered > COVER_FLOOR
    on_reef = covered[reef]

    # The reef this is cover *of*.
    if ground_m2 and ground_m2 > 0:
        reef_ground = float(ground_m2)
        # Said by the caller, because only the caller knows. A grown reef's
        # denominator is the habitat it was planted into; a surveyed one's is
        # the ground somebody flew. Looe Key's record claimed for a while
        # that its cover was over "the reef habitat this place was planted
        # into" — of a reef nobody planted — which is exactly the kind of
        # sentence a provenance file exists to not contain.
        ground_from = ground_is or ("the ground this cover is of, which the "
                                    "place did not say")
    else:
        reef_ground = float(reef.sum()) * ground
        ground_from = ("the %.0f m cells the colonies occupy, because no reef "
                       "habitat was given. On a sparse reef this over-states "
                       "the ground — one colony claims a whole cell — and the "
                       "cover under-states to match" % cell_m)
    piled_total = float(area.sum())
    return {
        # The grid itself, so that whatever writes a coverage raster writes
        # *this* one rather than computing a second one beside it. There were
        # two saturations for a while and that is how there came to be two
        # covers.
        "grid": covered,
        "cellM": float(cell_m),
        "cells": int(piled.size),
        "reefGroundM2": reef_ground,
        "groundFrom": ground_from,
        # What the colonies occupy, whatever the reef is said to be. Kept
        # because the two differing is the interesting case: a reef whose
        # colonies sit on a tenth of its habitat is a patchy reef, and that is
        # a fact about it rather than an error.
        "occupiedM2": float(reef.sum()) * ground,
        # And the part of it that is thicket rather than scattered heads. A
        # diver knows the difference and so does a vehicle: it is where a
        # colony is close enough to the next one to be an obstacle.
        "thicketM2": float((covered > COVER_THICKET).sum()) * ground,
        # Cover of the reef: all the colony area over all the reef habitat,
        # saturated once, which is the quantity a transect measures.
        "cover": (1.0 - math.exp(-piled_total / reef_ground)
                  if reef_ground > 0 else 0.0),
        # And what a diver standing on an occupied patch sees, which on a
        # patchy reef is much more and is not the same claim.
        "localCover": float(on_reef.mean()) if on_reef.size else 0.0,
        "medianCover": float(np.median(on_reef)) if on_reef.size else 0.0,
        "piledUp": piled_total / reef_ground if reef_ground > 0 else 0.0,
        "colonyAreaM2": piled_total,
        "biggerThanACell": too_big,
    }


def _skins(colours, kinds=None, tile_metres: float = 0.04, forms=None) -> str:
    """A material per prototype.

    A mesh carrying only a display colour gets flat shading, and under a bright
    sun every colony comes out chalk-white — which is what the first reef looked
    like: correct shapes, correct places, and the colour of bone.

    Two materials, not one. `coral_tissue.mdl` is what a renderer that reads
    MDL gets: translucent tissue over white aragonite, light through the thin
    parts, corallites at polyp scale, and a stand-in for fluorescence. The
    preview surface beside it is what everything else gets, and it is the
    bleached version of the same colony, because a diffuse surface with a
    colour on it is exactly what a dead skeleton is.
    """
    skins = []
    for i, colour in enumerate(colours):
        kind = None if kinds is None else kinds[i]
        form = forms[i] if forms is not None else _CORALLITES.get(kind)
        corallites = ("" if form is None else
                      '                asset inputs:corallites = '
                      '@textures/corallite_%s_normal.png@\n'
                      '                float inputs:tile_metres = %.4f\n'
                      % (form, tile_metres))
        skins.append(
            '        def Material "Skin_%d"\n        {\n'
            "            token outputs:mdl:surface.connect = "
            "</Coral/Skins/Skin_%d/Tissue.outputs:out>\n"
            "            token outputs:surface.connect = "
            "</Coral/Skins/Skin_%d/Surface.outputs:surface>\n"
            '            def Shader "Tissue"\n            {\n'
            '                uniform token info:implementationSource = "sourceAsset"\n'
            "                uniform asset info:mdl:sourceAsset = @coral_tissue.mdl@\n"
            '                uniform token info:mdl:sourceAsset:subIdentifier = "coral_tissue"\n'
            "                color3f inputs:tissue = (%.3g, %.3g, %.3g)\n"
            "                float inputs:alive = %.3g\n"
            "                float inputs:through = %.3g\n"
            "                float inputs:wet = %.3g\n"
            # The water between this colony and the camera. The runtime sets
            # all four as a dive opens and moves `eye` as it flies; what is
            # written here is what a place looks like opened in something that
            # does not know to.
            "                float3 inputs:eye = (0, 0, 0)\n"
            "                color3f inputs:attenuation = (4, 17, 13)\n"
            "                color3f inputs:veiling = (0.24, 0.55, 0.45)\n"
            "                float inputs:veil = 0\n"
            # Declared so the runtime can find them: it sets the water on
            # every shader that has an `eye`, and skips any input the prim
            # does not already carry. Which is how the site width came to be
            # missing — the map lookup needs it to turn a world position into
            # the map's own square, the runtime knows it, and with nothing
            # here to write it into the material kept the thousand metres it
            # was compiled with. On Al Fahal, three kilometres across, every
            # colony read the map a long way outside its edges and came back
            # the colour of the clamp, which is black. Looe Key is a thousand
            # metres across and was right by coincidence.
            "                float inputs:site_across = 1000\n"
            "                asset inputs:caustics = @@\n"
            "                float inputs:caustics_across = 90\n"
            "                float inputs:caustics_strength = 0\n"
            "                float inputs:show_distance = 0\n"
            # The same map the seabed uses. Raw, because every texel is
            # already exp(-distance / length) and reading it as sRGB puts it
            # through a curve it has no business going through.
            "                asset inputs:swum_map = "
            "@textures/site_survives.png@ (colorSpace = \"raw\")\n"
            "%s"
            "                token outputs:out\n"
            "            }\n"
            '            def Shader "Surface"\n            {\n'
            '                uniform token info:id = "UsdPreviewSurface"\n'
            "                color3f inputs:diffuseColor = (%.3g, %.3g, %.3g)\n"
            "                color3f inputs:emissiveColor = (%.4g, %.4g, %.4g)\n"
            "                float inputs:roughness = %.3g\n"
            "                float inputs:metallic = 0\n"
            "                token outputs:surface\n"
            "            }\n        }\n" % (
                i, i, i, colour[0], colour[1], colour[2],
                ALIVE, THROUGH.get(kind, THROUGH_BY_DEFAULT), WET, corallites,
                colour[0], colour[1], colour[2],
                colour[0] * TISSUE_GLOW, colour[1] * TISSUE_GLOW,
                colour[2] * TISSUE_GLOW, WET))
    return '    def Scope "Skins"\n    {\n%s    }\n' % "".join(skins)


# Which corallite surface each kind wears. The octocorals are absent on
# purpose: a sea fan has no corallites at all, its surface is a mesh of
# spicules with polyps standing off it, and that is a different thing.
#
# "low" is a massive coral here and it is the least certain entry: tools/benthos
# calls a low grey lump "low" precisely because it cannot tell rock from
# Siderastrea. Corallites on rock is wrong; a smooth dome where there is a
# Siderastrea is also wrong, and of the two this one is wrong at a millimetre
# rather than at a metre.
_CORALLITES = {"massive": "massive", "brain": "brain", "branching": "branching",
               "table": "table", "encrusting": "encrusting", "finger": "finger",
               "low": "massive", "stony": "massive", "head": "brain"}


def corallite_for(kind):
    """The corallite surface a kind wears, or None where nobody has one."""
    return _CORALLITES.get(kind)


def lay_framework(share, height, across: float, rng, library: dict, library_dir) -> dict:
    """The reef's dead framework: pieces of the library's "rock", as many as
    cover `share` of each cell of the seabed grid, each on the seabed as it
    is drawn. Returns the prototypes (1 m across), their colours per point,
    and every piece's place, size and turn; `which` counts from nought."""
    rows, columns = height.shape
    step_x, step_y = across / max(1, columns - 1), across / max(1, rows - 1)
    shelf = library["kinds"]["rock"]
    rock = [_from_library(library_dir / entry["file"], 1.0) for entry in shelf]
    area = [float(np.pi / 4 * np.ptp(p[:, 0]) * np.ptp(p[:, 1])) for p, _, _ in rock]
    lo, hi = ROCK_SIZES_M
    mean_area = float(np.mean(area)) * (hi ** 3 - lo ** 3) / (3 * (hi - lo))
    counts = rng.poisson(np.asarray(share).ravel() * step_x * step_y / mean_area)
    cell = np.repeat(np.arange(np.asarray(share).size), counts)
    row, col = cell // columns, cell % columns
    n = len(cell)
    rx = np.clip(-across / 2 + (col + rng.uniform(0, 1, n)) * step_x, -across / 2, across / 2)
    ry = np.clip(-across / 2 + (row + rng.uniform(0, 1, n)) * step_y, -across / 2, across / 2)
    rs = rng.uniform(lo, hi, n)
    return {"prototypes": [(p, f) for p, f, _ in rock], "colours": [tuple(c.mean(0)) for _, _, c in rock],
            "painted": {k: c for k, (_, _, c) in enumerate(rock)},
            "x": rx, "y": ry, "z": seabed_at(height, across, rx, ry) - 0.08 * rs,   # bedded in, as rock is
            "scale": rs, "turn": rng.uniform(0, 2 * math.pi, n), "which": rng.integers(0, len(rock), n),
            "record": {"pieces": int(n), "prototypes": len(rock), "areaM2AtScaleOne": [round(a, 4) for a in area],
                       "sizesM": [lo, hi], "shareOfGround": zonation.FRAMEWORK_SHARE,
                       "from": "the reef's coral library (" + str(library_dir) + "), kind rock",
                       "is": "chosen: how much of the hard ground is dead framework is a choice, not a "
                             "measurement; it is not coral and no cover figure counts it"}}


def seabed_at(height, across: float, x, y):
    """The seabed's height at (x, y) on the mesh it is drawn as: each cell of
    the grid two triangles split from its south-east corner to its north-west
    (iocean_places.scene.write_usd), the height linear on each."""
    rows, columns = height.shape
    fx = (np.asarray(x) + across / 2) / (across / max(1, columns - 1))
    fy = (np.asarray(y) + across / 2) / (across / max(1, rows - 1))
    j = np.clip(np.floor(fx).astype(int), 0, columns - 2)
    i = np.clip(np.floor(fy).astype(int), 0, rows - 2)
    tx, ty = np.clip(fx - j, 0, 1), np.clip(fy - i, 0, 1)
    a, b = height[i, j], height[i, j + 1]
    c, d = height[i + 1, j], height[i + 1, j + 1]
    first = a + tx * (b - a) + ty * (c - a)
    second = d + (1 - tx) * (c - d) + (1 - ty) * (b - d)
    return np.where(tx + ty <= 1, first, second)


# How big a piece of the reef's framework is, across, in metres: a draw
# between these.
ROCK_SIZES_M = (1.0, 3.0)


def _library(assemblage):
    """The coral library for an assemblage, and where it is, or (None, path).

    `IOCEAN_CORAL_LIBRARY` names the folder holding one library per
    assemblage; by default ~/iocean/coral-library."""
    import json
    import os

    root = pathlib.Path(os.environ.get("IOCEAN_CORAL_LIBRARY", pathlib.Path.home() / "iocean" / "coral-library"))
    name = str(assemblage or "caribbean").lower()
    folder = root.expanduser() / zonation.LIBRARY_OF.get(name, name)
    said = folder / "library.json"
    return (json.loads(said.read_text()) if said.is_file() else None), folder


def _from_library(path: pathlib.Path, width: float):
    """A library colony as a prototype: base at z = 0, centred, scaled so it
    is `width` across at its widest; and its colour at every point."""
    import coral_hd

    points, faces, per_point = coral_hd.read_ply(path)
    points = points - np.array([points[:, 0].mean(), points[:, 1].mean(), points[:, 2].min()])
    across = max(float(np.ptp(points[:, 0])), float(np.ptp(points[:, 1])), 1e-6)
    return points * (width / across), faces, per_point


COLONIES_FILE = "colonies.bin"


def write_colonies(where: pathlib.Path, x, y, sx, sz, turn, which, prototype_kinds) -> dict:
    """Every colony in the instancer, row i being instance i, so an editor
    can draw and edit a reef of a million without reading the USD.

    "ICOL", a uint32 header length, a JSON header padded with spaces to four
    bytes, then x, y, sizeM, builtDeg as float32 columns and form as a uint8
    column indexing the header's forms. sizeM is what the runtime takes a
    colony's size to be (twice its scale across, or its height); builtDeg is
    its turn clockwise from north. The digest is of the columns, so a world's
    edits are matched to the reef they were made on, not to a version id the
    build cannot know."""
    import hashlib
    import json
    import struct

    forms = sorted(set(str(k) for k in prototype_kinds))
    index = {f: i for i, f in enumerate(forms)}
    which = np.asarray(which, dtype=int)
    form = np.array([index[str(prototype_kinds[i])] for i in range(len(prototype_kinds))], dtype=np.uint8)[which]
    size = np.maximum(2.0 * np.asarray(sx, dtype=float), np.asarray(sz, dtype=float))
    built = np.mod(-np.degrees(np.asarray(turn, dtype=float)), 360.0)
    columns = b"".join(np.asarray(c, dtype="<f4").tobytes() for c in (x, y, size, built)) + form.tobytes()
    digest = "sha256:" + hashlib.sha256(columns).hexdigest()
    header = json.dumps({"format": 1, "digest": digest, "count": int(len(which)), "forms": forms}).encode()
    header += b" " * (-len(header) % 4)
    (where / COLONIES_FILE).write_bytes(b"ICOL" + struct.pack("<I", len(header)) + header + columns)
    return {"coloniesFile": COLONIES_FILE, "coloniesDigest": digest}


def read_colonies(path: pathlib.Path) -> tuple[dict, dict]:
    """The header and the columns of a colonies file (write_colonies)."""
    import json
    import struct

    data = pathlib.Path(path).read_bytes()
    if data[:4] != b"ICOL":
        raise ValueError(f"{path} is not a colonies file")
    (length,) = struct.unpack("<I", data[4:8])
    header = json.loads(data[8:8 + length])
    n, at = int(header["count"]), 8 + length
    columns = {}
    for name in ("x", "y", "sizeM", "builtDeg"):
        columns[name] = np.frombuffer(data, dtype="<f4", count=n, offset=at)
        at += 4 * n
    columns["form"] = np.frombuffer(data, dtype=np.uint8, count=n, offset=at)
    return header, columns


def _instancer(prototypes, colours, kinds_of, x, y, z, which, scale, turn, surfaces=None, painted=None) -> str:
    """The reef, as one instancer over a handful of grown prototypes.
    `surfaces` is, per prototype, its corallite surface and whether it is
    low-poly enough to want smoothing at render time; `painted`, for those
    that carry one, a colour per point (written as a vertex displayColor,
    which coral_tissue.mdl reads; the rest carry their one colour)."""
    grown = []
    painted = painted or {}
    surfaces = surfaces or [(corallite_for(k), True) for k in kinds_of]
    for i, ((points, faces), colour) in enumerate(zip(prototypes, colours)):
        counts = ", ".join(["3"] * len(faces))
        indices = ", ".join(str(v) for v in faces.reshape(-1))
        grown.append(
            '\n        def Mesh "Coral_%d" (\n'
            '            prepend apiSchemas = ["MaterialBindingAPI"]\n'
            "        )\n        {\n"
            # Smoothed where grown: those prototypes are low-poly on purpose
            # and the facets show on anything domed. A library colony carries
            # its own detail and is drawn as it is.
            '            uniform token subdivisionScheme = "%s"\n'
            "            int[] faceVertexCounts = [%s]\n"
            "            int[] faceVertexIndices = [%s]\n"
            "            point3f[] points = [%s]\n"
            "            normal3f[] normals = [%s] (\n"
            '                interpolation = "vertex"\n'
            "            )\n"
            "            color3f[] primvars:displayColor = [%s] (\n"
            '                interpolation = "%s"\n'
            "            )\n"
            "            rel material:binding = </Coral/Skins/Skin_%d>\n"
            "        }\n" % (i, "catmullClark" if surfaces[i][1] else "none", counts, indices, _triples(points),
                             _triples(_smooth_normals(points, faces)),
                             _triples(painted[i]) if i in painted else "(%.3g, %.3g, %.3g)" % tuple(colour[:3]),
                             "vertex" if i in painted else "constant", i))

    # Turned about the vertical, as a quaternion — one line rather than a
    # matrix for every colony.
    half = turn / 2.0
    orient = np.stack([np.cos(half), np.zeros_like(half),
                       np.zeros_like(half), np.sin(half)], axis=-1)

    return (
        "#usda 1.0\n"
        "(\n"
        '    doc = "Coral, grown rather than scanned. Metres, Z up."\n'
        '    defaultPrim = "Coral"\n'
        "    metersPerUnit = 1\n"
        '    upAxis = "Z"\n'
        ")\n\n"
        'def PointInstancer "Coral"\n'
        "{\n"
        "%s\n"
        "    point3f[] positions = [%s]\n"
        "    int[] protoIndices = [%s]\n"
        "    float3[] scales = [%s]\n"
        "    quath[] orientations = [%s]\n"
        "    rel prototypes = [%s]\n\n"
        '    def Scope "Grown"\n'
        "    {%s    }\n"
        "}\n" % (
            _skins(colours, kinds_of, forms=[f for f, _ in surfaces]),
            _triples(np.stack([x, y, z], axis=-1)),
            ", ".join(str(int(i)) for i in which),
            _triples(np.stack([scale, scale, scale], axis=-1)),
            ", ".join("(%.5g, %.5g, %.5g, %.5g)" % (w, a, b, c)
                      for w, a, b, c in orient),
            ", ".join("</Coral/Grown/Coral_%d>" % i for i in range(len(prototypes))),
            "".join(grown)))
