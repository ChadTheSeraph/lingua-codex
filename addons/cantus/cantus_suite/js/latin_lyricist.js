/* ==========================================================================
   Cantus Codex — Latin Lyricist, Media Analyzer & Lingua Codex Builder
   ========================================================================== */
(function (root) {
  "use strict";

  const Suite = (root.CantusSuite = root.CantusSuite || {});

  const MOODS = [
    { id: "triumph", label: "Triumph", latin: "Victoria", emoji: "⚔️", genres: { epic: 45, roman: 35, metal: 20 }, scale: "dorian", bpm: 122 },
    { id: "sacred", label: "Sacred Mystery", latin: "Mysterium Sacrum", emoji: "🕯️", genres: { gregorian: 55, ambient: 25, baroque: 20 }, scale: "dorian", bpm: 80 },
    { id: "nocturne", label: "Nocturne", latin: "Nox Aeterna", emoji: "🌙", genres: { synthwave: 45, lofi: 30, ambient: 25 }, scale: "aeolian", bpm: 98 },
    { id: "storm", label: "Storm & Fury", latin: "Tempestas", emoji: "⚡", genres: { metal: 40, epic: 35, trap: 25 }, scale: "harmonic_minor", bpm: 136 },
    { id: "dawn", label: "Dawn & Hope", latin: "Aurora", emoji: "✨", genres: { ambient: 35, gregorian: 30, house: 35 }, scale: "lydian", bpm: 112 },
    { id: "longing", label: "Love & Longing", latin: "Desiderium", emoji: "🌊", genres: { bossanova: 40, lofi: 35, roman: 25 }, scale: "aeolian", bpm: 94 },
    { id: "stoic", label: "Stoic Resolve", latin: "Constantia", emoji: "🏛️", genres: { roman: 45, gregorian: 30, synthwave: 25 }, scale: "phrygian", bpm: 106 },
    { id: "celebration", label: "Celebration", latin: "Gaudium", emoji: "🔥", genres: { afrolatin: 45, house: 35, bossanova: 20 }, scale: "mixolydian", bpm: 118 },
    { id: "nature", label: "Forest & Rain", latin: "Silva et Pluvia", emoji: "🌿", genres: { lofi: 45, ambient: 35, roman: 20 }, scale: "dorian", bpm: 84 },
    { id: "cosmic", label: "Cosmic Awe", latin: "Astralis", emoji: "🌌", genres: { synthwave: 40, ambient: 35, gregorian: 25 }, scale: "lydian", bpm: 108 }
  ];

  const EMOJIS = ["🔥", "🌊", "🌙", "⚔️", "🌿", "✨", "🕯️", "🌧️", "🏛️", "⚡"];

  const EMOJI_CONCEPTS = {
    "🔥": { words: ["ignis", "flamma", "ardor"], theme: "storm" },
    "🌊": { words: ["mare", "unda", "fluctus"], theme: "longing" },
    "🌙": { words: ["luna", "nox", "umbra"], theme: "nocturne" },
    "⚔️": { words: ["gladius", "virtus", "victoria"], theme: "triumph" },
    "🌿": { words: ["silva", "terra", "ver"], theme: "nature" },
    "✨": { words: ["lux", "aurora", "splendor"], theme: "dawn" },
    "🕯️": { words: ["candelabrum", "templum", "prex"], theme: "sacred" },
    "🌧️": { words: ["pluvia", "imber", "nubes"], theme: "nature" },
    "🏛️": { words: ["Roma", "columna", "fatum"], theme: "stoic" },
    "⚡": { words: ["fulmen", "tempestas", "tonitrus"], theme: "storm" }
  };

  // Curated English -> Latin Concept Dictionary (~180 concepts)
  const CONCEPT_MAP = {
    fire: { la: "ignis", gen: "ignis", pos: "n. 3rd", en: "fire", theme: "storm" },
    flame: { la: "flamma", gen: "flammae", pos: "n. 1st", en: "flame", theme: "triumph" },
    light: { la: "lux", gen: "lucis", pos: "n. 3rd", en: "light", theme: "dawn" },
    neon: { la: "lux nova", gen: "lucis novae", pos: "phr.", en: "new/neon light", theme: "cosmic" },
    sun: { la: "sol", gen: "solis", pos: "n. 3rd", en: "sun", theme: "dawn" },
    dawn: { la: "aurora", gen: "aurorae", pos: "n. 1st", en: "dawn", theme: "dawn" },
    morning: { la: "mane", gen: "mane", pos: "adv./n.", en: "morning", theme: "dawn" },
    night: { la: "nox", gen: "noctis", pos: "n. 3rd", en: "night", theme: "nocturne" },
    midnight: { la: "media nox", gen: "mediae noctis", pos: "phr.", en: "midnight", theme: "nocturne" },
    moon: { la: "luna", gen: "lunae", pos: "n. 1st", en: "moon", theme: "nocturne" },
    star: { la: "stella", gen: "stellae", pos: "n. 1st", en: "star", theme: "cosmic" },
    stars: { la: "astra", gen: "astrorum", pos: "n. 2nd pl.", en: "stars / constellations", theme: "cosmic" },
    sky: { la: "caelum", gen: "caeli", pos: "n. 2nd", en: "sky / heaven", theme: "cosmic" },
    heaven: { la: "caelum", gen: "caeli", pos: "n. 2nd", en: "heaven", theme: "sacred" },
    rain: { la: "pluvia", gen: "pluviae", pos: "n. 1st", en: "rain", theme: "nature" },
    storm: { la: "tempestas", gen: "tempestatis", pos: "n. 3rd", en: "storm", theme: "storm" },
    thunder: { la: "tonitrus", gen: "tonitrus", pos: "n. 4th", en: "thunder", theme: "storm" },
    lightning: { la: "fulmen", gen: "fulminis", pos: "n. 3rd", en: "lightning", theme: "storm" },
    wind: { la: "ventus", gen: "venti", pos: "n. 2nd", en: "wind", theme: "nature" },
    sea: { la: "mare", gen: "maris", pos: "n. 3rd", en: "sea", theme: "longing" },
    ocean: { la: "oceanus", gen: "oceani", pos: "n. 2nd", en: "ocean", theme: "longing" },
    wave: { la: "unda", gen: "undae", pos: "n. 1st", en: "wave", theme: "longing" },
    river: { la: "flumen", gen: "fluminis", pos: "n. 3rd", en: "river", theme: "nature" },
    forest: { la: "silva", gen: "silvae", pos: "n. 1st", en: "forest", theme: "nature" },
    tree: { la: "arbor", gen: "arboris", pos: "n. 3rd", en: "tree", theme: "nature" },
    earth: { la: "terra", gen: "terrae", pos: "n. 1st", en: "earth / land", theme: "nature" },
    mountain: { la: "mons", gen: "montis", pos: "n. 3rd", en: "mountain", theme: "stoic" },
    stone: { la: "lapis", gen: "lapidis", pos: "n. 3rd", en: "stone", theme: "stoic" },
    marble: { la: "marmor", gen: "marmoris", pos: "n. 3rd", en: "marble", theme: "stoic" },
    gold: { la: "aurum", gen: "auri", pos: "n. 2nd", en: "gold", theme: "triumph" },
    silver: { la: "argentum", gen: "argenti", pos: "n. 2nd", en: "silver", theme: "nocturne" },
    iron: { la: "ferrum", gen: "ferri", pos: "n. 2nd", en: "iron / blade", theme: "storm" },
    crown: { la: "corona", gen: "coronae", pos: "n. 1st", en: "crown", theme: "triumph" },
    sword: { la: "gladius", gen: "gladii", pos: "n. 2nd", en: "sword", theme: "triumph" },
    shield: { la: "scutum", gen: "scuti", pos: "n. 2nd", en: "shield", theme: "stoic" },
    battle: { la: "bellum", gen: "belli", pos: "n. 2nd", en: "battle / war", theme: "storm" },
    victory: { la: "victoria", gen: "victoriae", pos: "n. 1st", en: "victory", theme: "triumph" },
    triumph: { la: "triumphus", gen: "triumphi", pos: "n. 2nd", en: "triumph", theme: "triumph" },
    glory: { la: "gloria", gen: "gloriae", pos: "n. 1st", en: "glory", theme: "triumph" },
    courage: { la: "virtus", gen: "virtutis", pos: "n. 3rd", en: "courage / virtue", theme: "stoic" },
    strength: { la: "fortitudo", gen: "fortitudinis", pos: "n. 3rd", en: "strength", theme: "stoic" },
    hope: { la: "spes", gen: "spei", pos: "n. 5th", en: "hope", theme: "dawn" },
    peace: { la: "pax", gen: "pacis", pos: "n. 3rd", en: "peace", theme: "sacred" },
    love: { la: "amor", gen: "amoris", pos: "n. 3rd", en: "love", theme: "longing" },
    heart: { la: "cor", gen: "cordis", pos: "n. 3rd", en: "heart", theme: "longing" },
    soul: { la: "anima", gen: "animae", pos: "n. 1st", en: "soul / breath", theme: "sacred" },
    spirit: { la: "spiritus", gen: "spiritus", pos: "n. 4th", en: "spirit", theme: "sacred" },
    mind: { la: "mens", gen: "mentis", pos: "n. 3rd", en: "mind", theme: "stoic" },
    dream: { la: "somnium", gen: "somnii", pos: "n. 2nd", en: "dream", theme: "nocturne" },
    memory: { la: "memoria", gen: "memoriae", pos: "n. 1st", en: "memory", theme: "longing" },
    time: { la: "tempus", gen: "temporis", pos: "n. 3rd", en: "time", theme: "stoic" },
    eternity: { la: "aeternitas", gen: "aeternitatis", pos: "n. 3rd", en: "eternity", theme: "cosmic" },
    shadow: { la: "umbra", gen: "umbrae", pos: "n. 1st", en: "shadow", theme: "nocturne" },
    darkness: { la: "tenebrae", gen: "tenebrarum", pos: "n. 1st pl.", en: "darkness", theme: "nocturne" },
    silence: { la: "silentium", gen: "silentii", pos: "n. 2nd", en: "silence", theme: "sacred" },
    voice: { la: "vox", gen: "vocis", pos: "n. 3rd", en: "voice", theme: "sacred" },
    song: { la: "carmen", gen: "carminis", pos: "n. 3rd", en: "song / poem", theme: "celebration" },
    music: { la: "musica", gen: "musicae", pos: "n. 1st", en: "music", theme: "celebration" },
    dance: { la: "saltatio", gen: "saltationis", pos: "n. 3rd", en: "dance", theme: "celebration" },
    joy: { la: "gaudium", gen: "gaudii", pos: "n. 2nd", en: "joy", theme: "celebration" },
    wine: { la: "vinum", gen: "vini", pos: "n. 2nd", en: "wine", theme: "celebration" },
    city: { la: "urbs", gen: "urbis", pos: "n. 3rd", en: "city", theme: "stoic" },
    rome: { la: "Roma", gen: "Romae", pos: "n. 1st", en: "Rome", theme: "stoic" },
    temple: { la: "templum", gen: "templi", pos: "n. 2nd", en: "temple", theme: "sacred" },
    road: { la: "via", gen: "viae", pos: "n. 1st", en: "road / path", theme: "dawn" },
    home: { la: "domus", gen: "domus", pos: "n. 4th", en: "home", theme: "longing" },
    freedom: { la: "libertas", gen: "libertatis", pos: "n. 3rd", en: "freedom", theme: "triumph" },
    truth: { la: "veritas", gen: "veritatis", pos: "n. 3rd", en: "truth", theme: "sacred" },
    wisdom: { la: "sapientia", gen: "sapientiae", pos: "n. 1st", en: "wisdom", theme: "stoic" },
    fate: { la: "fatum", gen: "fati", pos: "n. 2nd", en: "fate / destiny", theme: "stoic" },
    destiny: { la: "fatum", gen: "fati", pos: "n. 2nd", en: "destiny", theme: "triumph" },
    friend: { la: "amicus", gen: "amici", pos: "n. 2nd", en: "friend", theme: "celebration" },
    king: { la: "rex", gen: "regis", pos: "n. 3rd", en: "king", theme: "triumph" },
    queen: { la: "regina", gen: "reginae", pos: "n. 1st", en: "queen", theme: "triumph" },
    winter: { la: "hiems", gen: "hiemis", pos: "n. 3rd", en: "winter", theme: "nocturne" },
    spring: { la: "ver", gen: "veris", pos: "n. 3rd", en: "spring", theme: "dawn" },
    summer: { la: "aestas", gen: "aestatis", pos: "n. 3rd", en: "summer", theme: "celebration" },
    autumn: { la: "autumnus", gen: "autumni", pos: "n. 2nd", en: "autumn", theme: "nature" },
    blood: { la: "sanguis", gen: "sanguinis", pos: "n. 3rd", en: "blood", theme: "storm" },
    tears: { la: "lacrimae", gen: "lacrimarum", pos: "n. 1st pl.", en: "tears", theme: "longing" },
    pain: { la: "dolor", gen: "doloris", pos: "n. 3rd", en: "sorrow / pain", theme: "longing" },
    fear: { la: "timor", gen: "timoris", pos: "n. 3rd", en: "fear", theme: "storm" },
    machine: { la: "machina", gen: "machinae", pos: "n. 1st", en: "machine / engine", theme: "cosmic" },
    future: { la: "futurum", gen: "futuri", pos: "n. 2nd", en: "the future", theme: "cosmic" },
    code: { la: "codex", gen: "codicis", pos: "n. 3rd", en: "codex / manuscript", theme: "stoic" },
    rise: { la: "surgit", gen: "surgere", pos: "v. 3rd", en: "rises", theme: "dawn" },
    burn: { la: "ardet", gen: "ardere", pos: "v. 2nd", en: "burns", theme: "storm" },
    shine: { la: "fulget", gen: "fulgere", pos: "v. 2nd", en: "shines", theme: "dawn" },
    sing: { la: "cantat", gen: "cantare", pos: "v. 1st", en: "sings", theme: "celebration" },
    remember: { la: "meminit", gen: "meminisse", pos: "v. perf.", en: "remembers", theme: "longing" },
    conquer: { la: "vincit", gen: "vincere", pos: "v. 3rd", en: "conquers", theme: "triumph" },
    endure: { la: "durat", gen: "durare", pos: "v. 1st", en: "endures", theme: "stoic" },
    fly: { la: "volat", gen: "volare", pos: "v. 1st", en: "flies", theme: "cosmic" },
    fall: { la: "cadit", gen: "cadere", pos: "v. 3rd", en: "falls", theme: "nature" },
    love_v: { la: "amat", gen: "amare", pos: "v. 1st", en: "loves", theme: "longing" }
  };

  // Word-level Lexicon for interactive word inspector
  const WORD_GLOSS = {
    lux: { en: "light", gram: "Nom. sg. f. (lux, lucis)", note: "Classical: looks (hard c)" },
    lucis: { en: "of light", gram: "Gen. sg. f.", note: "Source or belonging" },
    nox: { en: "night", gram: "Nom. sg. f. (nox, noctis)", note: "Time of mystery" },
    noctis: { en: "of night", gram: "Gen. sg. f.", note: "Classical: NOK-tis" },
    umbra: { en: "shadow", gram: "Nom./Abl. sg. f.", note: "Also shade or ghost" },
    umbrae: { en: "shadows / of shadow", gram: "Nom. pl. / Gen. sg.", note: "Classical AE = 'eye'" },
    stella: { en: "star", gram: "Nom. sg. f.", note: "Celestial guide" },
    astra: { en: "stars / constellations", gram: "Nom./Acc. pl. n.", note: "Greek-derived poetic plural" },
    caelum: { en: "sky / heaven", gram: "Nom./Acc. sg. n.", note: "Classical: KAI-loom" },
    caeli: { en: "of heaven / skies", gram: "Gen. sg. n.", note: "Classical: KAI-lee" },
    ignis: { en: "fire", gram: "Nom./Gen. sg. m.", note: "Vital or destructive flame" },
    flamma: { en: "flame", gram: "Nom./Abl. sg. f.", note: "Bright burning fire" },
    mare: { en: "sea", gram: "Nom./Acc. sg. n.", note: "Boundless ocean" },
    unda: { en: "wave", gram: "Nom./Abl. sg. f.", note: "Poetic word for water/wave" },
    ventus: { en: "wind", gram: "Nom. sg. m.", note: "Classical: WEN-toos" },
    pluvia: { en: "rain", gram: "Nom. sg. f.", note: "Gentle or steady rain" },
    tempestas: { en: "storm / season", gram: "Nom. sg. f.", note: "Fierce tempest" },
    fulmen: { en: "thunderbolt", gram: "Nom./Acc. sg. n.", note: "Jupiter's lightning" },
    aurora: { en: "dawn", gram: "Nom./Abl. sg. f.", note: "First light of morning" },
    sol: { en: "sun", gram: "Nom. sg. m.", note: "Invincible sun" },
    luna: { en: "moon", gram: "Nom./Abl. sg. f.", note: "Night luminary" },
    cor: { en: "heart", gram: "Nom./Acc. sg. n.", note: "Seat of courage and emotion" },
    anima: { en: "soul / breath", gram: "Nom. sg. f.", note: "Living spirit" },
    mens: { en: "mind / reason", gram: "Nom. sg. f.", note: "Stoic clarity" },
    virtus: { en: "courage / excellence", gram: "Nom. sg. f.", note: "Classical: WEER-toos" },
    gloria: { en: "glory / renown", gram: "Nom. sg. f.", note: "Enduring honor" },
    victoria: { en: "victory", gram: "Nom. sg. f.", note: "Classical: wik-TOH-ree-ah" },
    pax: { en: "peace", gram: "Nom. sg. f.", note: "Harmony and rest" },
    amor: { en: "love", gram: "Nom. sg. m.", note: "Deep affection or devotion" },
    spes: { en: "hope", gram: "Nom./Acc. sg. f.", note: "Fifth declension" },
    fatum: { en: "fate / spoken destiny", gram: "Nom./Acc. sg. n.", note: "From fari (to speak)" },
    tempus: { en: "time", gram: "Nom./Acc. sg. n.", note: "Passing hours" },
    aeternum: { en: "eternal / forever", gram: "Adj. / Adv.", note: "Classical: ai-TER-noom" },
    cantus: { en: "song / chant", gram: "Nom. sg. m.", note: "Classical: KAHN-toos" },
    carmen: { en: "song / poem / spell", gram: "Nom./Acc. sg. n.", note: "Classical: KAR-men" },
    vox: { en: "voice", gram: "Nom. sg. f.", note: "Classical: WOHKS" },
    silentium: { en: "silence", gram: "Nom./Acc. sg. n.", note: "Sacred stillness" },
    surgit: { en: "rises", gram: "3rd sg. pres. ind.", note: "From surgere" },
    fulget: { en: "shines / flashes", gram: "3rd sg. pres. ind.", note: "From fulgere" },
    ardet: { en: "burns / glows", gram: "3rd sg. pres. ind.", note: "From ardere" },
    vincit: { en: "conquers", gram: "3rd sg. pres. ind.", note: "Classical: WEEN-kit" },
    manet: { en: "remains / endures", gram: "3rd sg. pres. ind.", note: "From manere" },
    cantat: { en: "sings", gram: "3rd sg. pres. ind.", note: "Classical: KAHN-tat" },
    resonat: { en: "resounds / echoes", gram: "3rd sg. pres. ind.", note: "From resonare" },
    imperium: { en: "command / empire", gram: "Nom./Acc. sg. n.", note: "Sovereign power" },
    roma: { en: "Rome", gram: "Nom. sg. f.", note: "The Eternal City" },
    urbs: { en: "city", gram: "Nom. sg. f.", note: "Walled city" },
    via: { en: "way / road", gram: "Nom. sg. f.", note: "Classical: WEE-ah" },
    libertas: { en: "freedom", gram: "Nom. sg. f.", note: "Civic and inner liberty" },
    veritas: { en: "truth", gram: "Nom. sg. f.", note: "Classical: WEH-ree-tahs" },
    silva: { en: "forest", gram: "Nom. sg. f.", note: "Classical: SEEL-wah" },
    terra: { en: "earth / ground", gram: "Nom. sg. f.", note: "Mortal earth" },
    aurum: { en: "gold", gram: "Nom./Acc. sg. n.", note: "Classical: OW-room" },
    ferrum: { en: "iron / steel", gram: "Nom./Acc. sg. n.", note: "Strength of arms" },
    somnium: { en: "dream", gram: "Nom./Acc. sg. n.", note: "Vision in sleep" },
    memoria: { en: "memory", gram: "Nom. sg. f.", note: "Enduring remembrance" },
    machina: { en: "engine / machine", gram: "Nom. sg. f.", note: "Classical: MAH-khee-nah" },
    codex: { en: "book / manuscript", gram: "Nom. sg. m.", note: "Classical: KOH-deks" },
    per: { en: "through / by means of", gram: "Prep. + Acc.", note: "Channel or instrument" },
    in: { en: "in / into", gram: "Prep. + Abl./Acc.", note: "Location or transformation" },
    cum: { en: "with", gram: "Prep. + Abl.", note: "Classical: KOOM" },
    sine: { en: "without", gram: "Prep. + Abl.", note: "Absence" },
    semper: { en: "always", gram: "Adverb", note: "Unceasingly" },
    nunc: { en: "now", gram: "Adverb", note: "Classical: NOONK" },
    ecce: { en: "behold!", gram: "Interjection", note: "Classical: EK-keh" },
    ave: { en: "hail!", gram: "Imperative", note: "Classical: AH-weh" },
    gloriae: { en: "of/to glory", gram: "Gen./Dat. sg. f.", note: "Dative or genitive" },
    gaudium: { en: "joy", gram: "Nom./Acc. sg. n.", note: "Classical: GOW-dee-oom" },
    dolor: { en: "grief / ache", gram: "Nom. sg. m.", note: "Deep sorrow" },
    lacrimae: { en: "tears", gram: "Nom. pl. f.", note: "Classical: LAH-kree-mai" }
  };

  // Poetic Theme Banks across 4 Registers
  const THEME_VERSES = {
    triumph: [
      { la: "Surge per umbras, animus invictus,", en: "Rise through the shadows, unconquered spirit," },
      { la: "Gladius lucis in nocte fulget.", en: "The sword of light flashes in the night." },
      { la: "Non cadit virtus, sed ad astra tendit,", en: "Courage does not fall, but reaches toward the stars," },
      { la: "Gloria manet ultra ferrum et tempus.", en: "Glory endures beyond iron and time." },
      { la: "Ecce corona ex labore nata,", en: "Behold the crown born from struggle," },
      { la: "Victoria nostra per saecula cantat.", en: "Our victory sings through the ages." },
      { la: "Signa tolluntur super arces altas,", en: "The banners are raised above the high citadels," },
      { la: "Clamor legionum caelum ipsum tangit.", en: "The cry of the legions touches heaven itself." },
      { la: "Virtute et fide iter aperimus,", en: "By courage and faith we open the road," },
      { la: "Regnum honoris numquam interibit.", en: "The kingdom of honor shall never perish." },
      { la: "Fortes in proelio, clari in pace,", en: "Steadfast in battle, radiant in peace," },
      { la: "Nomen aeternum in marmore scribitur.", en: "An eternal name is carved in marble." }
    ],
    sacred: [
      { la: "In silentio templi, lux aeterna manet,", en: "In the silence of the temple, eternal light abides," },
      { la: "Vox caeli lenis animas vocat.", en: "The gentle voice of heaven calls our souls." },
      { la: "Per tenebras mundi, pax alta descendit,", en: "Through the darkness of the world, deep peace descends," },
      { la: "Spiritus verus in cordibus ardet.", en: "True spirit burns within our hearts." },
      { la: "Mysterium sacrum sine fine resonat,", en: "The sacred mystery resounds without end," },
      { la: "Amen in cantu noctis et diei.", en: "Amen in the chant of night and day." },
      { la: "Sub fornice alta, preces ascendunt,", en: "Beneath the lofty vault, our prayers ascend," },
      { la: "Candelabrum aureum umbras pellit.", en: "The golden lamp drives away the shadows." },
      { la: "Custodi nos, Domine temporum omnium,", en: "Guard us, Lord of all ages," },
      { la: "In corde puro veritas habitat.", en: "Truth dwells within a pure heart." },
      { la: "Cantate hymnum sapientiae antiquae,", en: "Sing a hymn to ancient wisdom," },
      { la: "Gratia caelestis terras illuminat.", en: "Heavenly grace illuminates the earth." }
    ],
    nocturne: [
      { la: "Sub luna argentea, urbs vetus dormit,", en: "Beneath the silver moon, the ancient city sleeps," },
      { la: "Umbrae longae per marmora currunt.", en: "Long shadows glide across the marble." },
      { la: "Somnium noctis in aere tremit,", en: "The dream of night trembles in the air," },
      { la: "Lucerna sola in fenestra vigilat.", en: "A lone lantern keeps watch in the window." },
      { la: "Astra tacita viam secretam monstrant,", en: "Silent stars reveal the secret road," },
      { la: "Nox alta memoriam dulcem custodit.", en: "Deep night guards the sweet memory." },
      { la: "Per vias lapideas silentium regnat,", en: "Along the stone streets silence reigns," },
      { la: "Ventus nocturnus columnis susurrat.", en: "The night wind whispers to the columns." },
      { la: "In speculo aquae luna resplendet,", en: "In the mirror of water the moon shines bright," },
      { la: "Tempus quiescit sub pallio noctis.", en: "Time rests beneath the cloak of night." },
      { la: "Cor vigilans carmen antiquum audit,", en: "A watchful heart hears the ancient song," },
      { la: "Usque ad auroram fidelis manet.", en: "And remains faithful until the dawn." }
    ],
    storm: [
      { la: "Caelum nigrescit, tonitrus gravis mugit,", en: "The sky grows dark, heavy thunder roars," },
      { la: "Fulmen ardens super montes cadit.", en: "Blazing lightning strikes above the mountains." },
      { la: "Ventus ferox undas maris tollit,", en: "Fierce wind lifts the waves of the sea," },
      { la: "Sed mens fortis in tempestate stat.", en: "Yet a strong mind stands firm in the storm." },
      { la: "Ignis et imber terras renovant,", en: "Fire and rainstorm renew the lands," },
      { la: "Post proelium caeli, claritas redit.", en: "After the battle of the skies, clarity returns." },
      { la: "Nubes obscurae solem operiunt,", en: "Dark clouds veil the sun," },
      { la: "Terra tremit sub pedibus nostris.", en: "The earth trembles beneath our feet." },
      { la: "Non cedimus ventis, non timemus noctem,", en: "We yield not to the winds, we fear not the night," },
      { la: "Flamma spei in procella vivit.", en: "The flame of hope lives within the gale." },
      { la: "Rupes antiqua fluctus frangit,", en: "The ancient cliff breaks the crashing waves," },
      { la: "Et ex tumultu pax vera nascitur.", en: "And out of tumult true peace is born." }
    ],
    dawn: [
      { la: "Aurora rosea portas noctis aperit,", en: "Rosy dawn opens the gates of night," },
      { la: "Sol novus super colles aureos surgit.", en: "A new sun rises above golden hills." },
      { la: "Spes viva in omni corde renascitur,", en: "Living hope is reborn in every heart," },
      { la: "Via clara ante pedes nostros patet.", en: "A bright path opens before our feet." },
      { la: "Veritas lucis tenebras dissipat,", en: "The truth of light scatters the shadows," },
      { la: "Mane serenum carmen novum incipit.", en: "The serene morning begins a new song." },
      { la: "Radii aurei templa vetusta tangunt,", en: "Golden rays touch the ancient temples," },
      { la: "Vita renovata per orbem cantat.", en: "Renewed life sings across the world." },
      { la: "Nox fugit longe, dies victor adest,", en: "Night flees afar, victorious day is here," },
      { la: "In lumine puro animus gaudet.", en: "In pure light the spirit rejoices." },
      { la: "Fons clarus aquae sub sole micat,", en: "A clear spring of water gleams beneath the sun," },
      { la: "Pax aurea saeculum novum coronat.", en: "Golden peace crowns a new age." }
    ],
    stoic: [
      { la: "Stat mens immota sicut rupes in mari,", en: "The mind stands unmoved like a cliff in the sea," },
      { la: "Fatum non timet qui se ipsum regit.", en: "Who rules himself fears not fate." },
      { la: "Tempus fugit, sed virtus nostra manet,", en: "Time flees, yet our virtue remains," },
      { la: "Sapientia veram libertatem parit.", en: "Wisdom brings forth true freedom." },
      { la: "In labore duro, fortitudo crescit,", en: "In hard labor, inner strength grows," },
      { la: "Pax animi est regnum maximum.", en: "Peace of mind is the greatest kingdom." },
      { la: "Sustine et abstine in omni fortuna,", en: "Endure and master thyself in every fortune," },
      { la: "Ratio clara viam rectam ostendit.", en: "Clear reason reveals the straight path." },
      { la: "Quidquid accidit, animus paratus est,", en: "Whatever befalls, the spirit is prepared," },
      { la: "Ex cinere doloris robur surgit.", en: "From the ash of sorrow rises strength." },
      { la: "Columna marmorea per annos durat,", en: "The marble pillar endures through the years," },
      { la: "Sic veritas in mente sapientis.", en: "So stands truth in the mind of the wise." }
    ],
    longing: [
      { la: "Undae maris nomen tuum susurrant,", en: "The waves of the sea whisper your name," },
      { la: "Cor meum trans distantias te quaerit.", en: "My heart seeks you across the distances." },
      { la: "Lacrimae cadunt sicut pluvia vespere,", en: "Tears fall like evening rain," },
      { la: "Memoria tua numquam ex animo fugit.", en: "Your memory never flees from my soul." },
      { la: "Amor fidelis ultra tempus durat,", en: "Faithful love endures beyond time," },
      { la: "Domus mea ubicumque es tu manet.", en: "My home remains wherever you are." }
    ],
    celebration: [
      { la: "Cantate omnes, gaudium iam adest!", en: "Sing everyone, joy is already here!" },
      { la: "Ignis laetitiae in circulo saltat.", en: "The fire of gladness dances in the circle." },
      { la: "Vinum et musica corda coniungunt,", en: "Wine and music unite our hearts," },
      { la: "Rhythmus vitae per noctem resonat.", en: "The rhythm of life echoes through the night." },
      { la: "Amici veri sub stellis celebrant,", en: "True friends celebrate beneath the stars," },
      { la: "Hodie vivimus, hodie cantamus!", en: "Today we live, today we sing!" }
    ],
    nature: [
      { la: "Pluvia lenis folia silvae lavat,", en: "Gentle rain washes the leaves of the forest," },
      { la: "Flumen antiquum ad mare currit.", en: "The ancient river runs toward the sea." },
      { la: "Terra mater spiritum viridem dat,", en: "Mother earth breathes forth green spirit," },
      { la: "Ventus inter arbores carmen texit.", en: "The wind weaves a song among the trees." },
      { la: "Sub umbra montis, anima respirat,", en: "Beneath the mountain's shade, the soul breathes," },
      { la: "Natura tacita nos docet pacem.", en: "Quiet nature teaches us peace." }
    ],
    cosmic: [
      { la: "Trans astra alta, machina lucis volat,", en: "Beyond high stars, the engine of light flies," },
      { la: "Lux nova per spatium infinitum pulsat.", en: "Neon light pulses through boundless space." },
      { la: "Codex caelestis numeris aureis scriptus,", en: "A celestial codex written in golden numbers," },
      { la: "Aeternitas vocat ex orbe remoto.", en: "Eternity calls from a distant world." },
      { la: "Futurum surgit ex antiqua radice,", en: "The future rises from an ancient root," },
      { la: "Cantus stellarum numquam silet.", en: "The song of the stars never falls silent." }
    ]
  };

  function toClassicalPronunciation(latinText) {
    return latinText
      .replace(/ae/gi, "AI")
      .replace(/oe/gi, "OI")
      .replace(/au/gi, "OW")
      .replace(/qu/gi, "kw")
      .replace(/c([eiy])/gi, "k$1")
      .replace(/c/gi, "k")
      .replace(/\bv/gi, "w")
      .replace(/([a-z])v([aeiou])/gi, "$1w$2")
      .replace(/gn/gi, "ngn")
      .replace(/ti([aeiou])/gi, "tee$1");
  }

  function toEcclesiasticalPronunciation(latinText) {
    return latinText
      .replace(/ae|oe/gi, "eh")
      .replace(/c([ei])/gi, "ch$1")
      .replace(/c/gi, "k")
      .replace(/g([ei])/gi, "j$1")
      .replace(/gn/gi, "ny")
      .replace(/ti([aeiou])/gi, "tsee$1");
  }

  function toSpeechPhonetic(latinText) {
    return (latinText || "")
      .replace(/ae/gi, "eye")
      .replace(/oe/gi, "oy")
      .replace(/au/gi, "ow")
      .replace(/qu/gi, "kw")
      .replace(/ch/gi, "k")
      .replace(/ph/gi, "f")
      .replace(/c([eiy])/gi, "k$1")
      .replace(/c/gi, "k")
      .replace(/\bv/gi, "w")
      .replace(/([aeiou])v([aeiou])/gi, "$1w$2")
      .replace(/gn/gi, "ngn")
      .replace(/ti([aeiou])/gi, "tee$1")
      .replace(/j/gi, "y");
  }

  function extractVowels(latinText) {
    const matches = (latinText || "").toLowerCase().match(/[aeiou]/g);
    return matches && matches.length ? matches.slice(0, 12) : ["a", "e", "o", "u"];
  }

  function syllabifyLatinLine(latinText, pronMode) {
    const words = (latinText || "").toLowerCase().replace(/[^a-z\s]/g, " ").trim().split(/\s+/).filter(Boolean);
    const syllables = [];

    words.forEach((rawWord) => {
      let w = rawWord;
      if (pronMode === "ecclesiastical") {
        w = w.replace(/ae|oe/g, "e").replace(/c([ei])/g, "ch$1").replace(/ti([aeiou])/g, "ts$1");
      } else {
        w = w.replace(/c/g, "k").replace(/\bv/g, "w").replace(/([aeiou])v([aeiou])/g, "$1w$2").replace(/qu/g, "kw");
      }

      // Split into syllable-like chunks: optional onset consonants + vowel/diphthong + optional coda consonant
      const wordSylls = [];
      let i = 0;
      while (i < w.length) {
        let onset = "";
        while (i < w.length && !/[aeiouy]/.test(w[i])) {
          onset += w[i++];
        }
        if (i >= w.length) {
          if (wordSylls.length > 0) wordSylls[wordSylls.length - 1].coda += onset;
          break;
        }
        let v = w[i++];
        if (v === "y") v = "i";
        let glideVowel = null;
        if (i < w.length) {
          const pair = v + w[i];
          if (pair === "ae" || pair === "oe") {
            glideVowel = "i";
            i++;
          } else if (pair === "au") {
            glideVowel = "u";
            i++;
          }
        }
        let coda = "";
        // Peek ahead: if two consonants follow, first closes this syllable
        if (i + 1 < w.length && !/[aeiouy]/.test(w[i]) && !/[aeiouy]/.test(w[i + 1])) {
          coda += w[i++];
        } else if (i < w.length && i === w.length - 1 && !/[aeiouy]/.test(w[i])) {
          coda += w[i++];
        }
        wordSylls.push({
          text: onset + v + (glideVowel || "") + coda,
          onset,
          vowel: v,
          glideVowel,
          coda,
          stressed: false
        });
      }

      if (wordSylls.length > 0) {
        const stressIdx = wordSylls.length >= 2 ? wordSylls.length - 2 : 0;
        wordSylls[stressIdx].stressed = true;
        wordSylls.forEach((s) => syllables.push(s));
      }
    });

    return syllables.length ? syllables : [{ text: "a", onset: "", vowel: "a", glideVowel: null, coda: "", stressed: true }];
  }

  function extractMatchedConcepts(promptText, emojis) {
    const lower = (promptText || "").toLowerCase();
    const found = [];
    const seen = new Set();

    Object.entries(CONCEPT_MAP).forEach(([eng, info]) => {
      const cleanKey = eng.replace("_v", "");
      if (lower.includes(cleanKey) && !seen.has(info.la)) {
        seen.add(info.la);
        found.push(info);
      }
    });

    (emojis || []).forEach((em) => {
      const entry = EMOJI_CONCEPTS[em];
      const words = entry ? entry.words : [];
      const theme = entry ? entry.theme : "triumph";
      words.forEach((word) => {
        if (!seen.has(word)) {
          seen.add(word);
          const gloss = WORD_GLOSS[word] || { en: word };
          found.push({ la: word, en: gloss.en, theme });
        }
      });
    });

    return found;
  }

  function scoreThemes(promptText, moods, mediaInsights, emojis) {
    const scores = {};
    MOODS.forEach((m) => (scores[m.id] = 1));

    (moods || []).forEach((mId) => {
      if (scores[mId] !== undefined) scores[mId] += 8;
    });

    const concepts = extractMatchedConcepts(promptText, emojis);
    concepts.forEach((c) => {
      if (c.theme && scores[c.theme] !== undefined) scores[c.theme] += 3;
    });

    if (mediaInsights && mediaInsights.tags) {
      mediaInsights.tags.forEach((tag) => {
        const t = tag.toLowerCase();
        if (t.includes("dark") || t.includes("night") || t.includes("cool")) scores.nocturne += 4;
        if (t.includes("gold") || t.includes("warm") || t.includes("fire")) scores.triumph += 3;
        if (t.includes("bright") || t.includes("sunrise") || t.includes("calm")) scores.dawn += 3;
        if (t.includes("high energy") || t.includes("intense")) scores.storm += 4;
        if (t.includes("forest") || t.includes("organic")) scores.nature += 4;
        if (t.includes("neon") || t.includes("vibrant")) scores.cosmic += 4;
      });
    }

    const ranked = Object.entries(scores).sort((a, b) => b[1] - a[1]);
    return {
      primary: ranked[0][0],
      secondary: ranked[1][0],
      concepts
    };
  }

  function adaptRegister(latinLine, enLine, register) {
    if (register === "liturgical") {
      return {
        la: latinLine.replace(/\.$/, "") + ", alleluia.",
        en: enLine.replace(/\.$/, "") + ", praise eternal."
      };
    }
    if (register === "medieval") {
      return {
        la: latinLine.replace(/!/g, "") + " — o fortuna!",
        en: enLine
      };
    }
    if (register === "neolatin") {
      return {
        la: latinLine.replace(/templi/gi, "urbis").replace(/gladius/gi, "fulgor"),
        en: enLine
      };
    }
    return { la: latinLine, en: enLine };
  }

  function createCustomConceptLine(concepts, primaryTheme, idx) {
    if (!concepts || concepts.length === 0) return null;
    const c1 = concepts[idx % concepts.length];
    const c2 = concepts[(idx + 1) % concepts.length];
    const templates = [
      {
        la: `Ecce ${c1.la} per ${c2.la === c1.la ? "saecula" : c2.la} fulget,`,
        en: `Behold, ${c1.en} shines through ${c2.la === c1.la ? "the ages" : c2.en},`
      },
      {
        la: `In corde nostro ${c1.la} vivit et resonat,`,
        en: `Within our heart ${c1.en} lives and resounds,`
      },
      {
        la: `Sub signis caeli, ${c1.la} et ${c2.la === c1.la ? "spes" : c2.la} manent.`,
        en: `Beneath heaven's signs, ${c1.en} and ${c2.la === c1.la ? "hope" : c2.en} remain.`
      }
    ];
    return templates[idx % templates.length];
  }

  function makeLineObj(la, en, chords, barStart, pronMode) {
    const pron =
      pronMode === "ecclesiastical"
        ? toEcclesiasticalPronunciation(la)
        : toClassicalPronunciation(la);
    return {
      la,
      en,
      pron,
      speechPhonetic: toSpeechPhonetic(la),
      vowels: extractVowels(la),
      syllables: syllabifyLatinLine(la, pronMode),
      chords: chords || ["Dm", "Bb"],
      barStart: barStart || 1
    };
  }

  function generateLatinSong(params) {
    const opts = params || {};
    const prompt = (opts.prompt || "").trim();
    const moods = opts.moods || [];
    const emojis = opts.emojis || [];
    const register = opts.register || "classical";
    const structure = opts.structure || "full";
    const pronMode = opts.pronunciationMode || "classical";
    const blueprint = opts.blueprint || null;
    const seed = opts.seed || Date.now();

    const analysis = scoreThemes(prompt, moods, opts.mediaInsights, emojis);
    const bank1 = THEME_VERSES[analysis.primary] || THEME_VERSES.triumph;
    const bank2 = THEME_VERSES[analysis.secondary] || THEME_VERSES.dawn;
    const concepts = analysis.concepts;

    const fallbackChords = blueprint && blueprint.chords ? blueprint.chords.map((c) => c.name) : ["Dm", "Bb", "F", "C"];

    const sectionSpecs =
      structure === "loop"
        ? [{ id: "chorus", name: "Chorus (Loop)", latinName: "Chorus", bars: 4, intensity: 1.0 }]
        : structure === "hymn"
        ? [
            { id: "intro", name: "Prelude", latinName: "Praeludium", bars: 4, intensity: 0.45 },
            { id: "verse1", name: "Stanza I", latinName: "Stropha I", bars: 4, intensity: 0.75 },
            { id: "chorus", name: "Doxology", latinName: "Hymnus", bars: 4, intensity: 1.0 },
            { id: "outro", name: "Amen", latinName: "Finis", bars: 4, intensity: 0.5 }
          ]
        : structure === "anthem"
        ? [
            { id: "intro", name: "Intro", latinName: "Introitus", bars: 4, intensity: 0.5 },
            { id: "verse1", name: "Verse", latinName: "Versus", bars: 4, intensity: 0.78 },
            { id: "chorus", name: "Chorus", latinName: "Chorus", bars: 4, intensity: 1.0 },
            { id: "outro", name: "Outro", latinName: "Finis", bars: 4, intensity: 0.55 }
          ]
        : [
            { id: "intro", name: "Intro", latinName: "Introitus", bars: 4, intensity: 0.45 },
            { id: "verse1", name: "Verse I", latinName: "Versus I", bars: 8, intensity: 0.72 },
            { id: "prechorus", name: "Pre-Chorus", latinName: "Prae-Chorus", bars: 4, intensity: 0.84 },
            { id: "chorus", name: "Chorus", latinName: "Chorus", bars: 8, intensity: 1.0 },
            { id: "verse2", name: "Verse II", latinName: "Versus II", bars: 8, intensity: 0.78 },
            { id: "bridge", name: "Bridge", latinName: "Pons", bars: 8, intensity: 0.65 },
            { id: "chorus2", name: "Final Chorus", latinName: "Chorus Ultimus", bars: 8, intensity: 1.0 },
            { id: "outro", name: "Outro", latinName: "Finis", bars: 4, intensity: 0.48 }
          ];

    let barCursor = 1;
    let offset = seed % bank1.length;
    const usedLatin = new Set();
    let chorusRefrain = null;

    function pickUniquePair(sourceBank, startIdx) {
      for (let step = 0; step < sourceBank.length; step++) {
        const candidate = sourceBank[(startIdx + step) % sourceBank.length];
        if (!usedLatin.has(candidate.la)) {
          usedLatin.add(candidate.la);
          return candidate;
        }
      }
      return sourceBank[startIdx % sourceBank.length];
    }

    const sections = sectionSpecs.map((spec, sIdx) => {
      const lines = [];
      const lineCount = Math.max(1, Math.floor(spec.bars / 2));
      const secChordObjs =
        blueprint && blueprint.sectionChords && blueprint.sectionChords[spec.id]
          ? blueprint.sectionChords[spec.id]
          : null;
      const chordNames = secChordObjs ? secChordObjs.map((c) => c.name) : fallbackChords;

      if (spec.id === "chorus2" && chorusRefrain) {
        chorusRefrain.forEach((orig, i) => {
          const lineChords = [
            chordNames[(i * 2) % chordNames.length],
            chordNames[(i * 2 + 1) % chordNames.length]
          ];
          lines.push(makeLineObj(orig.la, orig.en, lineChords, barCursor + i * 2, pronMode));
        });
      } else {
        for (let i = 0; i < lineCount; i++) {
          let pair;
          if (i === 0 && concepts.length > 0 && (spec.id === "verse1" || spec.id === "chorus" || spec.id === "verse2")) {
            const custom = createCustomConceptLine(concepts, analysis.primary, sIdx + i);
            if (custom && !usedLatin.has(custom.la)) {
              usedLatin.add(custom.la);
              pair = custom;
            }
          }
          if (!pair) {
            const sourceBank = spec.id === "bridge" || spec.id === "verse2" || spec.id === "prechorus" ? bank2 : bank1;
            pair = pickUniquePair(sourceBank, offset + sIdx * 3 + i);
          }
          const adapted = adaptRegister(pair.la, pair.en, register);
          const lineChords = [
            chordNames[(i * 2) % chordNames.length],
            chordNames[(i * 2 + 1) % chordNames.length]
          ];
          lines.push(makeLineObj(adapted.la, adapted.en, lineChords, barCursor + i * 2, pronMode));
        }
        if (spec.id === "chorus") {
          chorusRefrain = lines.map((l) => ({ la: l.la, en: l.en }));
        }
      }

      const startBar = barCursor;
      barCursor += spec.bars;
      return {
        id: spec.id,
        name: spec.name,
        latinName: spec.latinName,
        bars: spec.bars,
        startBar,
        intensity: spec.intensity,
        focusPrompt: "",
        lines
      };
    });

    // Derive Latin Song Title
    const titleWord =
      concepts[0] ? capitalize(concepts[0].la) : capitalize(analysis.primary === "nocturne" ? "Nox" : analysis.primary === "sacred" ? "Mysterium" : "Carmen");
    const secondWord =
      concepts[1] ? capitalize(concepts[1].la) : analysis.secondary === "dawn" ? "Aurorae" : "Aeternum";

    return {
      title: `${titleWord} ${secondWord}`,
      subtitle: prompt ? prompt.slice(0, 72) : "Composed in Cantus Codex",
      primaryTheme: analysis.primary,
      secondaryTheme: analysis.secondary,
      concepts,
      register,
      structure,
      pronunciationMode: pronMode,
      totalBars: barCursor - 1,
      sections
    };
  }

  function rewriteSection(section, newFocusPrompt, register, pronMode, blueprint) {
    const analysis = scoreThemes(newFocusPrompt, [], null, []);
    const bank = THEME_VERSES[analysis.primary] || THEME_VERSES.triumph;
    const chordNames = blueprint && blueprint.chords ? blueprint.chords.map((c) => c.name) : ["Dm", "Bb", "F", "C"];
    const lines = [];
    for (let i = 0; i < 2; i++) {
      let pair =
        i === 0 && analysis.concepts.length > 0
          ? createCustomConceptLine(analysis.concepts, analysis.primary, i)
          : bank[(i + Math.floor(Math.random() * bank.length)) % bank.length];
      const adapted = adaptRegister(pair.la, pair.en, register || "classical");
      lines.push(
        makeLineObj(
          adapted.la,
          adapted.en,
          [chordNames[(i * 2) % chordNames.length], chordNames[(i * 2 + 1) % chordNames.length]],
          section.startBar + i * 2,
          pronMode || "classical"
        )
      );
    }
    return Object.assign({}, section, {
      focusPrompt: newFocusPrompt,
      lines
    });
  }

  function lookupLatinWord(rawWord) {
    const clean = (rawWord || "").toLowerCase().replace(/[^a-z]/g, "");
    if (!clean) return null;
    if (WORD_GLOSS[clean]) {
      return {
        word: rawWord,
        en: WORD_GLOSS[clean].en,
        gram: WORD_GLOSS[clean].gram,
        note: WORD_GLOSS[clean].note,
        classical: toClassicalPronunciation(clean)
      };
    }
    // Check CONCEPT_MAP values
    for (const info of Object.values(CONCEPT_MAP)) {
      if (info.la.toLowerCase() === clean) {
        return {
          word: rawWord,
          en: info.en,
          gram: info.pos + " (Gen: " + info.gen + ")",
          note: "Matched from poetic lexicon",
          classical: toClassicalPronunciation(clean)
        };
      }
    }
    return {
      word: rawWord,
      en: "Poetic Latin form",
      gram: "Classical / Neo-Latin",
      note: "Hard C (/k/), V as /w/ in Classical pronunciation",
      classical: toClassicalPronunciation(clean)
    };
  }

  // Client-Side Image Media Analyzer (Canvas pixel stats -> Mood/Palette/Genres)
  function analyzeImageFile(file) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onerror = () => reject(new Error("Could not read image file."));
      reader.onload = () => {
        const img = new Image();
        img.onerror = () => reject(new Error("Invalid image format."));
        img.onload = () => {
          const canvas = document.createElement("canvas");
          const size = 96;
          canvas.width = size;
          canvas.height = size;
          const ctx = canvas.getContext("2d");
          ctx.drawImage(img, 0, 0, size, size);
          const data = ctx.getImageData(0, 0, size, size).data;

          let rSum = 0, gSum = 0, bSum = 0, lumSum = 0, satSum = 0;
          const buckets = {};

          for (let i = 0; i < data.length; i += 4) {
            const r = data[i], g = data[i + 1], b = data[i + 2];
            rSum += r; gSum += g; bSum += b;
            const max = Math.max(r, g, b) / 255;
            const min = Math.min(r, g, b) / 255;
            const lum = (max + min) / 2;
            const sat = max === min ? 0 : (max - min) / (1 - Math.abs(2 * lum - 1));
            lumSum += lum;
            satSum += sat;

            const qr = Math.round(r / 48) * 48;
            const qg = Math.round(g / 48) * 48;
            const qb = Math.round(b / 48) * 48;
            const key = `${Math.min(255, qr)},${Math.min(255, qg)},${Math.min(255, qb)}`;
            buckets[key] = (buckets[key] || 0) + 1;
          }

          const pxCount = size * size;
          const avgLum = lumSum / pxCount;
          const avgSat = satSum / pxCount;
          const avgR = rSum / pxCount;
          const avgB = bSum / pxCount;
          const warmth = (avgR - avgB) / 255;

          const palette = Object.entries(buckets)
            .sort((a, b) => b[1] - a[1])
            .slice(0, 5)
            .map(([rgb]) => `rgb(${rgb})`);

          const tags = [];
          const suggestedGenres = {};
          let suggestedScale = "dorian";
          let suggestedBpm = 104;

          if (avgLum < 0.36) {
            tags.push("Dark & Nocturnal");
            suggestedGenres.trap = 35;
            suggestedGenres.synthwave = 35;
            suggestedGenres.gregorian = 30;
            suggestedScale = "phrygian";
            suggestedBpm = 96;
          } else if (avgLum > 0.65) {
            tags.push("Bright & Celestial");
            suggestedGenres.ambient = 40;
            suggestedGenres.bossanova = 30;
            suggestedGenres.gregorian = 30;
            suggestedScale = "lydian";
            suggestedBpm = 110;
          } else {
            tags.push("Balanced Twilight");
            suggestedGenres.lofi = 35;
            suggestedGenres.roman = 35;
            suggestedGenres.epic = 30;
          }

          if (warmth > 0.12) {
            tags.push("Warm Fire / Gold");
            suggestedGenres.epic = (suggestedGenres.epic || 0) + 30;
          } else if (warmth < -0.1) {
            tags.push("Cool Ocean / Night");
            suggestedGenres.synthwave = (suggestedGenres.synthwave || 0) + 25;
          }

          if (avgSat > 0.45) {
            tags.push("Vibrant Neon Energy");
            suggestedGenres.house = (suggestedGenres.house || 0) + 25;
            suggestedBpm += 12;
          } else {
            tags.push("Calm Stone / Muted");
          }

          // Resize up to 1024px JPEG for optional Gemini API multimodal payload
          const apiCanvas = document.createElement("canvas");
          const scale = Math.min(1, 1024 / Math.max(img.width, img.height));
          apiCanvas.width = Math.max(1, Math.round(img.width * scale));
          apiCanvas.height = Math.max(1, Math.round(img.height * scale));
          apiCanvas.getContext("2d").drawImage(img, 0, 0, apiCanvas.width, apiCanvas.height);
          const dataUrl = apiCanvas.toDataURL("image/jpeg", 0.85);
          const base64 = dataUrl.split(",")[1];

          resolve({
            kind: "image",
            name: file.name,
            previewUrl: dataUrl,
            mimeType: "image/jpeg",
            base64,
            palette,
            tags,
            metrics: {
              brightness: Math.round(avgLum * 100),
              saturation: Math.round(avgSat * 100),
              warmth: Math.round(warmth * 100)
            },
            suggestedGenres,
            suggestedScale,
            suggestedBpm
          });
        };
        img.src = reader.result;
      };
      reader.readAsDataURL(file);
    });
  }

  // Client-Side Audio Clip Analyzer (Web Audio decodeAudioData -> BPM/Energy/Peaks)
  function analyzeAudioFile(file) {
    return new Promise((resolve, reject) => {
      const reader = new FileReader();
      reader.onerror = () => reject(new Error("Could not read audio file."));
      reader.onload = async () => {
        try {
          const arrayBuffer = reader.result;
          const AudioCtx = root.AudioContext || root.webkitAudioContext;
          const tempCtx = new AudioCtx();
          const audioBuffer = await tempCtx.decodeAudioData(arrayBuffer.slice(0));
          tempCtx.close();

          const channel = audioBuffer.getChannelData(0);
          let energySum = 0;
          let zcr = 0;
          const peaks = [];
          const step = Math.max(1, Math.floor(channel.length / 80));

          for (let i = 0; i < channel.length; i++) {
            const v = channel[i];
            energySum += v * v;
            if (i > 0 && ((v >= 0 && channel[i - 1] < 0) || (v < 0 && channel[i - 1] >= 0))) {
              zcr++;
            }
          }

          for (let p = 0; p < 80; p++) {
            let maxAbs = 0;
            const start = p * step;
            const end = Math.min(channel.length, start + step);
            for (let j = start; j < end; j += 16) {
              const a = Math.abs(channel[j]);
              if (a > maxAbs) maxAbs = a;
            }
            peaks.push(maxAbs);
          }

          const rms = Math.sqrt(energySum / channel.length);
          const zcrRate = zcr / channel.length;

          // Estimate BPM from energy onset intervals
          const hop = Math.floor(audioBuffer.sampleRate * 0.04);
          const env = [];
          for (let i = 0; i < channel.length; i += hop) {
            let s = 0;
            const lim = Math.min(channel.length, i + hop);
            for (let j = i; j < lim; j += 4) s += Math.abs(channel[j]);
            env.push(s / Math.max(1, (lim - i) / 4));
          }
          const avgEnv = env.reduce((a, b) => a + b, 0) / Math.max(1, env.length);
          let hits = 0;
          for (let i = 1; i < env.length; i++) {
            if (env[i] > avgEnv * 1.45 && env[i - 1] <= avgEnv * 1.45) hits++;
          }
          const rawBpm = Math.round((hits / Math.max(1, audioBuffer.duration)) * 60);
          const estimatedBpm = Math.max(72, Math.min(160, rawBpm > 40 ? rawBpm : Math.round(92 + rms * 80)));

          const tags = [];
          const suggestedGenres = {};
          if (rms > 0.16) {
            tags.push("High Energy Audio");
            suggestedGenres.epic = 40;
            suggestedGenres.house = 35;
            suggestedGenres.metal = 25;
          } else {
            tags.push("Calm / Atmospheric Audio");
            suggestedGenres.lofi = 40;
            suggestedGenres.ambient = 35;
            suggestedGenres.gregorian = 25;
          }
          if (zcrRate > 0.08) tags.push("Bright Percussion");
          else tags.push("Warm / Deep Tone");

          resolve({
            kind: "audio",
            name: file.name,
            duration: audioBuffer.duration,
            audioBuffer,
            peaks,
            tags,
            metrics: {
              rms: Math.round(rms * 100),
              bpm: estimatedBpm
            },
            suggestedGenres,
            suggestedScale: rms > 0.16 ? "dorian" : "aeolian",
            suggestedBpm: estimatedBpm
          });
        } catch (err) {
          reject(err);
        }
      };
      reader.readAsArrayBuffer(file);
    });
  }

  function buildLinguaCodexWorkflow(songState) {
    const song = songState.song || {};
    const bp = songState.blueprint || {};
    const title = song.title || "Carmen Novum";
    const fusion = bp.hybridName ? bp.hybridName.la : "Cantus Planus";
    const promptNote = (songState.prompt || "music from prompt").replace(/\n/g, " ");

    return [
      `// ❦ Lingua Codex Workflow — ${title}`,
      `// Generatum ex Officina Musicae Latinae`,
      ``,
      `Magister, per Interfaciem, propositum "${promptNote}" accipit.`,
      `NOTE: The supervisor receives the user's simple meaning prompt through the studio interface.`,
      ``,
      `Explorator, per Memoriam, imagines sonosque in themata poetica redigit.`,
      `NOTE: The researcher distills any uploaded images, audio, and moods into poetic themes using memory.`,
      ``,
      `Faber, per Harmoniam, genera musica in ${fusion} ad ${bp.bpm || 110} pulsus miscet.`,
      `NOTE: The builder fuses the selected musical genres into ${fusion} at ${bp.bpm || 110} BPM.`,
      ``,
      `Scriba, per Lexicon, carmen Latinum "${title}" cum sensu Anglico scribit.`,
      `NOTE: The writer composes the Latin lyrics "${title}" paired with English meaning via the lexicon.`,
      ``,
      `Si auditor vocem claram desiderat, Cantor per Lyriam sonum plenum componat.`,
      `NOTE: Conditional plan: if the listener wants full studio vocals, the singer should compose the track via Lyria.`,
      ``,
      `Si modulus defectum nuntiat, Faber errorem Magistro statim nuntiet.`,
      `NOTE: Failure path: if a synthesis module reports a fault, the builder should immediately report the error to the supervisor.`,
      ``,
      `Probator, per Probationem, melodiam et rhythmum sine errore verificat.`,
      `NOTE: The tester verifies that the melody and rhythm play cleanly without errors.`,
      ``,
      `Magister carmen perfectum auditori tradit et opus probat.`,
      `NOTE: The supervisor delivers the finished Latin song to the listener and approves the work.`
    ].join("\n");
  }

  function capitalize(s) {
    if (!s) return "";
    return s.charAt(0).toUpperCase() + s.slice(1);
  }

  Suite.MOODS = MOODS;
  Suite.EMOJIS = EMOJIS;
  Suite.CONCEPT_MAP = CONCEPT_MAP;
  Suite.WORD_GLOSS = WORD_GLOSS;
  Suite.toClassicalPronunciation = toClassicalPronunciation;
  Suite.toEcclesiasticalPronunciation = toEcclesiasticalPronunciation;
  Suite.toSpeechPhonetic = toSpeechPhonetic;
  Suite.extractVowels = extractVowels;
  Suite.syllabifyLatinLine = syllabifyLatinLine;
  Suite.generateLatinSong = generateLatinSong;
  Suite.rewriteSection = rewriteSection;
  Suite.lookupLatinWord = lookupLatinWord;
  Suite.analyzeImageFile = analyzeImageFile;
  Suite.analyzeAudioFile = analyzeAudioFile;
  Suite.buildLinguaCodexWorkflow = buildLinguaCodexWorkflow;
})(window);
