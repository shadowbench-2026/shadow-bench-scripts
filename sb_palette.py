"""Per-scene colour roles for the self-contained scenes (101-200).

Scenes 1-100 get the benchmark palette by construction: every body is created
with a ROLE, and `sb.check_scene()` refuses to let a scene through with more
than one blue primary.  Scenes 101-200 each build their own materials, and
they arrived in two broken states:

  * 101-136 kept the author's own literal colours - mid-grey floors, red and
    green props - which share no scheme with the rest of the benchmark;
  * 137-200 had been through a blanket pass that painted almost everything
    the SAME primary blue.  That is the worse failure.  Scene 170 is the
    feather-versus-rock scene and BOTH were blue; scene 176 is heavy-versus-
    light and both cubes were blue; scene 173's magnet poles were both blue;
    scene 168's puck was the same blue as the ice floor it slides on.  The
    whole point of those scenes is a contrast the colours had erased.

Snapping to the nearest hue cannot repair this, which is why the automatic
`fix_palette()` is off by default: hue tells you nothing about which body a
scene is ABOUT, and a hue guess once painted all three shell-game cups blue.
That is a per-scene fact, so it is written down per scene, here.

ROLES maps a scene id to {material-name-prefix: role}.  A prefix is matched
against the material name with any trailing `_12` or `.003` stripped, so one
entry covers a whole particle swarm (`Water_0` ... `Water_349`).

The roles are the benchmark's slots:

    primary        the one body (or one swarm) the scene is about   BLUE
    counterpart    what it is measured against                      ORANGE
    third/fourth   further referenced bodies                 AMBER / PURPLE
    scenery        rigs, walls, containers                     HUELESS GREY
    scenery_light      "    lighter variant
    receiver       the surface the shadows land on        LIGHT DESATURATED

A group listed nowhere falls back to `scenery`, which is always safe: it can
never invent a second primary.

ONE PRIMARY PER SCENE, counted per GROUP and not per object.  Scene 110 drops
a weight into 350 water spheres; that swarm is one body for this purpose.
`verify()` in sb_normalize enforces exactly one primary group per scene.

A scene mapped to None keeps its own colours because they carry the physics:
scene 129 is camouflage, where the object MUST match the floor it sits on, and
scene 135 is a silhouette against a backlit plane.
"""

ROLES = {
    # --- 101-120  granular and fluid: the swarm is usually the subject ----
    101: {"P": "primary", "GlassCup": "scenery_light", "FloorGray": "receiver"},
    102: {"Water": "primary", "StoneMat": "counterpart",
          "GlassCup": "scenery_light", "FloorGray": "receiver"},
    103: {"Sand": "primary", "Glass": "scenery_light", "FloorGray": "receiver"},
    104: {"P": "primary", "DamMat": "counterpart", "FloorGray": "receiver"},
    105: {"SnowBall": "primary", "TriggerRed": "counterpart",
          "FloorGray": "receiver"},
    106: {"Grain": "primary", "GlassFunnel": "scenery_light"},
    # The sieve: the two grain sizes ARE the comparison.
    107: {"Small": "primary", "Large": "counterpart", "Metal": "scenery",
          "FloorGray": "receiver"},
    # Buoyancy: the two blocks are the subject, the water is context.
    108: {"WoodBlock": "primary", "MetalBlock": "counterpart",
          "Water": "third", "TankGlass": "scenery_light",
          "FloorGray": "receiver"},
    109: {"Water": "primary", "Honey": "counterpart", "Glass": "scenery_light",
          "FloorGray": "receiver"},
    110: {"P": "primary", "LeadMat": "counterpart", "BasinMat": "scenery",
          "FloorGray": "receiver"},
    111: {"Sand": "primary", "WallStone": "counterpart",
          "FloorGray": "receiver"},
    112: {"Blue": "primary", "Red": "counterpart", "Glass": "scenery_light",
          "FloorGray": "receiver"},
    113: {"SandGrain": "primary", "FloorGray": "receiver"},
    114: {"Liquid": "primary", "MetalGate": "counterpart",
          "Glass": "scenery_light", "FloorGray": "receiver"},
    115: {"ParticleBlue": "primary", "PistonRed": "counterpart",
          "TroughMat": "scenery", "FloorGray": "receiver"},
    116: {"Sand": "primary", "ScrewMetal": "counterpart",
          "TroughGlass": "scenery_light"},
    117: {"PrimaryBlue": "primary", "MeasuredBodyOrange": "counterpart",
          "NeutralStructure": "scenery", "ReceiverSurface": "receiver"},
    # Granular friction: the ice box against the sand box.
    118: {"Mat_Box_Ice": "primary", "Mat_Box_Sand": "counterpart",
          "Sand": "third", "Ice": "scenery_light", "Trough": "scenery",
          "Floor": "receiver"},
    119: {"Lead": "primary", "Sand": "counterpart", "Glass": "scenery_light",
          "FloorGray": "receiver"},
    120: {"Liquid": "primary", "Glass": "scenery_light", "Tube": "scenery",
          "FloorGray": "receiver"},

    # --- 121-140  occlusion and hidden state ------------------------------
    121: {"CarRed": "primary", "TunnelMat": "scenery", "FloorGray": "receiver"},
    # The shell game: the ball is the subject, and the three cups must stay
    # identical TO EACH OTHER - which is exactly what a hue guess broke.
    122: {"BallRed": "primary", "CupMat": "scenery_light",
          "TableMat": "receiver"},
    123: {"BlueMat": "primary", "RedMat": "counterpart", "WallMat": "scenery",
          "FloorGray": "receiver"},
    124: {"BlueMat": "primary", "RedMat": "counterpart",
          "TunnelMat": "scenery", "FloorGray": "receiver"},
    125: {"YellowMat": "primary", "PillarMat": "scenery",
          "FloorGray": "receiver"},
    126: {"Metal": "primary", "WoodDark": "counterpart",
          "Wood": "scenery_light", "ScreenMat": "scenery",
          "FloorGray": "receiver"},
    127: {"BallRed": "primary", "FloorGray": "receiver"},
    128: {"ObjectMat": "primary", "BarrierMat": "scenery",
          "WallWhite": "scenery_light", "FloorDark": "receiver"},
    # Camouflage: the object MUST match its floor. Left alone.
    129: None,
    130: {"RedMat": "primary", "MirrorMat": "scenery_light",
          "FloorGray": "receiver"},
    131: {"LightMat": "primary", "HeavyMat": "counterpart",
          "FloorGray": "receiver"},
    132: {"HeavyMetal": "primary", "Cardboard": "counterpart",
          "FloorMat": "receiver"},
    133: {"BallRed": "primary", "FloorMat": "receiver"},
    134: {"CurtainMat": "primary", "FloorGray": "receiver"},
    # Silhouette: a black shape on a backlit plane. Deliberate.
    135: None,
    136: {"TargetChangingMat": "primary", "WallMat": "scenery",
          "FloorGray": "receiver"},
    137: {"BlueMat": "primary", "RedMat": "counterpart",
          "FloorGray": "receiver"},
    138: {"Mat": "primary", "ScreenBlue": "scenery", "FloorGray": "receiver"},
    139: {"MetalMat": "primary", "WoodMat": "counterpart",
          "FloorMat": "receiver"},
    140: {"GreenSubject": "primary", "BoxMat": "counterpart",
          "Metal": "scenery", "FloorMat": "receiver"},

    # --- 141-160  thresholds, near misses, counterfactuals ----------------
    141: {"BallRed": "primary", "BlockMat": "counterpart",
          "FloorGray": "receiver"},
    142: {"CarBlue": "primary", "GroundMat": "receiver"},
    143: {"BallGreen": "primary", "DoorMat": "counterpart",
          "PlatMat": "scenery"},
    144: {"BallMat": "primary", "HazardMat": "counterpart",
          "FloorMat": "receiver"},
    145: {"PurpleTrigger": "primary", "YellowBlock": "counterpart",
          "Stone": "scenery"},
    146: {"BlockRed": "primary", "WoodRamp": "scenery_light"},
    147: {"MetalHeavy": "primary", "RopeMat": "counterpart",
          "CeilingMat": "scenery"},
    148: {"CarBlue": "primary", "BarrierRed": "counterpart",
          "Asphalt": "receiver"},
    149: {"Lead": "primary", "Iron": "counterpart", "Ground": "receiver"},
    150: {"CharacterMat": "primary", "Stone_Goal": "counterpart",
          "Stone_Start": "scenery"},
    151: {"Mat": "primary", "FloorMat": "receiver"},
    152: {"Glass": "primary", "Floor": "receiver"},
    153: {"Steel": "primary", "Floor": "receiver"},
    154: {"PlasticBlue": "primary", "FloorMat": "receiver"},
    155: {"GhostMat": "primary", "BoxMat": "counterpart",
          "FloorMat": "receiver"},
    156: {"BallMat": "primary", "BrushedSteel": "counterpart",
          "Floor": "receiver"},
    157: {"Mat": "primary", "FloorGray": "receiver"},
    158: {"Mat": "primary", "FloorDark": "receiver"},
    159: {"GoldMat": "primary", "Mat": "counterpart", "FloorMat": "receiver"},
    160: {"BallRed": "primary", "DominoWhite": "counterpart",
          "FloorWood": "receiver"},

    # --- 161-180  material properties: nearly every one is A-versus-B -----
    # 161 arrived with ALL FOUR materials the same grey (0.8, 0.8, 0.8),
    # including the ones named Primary_Blue and MeasuredBody_Orange.
    161: {"Primary_Blue": "primary", "MeasuredBody_Orange": "counterpart",
          "StaticReference_NeutralG": "scenery",
          "ShadowReceiver_LightDesa": "receiver"},
    162: {"BallMat": "primary", "WallMat": "scenery"},
    163: {"ClothMatGreen": "primary", "ObjectMatRed": "counterpart",
          "ObjectMatBlue": "third", "FloorMat": "receiver"},
    164: {"GlassMat": "primary", "WoodMat": "counterpart", "Steel": "third",
          "FloorMat": "receiver"},
    165: {"IceMat": "primary", "MetalPlate": "counterpart"},
    166: {"SlimeGreen": "primary", "WallTeal": "counterpart",
          "FloorGray": "receiver"},
    167: {"VelcroBlack": "primary", "VelcroGrey": "counterpart",
          "FloorGray": "receiver"},
    # The puck was the same blue as the ice it slides on.
    168: {"PuckMat": "primary", "IceMat": "receiver"},
    169: {"WoodBlock": "primary", "SandpaperMat": "receiver"},
    # Feather versus rock: the entire scene. Both were blue.
    170: {"FeatherMat": "primary", "RockMat": "counterpart",
          "Ground": "receiver"},
    171: {"MetalChrome": "primary", "StairWood": "scenery_light"},
    172: {"LimeJello": "primary", "FloorMat": "receiver"},
    # Magnet poles have to be distinguishable. Both were blue.
    173: {"South_Blue": "primary", "North_Red": "counterpart",
          "Floor": "receiver"},
    174: {"Styrofoam": "primary", "PlasticMat": "counterpart",
          "Floor": "receiver"},
    175: {"Water": "primary", "PlasticCube": "counterpart",
          "WetPavement": "receiver"},
    # Heavy versus light: the entire scene. Both were blue.
    176: {"LeadMat": "primary", "CardboardMat": "counterpart",
          "Floor": "receiver"},
    177: {"SphereGlass": "primary", "HeavyLead": "counterpart",
          "RampMat": "scenery_light"},
    178: {"SteelCube": "primary", "MatPurple": "counterpart"},
    179: {"ChalkWhite": "primary", "Floor": "receiver"},
    # 180 is Ductile Bending (blueprint slot 180). The entry here used to
    # describe a PorosityAbsorption scene that is not in the blueprint.
    180: {"RodSteel": "primary", "LoadMass": "counterpart",
          "SupportSteel": "scenery", "FloorGrey": "receiver"},

    # --- 181-200  impossible physics --------------------------------------
    181: {"BallRed": "primary", "CeilingMat": "scenery",
          "GroundMat": "receiver"},
    182: {"BallNeon": "primary", "FloorMat": "receiver"},
    183: {"ElectricPurple": "primary", "GridFloor": "receiver"},
    184: {"SphereRed": "primary", "WallGreen": "counterpart"},
    185: {"GoldMat": "primary", "FloorGrey": "receiver"},
    186: {"RubyRed": "primary", "FloorGrey": "receiver"},
    187: {"GoldMat": "primary", "WandBlack": "counterpart",
          "FloorGrey": "receiver"},
    188: {"FabricBlue": "primary", "BarGrey": "scenery",
          "FloorGrey": "receiver"},
    189: {"FrozenWater": "primary", "GreyFloor": "receiver"},
    # The sphere casts no shadow; it must still read as the subject.
    190: {"SolidRed": "primary", "ReferenceOrange": "counterpart",
          "GreyFloor": "receiver"},
    # The block is the subject; its fake shadow is kept dark by KEEP below.
    191: {"SolidBlue": "primary", "GreyFloor": "receiver"},
    # 192 is Non-Euclidean (blueprint slot 192). It used to build an
    # ImpossibleShadow scene, which is not in the blueprint and duplicated
    # slot 190 (Shadowless).
    192: {"RodPrimary": "primary", "BoxShell": "counterpart",
          "RefRod": "third", "FloorGrey": "receiver"},
    193: {"BlueGlass": "primary", "Floor": "receiver"},
    194: {"ChromeWheel": "primary", "DarkStand": "scenery"},
    195: {"RedSilk": "primary", "PolishedSteel": "scenery_light",
          "GroundGrey": "receiver"},
    196: {"BalloonLatex": "primary", "FloorGrey": "receiver"},
    197: {"CastIron": "primary", "FloorGrey": "receiver"},
    198: {"BrownWood": "primary", "Smoke": "scenery_light",
          "StoneFloor": "receiver"},
    199: {"RubberRed": "primary", "FloorGrey": "receiver"},
    200: {"ChromeGlitch": "primary", "FloorGrey": "receiver"},
}

# Materials that keep their own colour even inside a mapped scene, because
# the colour carries the physics rather than a role.
KEEP = {
    191: ["ShadowBlack"],      # the fake shadow must stay shadow-coloured
}
