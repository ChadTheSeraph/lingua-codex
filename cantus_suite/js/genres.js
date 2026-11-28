/* ==========================================================================
   Cantus Codex — Genre Library & Style Fusion Engine
   ========================================================================== */
(function (root) {
  "use strict";

  const Suite = (root.CantusSuite = root.CantusSuite || {});

  const NOTE_NAMES = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"];

  const SCALES = {
    dorian: {
      name: "Dorian (Sacred / Heroic)",
      intervals: [0, 2, 3, 5, 7, 9, 10],
      chords: [
        { deg: "i", intervals: [0, 3, 7] },
        { deg: "IV", intervals: [5, 9, 12] },
        { deg: "VII", intervals: [10, 14, 17] },
        { deg: "v", intervals: [7, 10, 14] },
        { deg: "III", intervals: [3, 7, 10] },
        { deg: "ii", intervals: [2, 5, 9] }
      ]
    },
    phrygian: {
      name: "Phrygian (Ancient / Dramatic)",
      intervals: [0, 1, 3, 5, 7, 8, 10],
      chords: [
        { deg: "i", intervals: [0, 3, 7] },
        { deg: "II", intervals: [1, 5, 8] },
        { deg: "VII", intervals: [10, 14, 17] },
        { deg: "iv", intervals: [5, 8, 12] },
        { deg: "VI", intervals: [8, 12, 15] },
        { deg: "iii", intervals: [3, 7, 10] }
      ]
    },
    aeolian: {
      name: "Aeolian / Natural Minor",
      intervals: [0, 2, 3, 5, 7, 8, 10],
      chords: [
        { deg: "i", intervals: [0, 3, 7] },
        { deg: "VI", intervals: [8, 12, 15] },
        { deg: "III", intervals: [3, 7, 10] },
        { deg: "VII", intervals: [10, 14, 17] },
        { deg: "iv", intervals: [5, 8, 12] },
        { deg: "v", intervals: [7, 10, 14] }
      ]
    },
    major: {
      name: "Ionian / Bright Major",
      intervals: [0, 2, 4, 5, 7, 9, 11],
      chords: [
        { deg: "I", intervals: [0, 4, 7] },
        { deg: "V", intervals: [7, 11, 14] },
        { deg: "vi", intervals: [9, 12, 16] },
        { deg: "IV", intervals: [5, 9, 12] },
        { deg: "ii", intervals: [2, 5, 9] },
        { deg: "iii", intervals: [4, 7, 11] }
      ]
    },
    lydian: {
      name: "Lydian (Luminous / Celestial)",
      intervals: [0, 2, 4, 6, 7, 9, 11],
      chords: [
        { deg: "I", intervals: [0, 4, 7] },
        { deg: "II", intervals: [2, 6, 9] },
        { deg: "V", intervals: [7, 11, 14] },
        { deg: "vii", intervals: [11, 14, 18] },
        { deg: "iii", intervals: [4, 7, 11] },
        { deg: "vi", intervals: [9, 12, 16] }
      ]
    },
    mixolydian: {
      name: "Mixolydian (Anthemic / Folk)",
      intervals: [0, 2, 4, 5, 7, 9, 10],
      chords: [
        { deg: "I", intervals: [0, 4, 7] },
        { deg: "VII", intervals: [10, 14, 17] },
        { deg: "IV", intervals: [5, 9, 12] },
        { deg: "v", intervals: [7, 10, 14] },
        { deg: "ii", intervals: [2, 5, 9] },
        { deg: "vi", intervals: [9, 12, 16] }
      ]
    },
    harmonic_minor: {
      name: "Harmonic Minor (Baroque / Dark)",
      intervals: [0, 2, 3, 5, 7, 8, 11],
      chords: [
        { deg: "i", intervals: [0, 3, 7] },
        { deg: "iv", intervals: [5, 8, 12] },
        { deg: "V", intervals: [7, 11, 14] },
        { deg: "VI", intervals: [8, 12, 15] },
        { deg: "III+", intervals: [3, 7, 11] },
        { deg: "vii°", intervals: [11, 14, 17] }
      ]
    },
    pentatonic_minor: {
      name: "Minor Pentatonic (Ancient / Hypnotic)",
      intervals: [0, 3, 5, 7, 10],
      chords: [
        { deg: "i", intervals: [0, 3, 7] },
        { deg: "iv", intervals: [5, 8, 12] },
        { deg: "VII", intervals: [10, 14, 17] },
        { deg: "III", intervals: [3, 7, 10] },
        { deg: "v", intervals: [7, 10, 14] },
        { deg: "i7", intervals: [0, 3, 7, 10] }
      ]
    }
  };

  // 12 Rich Genre Profiles
  const GENRES = {
    gregorian: {
      id: "gregorian",
      name: "Gregorian Chant",
      latinName: "Cantus Planus",
      bpm: 78,
      scale: "dorian",
      swing: 0.0,
      color: "#d4af37",
      tags: "sacred, cathedral, modal, choir",
      drums: {
        kick:  [1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0],
        snare: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        hat:   [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        perc:  [1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0]
      },
      bassPattern:   [1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0],
      chordPattern:  [1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
      melodyPattern: [1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 0, 0],
      progression: [0, 3, 2, 0],
      timbres: { drums: "tympana", bass: "organ_sub", chords: "organ", lead: "bell", choir: "monastic", atmos: "cathedral" },
      fx: { reverb: 0.72, delay: 0.18, cutoff: 4200, warmth: 0.15, choirBlend: 0.9 }
    },
    roman: {
      id: "roman",
      name: "Roman Lyre & Tympana",
      latinName: "Cithara Romana",
      bpm: 102,
      scale: "phrygian",
      swing: 0.08,
      color: "#e05353",
      tags: "ancient, lyre, tympana, marble, epic",
      drums: {
        kick:  [1, 0, 0, 1, 0, 0, 1, 0, 1, 0, 0, 0, 1, 0, 0, 0],
        snare: [0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 1, 0],
        hat:   [1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0],
        perc:  [0, 1, 0, 0, 1, 0, 1, 0, 0, 1, 0, 1, 0, 0, 1, 1]
      },
      bassPattern:   [1, 0, 0, 1, 0, 0, 1, 0, 1, 0, 0, 1, 0, 0, 1, 0],
      chordPattern:  [1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0],
      melodyPattern: [1, 0, 1, 1, 0, 1, 0, 1, 1, 0, 1, 0, 1, 1, 0, 0],
      progression: [0, 1, 2, 0],
      timbres: { drums: "tympana", bass: "warm_sub", chords: "lyre", lead: "flute", choir: "classic", atmos: "strings" },
      fx: { reverb: 0.45, delay: 0.22, cutoff: 6200, warmth: 0.25, choirBlend: 0.65 }
    },
    epic: {
      id: "epic",
      name: "Symphonic Epic",
      latinName: "Orchestra Epica",
      bpm: 118,
      scale: "aeolian",
      swing: 0.0,
      color: "#f59e0b",
      tags: "orchestral, cinematic, brass, strings, heroic",
      drums: {
        kick:  [1, 0, 0, 1, 0, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0],
        snare: [0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 1, 1],
        hat:   [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
        perc:  [1, 0, 1, 0, 0, 1, 0, 1, 1, 0, 1, 0, 1, 1, 0, 1]
      },
      bassPattern:   [1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 1],
      chordPattern:  [1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0],
      melodyPattern: [1, 0, 0, 1, 1, 0, 1, 0, 1, 0, 1, 1, 0, 1, 0, 0],
      progression: [0, 1, 2, 3],
      timbres: { drums: "orchestral", bass: "reese", chords: "strings", lead: "brass", choir: "cathedral", atmos: "strings" },
      fx: { reverb: 0.58, delay: 0.28, cutoff: 7800, warmth: 0.35, choirBlend: 0.85 }
    },
    synthwave: {
      id: "synthwave",
      name: "Synthwave / Retrowave",
      latinName: "Unda Synthetica",
      bpm: 112,
      scale: "aeolian",
      swing: 0.0,
      color: "#ec4899",
      tags: "analog synth, arpeggio, neon, 80s, driving",
      drums: {
        kick:  [1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0],
        snare: [0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0],
        hat:   [0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0],
        perc:  [0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 1, 0, 0]
      },
      bassPattern:   [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
      chordPattern:  [1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0],
      melodyPattern: [1, 0, 1, 1, 0, 1, 1, 0, 1, 0, 1, 0, 1, 1, 0, 0],
      progression: [0, 1, 2, 3],
      timbres: { drums: "electronic", bass: "analog_saw", chords: "synth_pad", lead: "synth_lead", choir: "vocoder", atmos: "shimmer" },
      fx: { reverb: 0.48, delay: 0.42, cutoff: 6800, warmth: 0.4, choirBlend: 0.55 }
    },
    lofi: {
      id: "lofi",
      name: "Lo-Fi Hip-Hop",
      latinName: "Hip-Hop Lenta",
      bpm: 82,
      scale: "dorian",
      swing: 0.28,
      color: "#38bdf8",
      tags: "chill, warm, dusty, jazzy, rain",
      drums: {
        kick:  [1, 0, 0, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0],
        snare: [0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0],
        hat:   [1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0],
        perc:  [0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0]
      },
      bassPattern:   [1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0],
      chordPattern:  [1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0],
      melodyPattern: [1, 0, 0, 1, 0, 1, 0, 0, 1, 0, 1, 0, 0, 0, 1, 0],
      progression: [5, 1, 0, 3],
      timbres: { drums: "lofi_kit", bass: "warm_sub", chords: "rhodes", lead: "bell", choir: "whisper", atmos: "vinyl_pad" },
      fx: { reverb: 0.42, delay: 0.32, cutoff: 2900, warmth: 0.55, choirBlend: 0.45 }
    },
    trap: {
      id: "trap",
      name: "Trap / 808 Urban",
      latinName: "Trappa Octingenta",
      bpm: 138,
      scale: "phrygian",
      swing: 0.05,
      color: "#a855f7",
      tags: "808 sub, rapid hihats, hard, dark, urban",
      drums: {
        kick:  [1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 1, 0, 0],
        snare: [0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0],
        hat:   [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
        perc:  [0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 0, 1, 1]
      },
      bassPattern:   [1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 1, 0, 0],
      chordPattern:  [1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0],
      melodyPattern: [1, 0, 1, 0, 0, 1, 0, 1, 1, 0, 0, 1, 0, 1, 0, 0],
      progression: [0, 1, 0, 4],
      timbres: { drums: "trap_808", bass: "sub_808", chords: "synth_pad", lead: "bell", choir: "cathedral", atmos: "dark_drone" },
      fx: { reverb: 0.38, delay: 0.26, cutoff: 7200, warmth: 0.48, choirBlend: 0.6 }
    },
    afrolatin: {
      id: "afrolatin",
      name: "Afrobeats / Afro-Latin",
      latinName: "Rhythmus Afro-Latinus",
      bpm: 106,
      scale: "mixolydian",
      swing: 0.18,
      color: "#10b981",
      tags: "tresillo, syncopated, vibrant, marimba, dance",
      drums: {
        kick:  [1, 0, 0, 1, 0, 0, 1, 0, 1, 0, 0, 1, 0, 0, 1, 0],
        snare: [0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 1, 0],
        hat:   [1, 0, 1, 1, 1, 0, 1, 1, 1, 0, 1, 1, 1, 0, 1, 1],
        perc:  [1, 0, 0, 1, 0, 1, 1, 0, 0, 1, 0, 1, 1, 0, 1, 0]
      },
      bassPattern:   [1, 0, 0, 1, 0, 0, 1, 0, 0, 0, 1, 0, 1, 0, 0, 0],
      chordPattern:  [1, 0, 0, 1, 0, 0, 1, 0, 0, 0, 1, 0, 0, 1, 0, 0],
      melodyPattern: [1, 0, 1, 0, 1, 1, 0, 1, 0, 1, 1, 0, 1, 0, 1, 0],
      progression: [0, 2, 1, 3],
      timbres: { drums: "tribal", bass: "warm_sub", chords: "marimba", lead: "marimba", choir: "classic", atmos: "shimmer" },
      fx: { reverb: 0.34, delay: 0.25, cutoff: 8400, warmth: 0.32, choirBlend: 0.55 }
    },
    bossanova: {
      id: "bossanova",
      name: "Bossa Nova Jazz",
      latinName: "Bossa Nova",
      bpm: 118,
      scale: "major",
      swing: 0.14,
      color: "#14b8a6",
      tags: "nylon guitar, clave, warm jazz, sunlit, smooth",
      drums: {
        kick:  [1, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0, 1, 1, 0, 0, 1],
        snare: [1, 0, 0, 1, 0, 0, 1, 0, 0, 0, 1, 0, 1, 0, 0, 0],
        hat:   [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
        perc:  [0, 0, 1, 0, 0, 1, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0]
      },
      bassPattern:   [1, 0, 0, 1, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0],
      chordPattern:  [1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 0],
      melodyPattern: [0, 1, 0, 1, 0, 1, 1, 0, 1, 0, 0, 1, 0, 1, 0, 0],
      progression: [4, 1, 0, 2],
      timbres: { drums: "lofi_kit", bass: "upright", chords: "nylon_guitar", lead: "flute", choir: "whisper", atmos: "strings" },
      fx: { reverb: 0.32, delay: 0.16, cutoff: 6400, warmth: 0.28, choirBlend: 0.45 }
    },
    house: {
      id: "house",
      name: "Electronic House / Techno",
      latinName: "Domus Electronica",
      bpm: 124,
      scale: "aeolian",
      swing: 0.04,
      color: "#06b6d4",
      tags: "four-on-the-floor, club, hypnotic, sidechain, pulse",
      drums: {
        kick:  [1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0],
        snare: [0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0],
        hat:   [0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1, 1],
        perc:  [0, 1, 0, 1, 0, 0, 1, 0, 0, 1, 0, 0, 1, 0, 1, 0]
      },
      bassPattern:   [0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 1, 1, 0],
      chordPattern:  [1, 0, 0, 1, 0, 0, 1, 0, 0, 0, 1, 0, 1, 0, 0, 0],
      melodyPattern: [1, 0, 1, 0, 1, 0, 1, 1, 0, 1, 0, 1, 1, 0, 1, 0],
      progression: [0, 2, 1, 4],
      timbres: { drums: "electronic", bass: "analog_saw", chords: "synth_pad", lead: "synth_lead", choir: "vocoder", atmos: "shimmer" },
      fx: { reverb: 0.44, delay: 0.38, cutoff: 8200, warmth: 0.35, choirBlend: 0.55 }
    },
    metal: {
      id: "metal",
      name: "Symphonic Metal",
      latinName: "Metallum Symphonicum",
      bpm: 146,
      scale: "harmonic_minor",
      swing: 0.0,
      color: "#ef4444",
      tags: "double-kick, power chords, dramatic, relentless",
      drums: {
        kick:  [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
        snare: [0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0],
        hat:   [1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0],
        perc:  [1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 1, 0]
      },
      bassPattern:   [1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1, 1],
      chordPattern:  [1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 1],
      melodyPattern: [1, 1, 0, 1, 1, 0, 1, 1, 0, 1, 1, 0, 1, 1, 0, 0],
      progression: [0, 3, 1, 2],
      timbres: { drums: "orchestral", bass: "reese", chords: "guitar_dist", lead: "brass", choir: "cathedral", atmos: "strings" },
      fx: { reverb: 0.42, delay: 0.2, cutoff: 9500, warmth: 0.72, choirBlend: 0.8 }
    },
    ambient: {
      id: "ambient",
      name: "Ambient Cinematic",
      latinName: "Ambiens Caelestis",
      bpm: 72,
      scale: "lydian",
      swing: 0.0,
      color: "#818cf8",
      tags: "ethereal, celestial, slow shimmer, cosmic",
      drums: {
        kick:  [1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        snare: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        hat:   [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
        perc:  [0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0]
      },
      bassPattern:   [1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
      chordPattern:  [1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0],
      melodyPattern: [1, 0, 0, 0, 0, 1, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0],
      progression: [0, 1, 4, 2],
      timbres: { drums: "tympana", bass: "warm_sub", chords: "synth_pad", lead: "bell", choir: "monastic", atmos: "shimmer" },
      fx: { reverb: 0.85, delay: 0.55, cutoff: 4800, warmth: 0.12, choirBlend: 0.75 }
    },
    baroque: {
      id: "baroque",
      name: "Baroque Chamber",
      latinName: "Barocus",
      bpm: 116,
      scale: "harmonic_minor",
      swing: 0.0,
      color: "#fbbf24",
      tags: "harpsichord, counterpoint, chamber strings, ornate",
      drums: {
        kick:  [1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0],
        snare: [0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0],
        hat:   [1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0],
        perc:  [0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
      },
      bassPattern:   [1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0],
      chordPattern:  [1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0],
      melodyPattern: [1, 1, 1, 1, 0, 1, 1, 1, 1, 1, 0, 1, 1, 1, 1, 0],
      progression: [0, 1, 2, 0],
      timbres: { drums: "orchestral", bass: "upright", chords: "harpsichord", lead: "strings_lead", choir: "classic", atmos: "strings" },
      fx: { reverb: 0.46, delay: 0.12, cutoff: 8600, warmth: 0.18, choirBlend: 0.65 }
    }
  };

  const FUSION_PRESETS = [
    {
      id: "imperium_neon",
      name: "Imperium Neon",
      subtitle: "Gregorian + Synthwave + Epic",
      weights: { gregorian: 38, synthwave: 37, epic: 25 },
      key: "D",
      scale: "dorian",
      register: "classical"
    },
    {
      id: "carmina_808",
      name: "Carmina 808",
      subtitle: "Gregorian + Trap 808 + Epic",
      weights: { gregorian: 35, trap: 40, epic: 25 },
      key: "C",
      scale: "phrygian",
      register: "medieval"
    },
    {
      id: "nox_romana",
      name: "Nox Romana",
      subtitle: "Roman Lyre + Lo-Fi + Ambient",
      weights: { roman: 35, lofi: 40, ambient: 25 },
      key: "A",
      scale: "aeolian",
      register: "classical"
    },
    {
      id: "solis_samba",
      name: "Solis Samba",
      subtitle: "Afro-Latin + Bossa Nova + House",
      weights: { afrolatin: 40, bossanova: 35, house: 25 },
      key: "F",
      scale: "mixolydian",
      register: "neolatin"
    },
    {
      id: "bellum_aeternum",
      name: "Bellum Aeternum",
      subtitle: "Symphonic Metal + Roman + Baroque",
      weights: { metal: 45, roman: 30, baroque: 25 },
      key: "E",
      scale: "harmonic_minor",
      register: "classical"
    },
    {
      id: "templum_technologicum",
      name: "Templum Technologicum",
      subtitle: "House + Gregorian + Ambient",
      weights: { house: 45, gregorian: 30, ambient: 25 },
      key: "G",
      scale: "lydian",
      register: "liturgical"
    }
  ];

  function seededRandom(seed) {
    let s = (seed || 1337) % 2147483647;
    if (s <= 0) s += 2147483646;
    return function () {
      s = (s * 16807) % 2147483647;
      return (s - 1) / 2147483646;
    };
  }

  function normalizeWeights(rawWeights) {
    const entries = Object.entries(rawWeights || {}).filter(
      ([id, val]) => GENRES[id] && Number(val) > 0
    );
    if (entries.length === 0) {
      return { gregorian: 0.4, synthwave: 0.35, epic: 0.25 };
    }
    const sorted = entries.sort((a, b) => b[1] - a[1]).slice(0, 4);
    const total = sorted.reduce((acc, [, v]) => acc + Number(v), 0) || 1;
    const norm = {};
    sorted.forEach(([id, v]) => {
      norm[id] = Number(v) / total;
    });
    return norm;
  }

  function pickDominantGenre(normWeights, overrideId) {
    if (overrideId && overrideId !== "blended" && GENRES[overrideId]) {
      return GENRES[overrideId];
    }
    const top = Object.entries(normWeights).sort((a, b) => b[1] - a[1])[0];
    return GENRES[top ? top[0] : "gregorian"];
  }

  function mergeStepArray(normWeights, extractor, overrideId, threshold) {
    if (overrideId && overrideId !== "blended" && GENRES[overrideId]) {
      return extractor(GENRES[overrideId]).slice();
    }
    const out = new Array(16).fill(0);
    for (let i = 0; i < 16; i++) {
      let score = 0;
      for (const [id, w] of Object.entries(normWeights)) {
        const arr = extractor(GENRES[id]);
        score += (arr[i] || 0) * w;
      }
      out[i] = score >= (threshold || 0.34) ? 1 : 0;
    }
    return out;
  }

  function buildHybridName(normWeights) {
    const sorted = Object.entries(normWeights).sort((a, b) => b[1] - a[1]);
    if (sorted.length === 1) {
      const g = GENRES[sorted[0][0]];
      return { en: g.name, la: g.latinName };
    }
    const g1 = GENRES[sorted[0][0]];
    const g2 = GENRES[sorted[1][0]];
    const enShort = (g) => g.name.split("/")[0].split("&")[0].trim();
    const laShort = (g) => g.latinName.split(" ")[0];
    return {
      en: `${enShort(g1)} × ${enShort(g2)}` + (sorted[2] ? ` + ${enShort(GENRES[sorted[2][0]])}` : ""),
      la: `${g1.latinName} cum ${laShort(g2)}`
    };
  }

  function formatChordName(rootIndex, chordDef) {
    const chordRoot = NOTE_NAMES[(rootIndex + chordDef.intervals[0]) % 12];
    const third = chordDef.intervals[1] - chordDef.intervals[0];
    let suffix = "";
    if (third === 3) suffix = "m";
    if (chordDef.deg.includes("°")) suffix = "dim";
    if (chordDef.deg.includes("+")) suffix = "aug";
    return chordRoot + suffix;
  }

  function fuseGenres(rawWeights, routingOverrides, options) {
    const opts = options || {};
    const routing = routingOverrides || {};
    const norm = normalizeWeights(rawWeights);
    const rng = seededRandom(opts.seed || 42);

    // Weighted BPM & Swing
    let bpmSum = 0;
    let swingSum = 0;
    let reverbSum = 0;
    let delaySum = 0;
    let cutoffSum = 0;
    let warmthSum = 0;
    let choirSum = 0;

    for (const [id, w] of Object.entries(norm)) {
      const g = GENRES[id];
      bpmSum += g.bpm * w;
      swingSum += g.swing * w;
      reverbSum += g.fx.reverb * w;
      delaySum += g.fx.delay * w;
      cutoffSum += g.fx.cutoff * w;
      warmthSum += g.fx.warmth * w;
      choirSum += g.fx.choirBlend * w;
    }

    const dominant = pickDominantGenre(norm, null);
    const drumsGenre = pickDominantGenre(norm, routing.drums);
    const bassGenre = pickDominantGenre(norm, routing.bass);
    const chordsGenre = pickDominantGenre(norm, routing.chords);
    const leadGenre = pickDominantGenre(norm, routing.lead);
    const atmosGenre = pickDominantGenre(norm, routing.atmosphere);

    const scaleKey = opts.scale && SCALES[opts.scale] ? opts.scale : dominant.scale;
    const scaleDef = SCALES[scaleKey] || SCALES.dorian;
    const rootNote = opts.key && NOTE_NAMES.includes(opts.key) ? opts.key : "D";
    const rootIdx = NOTE_NAMES.indexOf(rootNote);
    const rootMidi = 48 + rootIdx; // C3..B3 base

    const drums = {
      kick: mergeStepArray(norm, (g) => g.drums.kick, routing.drums, 0.35),
      snare: mergeStepArray(norm, (g) => g.drums.snare, routing.snare || routing.drums, 0.34),
      hat: mergeStepArray(norm, (g) => g.drums.hat, routing.drums, 0.36),
      perc: mergeStepArray(norm, (g) => g.drums.perc, routing.drums, 0.3)
    };

    const bassPattern = mergeStepArray(norm, (g) => g.bassPattern, routing.bass, 0.34);
    const chordPattern = mergeStepArray(norm, (g) => g.chordPattern, routing.chords, 0.32);
    const melodyPattern = mergeStepArray(norm, (g) => g.melodyPattern, routing.lead, 0.33);

    // Build 4-bar chord progression (summary for ribbon)
    const progIndices = chordsGenre.progression || [0, 1, 2, 3];
    const chords = progIndices.map((idx) => {
      const cDef = scaleDef.chords[idx % scaleDef.chords.length];
      return {
        degree: cDef.deg,
        name: formatChordName(rootIdx, cDef),
        midiNotes: cDef.intervals.map((semi) => rootMidi + semi)
      };
    });

    function buildChordBarList(indices) {
      return indices.map((idx) => {
        const cDef = scaleDef.chords[idx % scaleDef.chords.length];
        return {
          degree: cDef.deg,
          name: formatChordName(rootIdx, cDef),
          midiNotes: cDef.intervals.map((semi) => rootMidi + semi)
        };
      });
    }

    function buildMelodyForChords(chordList, seedBump) {
      return chordList.map((chord, barIdx) => {
        const steps = [];
        let prevDeg = (barIdx + seedBump) % scaleDef.intervals.length;
        for (let s = 0; s < 16; s++) {
          if (!melodyPattern[s]) {
            steps.push(null);
            continue;
          }
          const delta = Math.floor(rng() * 5) - 2;
          prevDeg = Math.max(0, Math.min(scaleDef.intervals.length * 2 - 1, prevDeg + delta));
          const octaveBoost = Math.floor(prevDeg / scaleDef.intervals.length) * 12;
          const semi = scaleDef.intervals[prevDeg % scaleDef.intervals.length];
          steps.push(rootMidi + 12 + semi + octaveBoost);
        }
        return steps;
      });
    }

    function buildBassForChords(chordList) {
      return chordList.map((chord) => {
        const bassRoot = chord.midiNotes[0] - 12;
        return bassPattern.map((on, s) => {
          if (!on) return null;
          if (s === 14 && rng() > 0.45) return bassRoot + 7;
          if (s === 10 && rng() > 0.65) return bassRoot + 12;
          return bassRoot;
        });
      });
    }

    const SECTION_PROGS = {
      intro: [0, 2, 1, 3],
      verse1: [0, 1, 2, 0, 0, 4, 2, 3],
      prechorus: [1, 2, 0, 3],
      chorus: [0, 1, 4, 2, 5, 1, 2, 3],
      verse2: [0, 2, 1, 5, 1, 2, 3, 0],
      bridge: [1, 2, 0, 4, 5, 3, 1, 3],
      chorus2: [0, 1, 4, 2, 5, 1, 2, 3],
      outro: [0, 1, 2, 0]
    };

    const sectionChords = {};
    const sectionMelodies = {};
    const sectionBasses = {};
    Object.entries(SECTION_PROGS).forEach(([secId, idxs], idx) => {
      const cList = buildChordBarList(idxs);
      sectionChords[secId] = cList;
      sectionMelodies[secId] = buildMelodyForChords(cList, idx);
      sectionBasses[secId] = buildBassForChords(cList);
    });

    const ostinatoPattern = [1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 1, 0];

    // Generate 16-step melody offsets for 4-bar summary
    const melodyBars = buildMelodyForChords(chords, 0);
    const bassBars = buildBassForChords(chords);

    const hybridName = buildHybridName(norm);

    return {
      weights: norm,
      hybridName,
      bpm: Math.round(opts.bpm || bpmSum),
      key: rootNote,
      scale: scaleKey,
      scaleName: scaleDef.name,
      swing: Number(swingSum.toFixed(2)),
      drums,
      bassPattern,
      chordPattern,
      melodyPattern,
      ostinatoPattern,
      chords,
      melodyBars,
      bassBars,
      sectionChords,
      sectionMelodies,
      sectionBasses,
      timbres: {
        drums: drumsGenre.timbres.drums,
        bass: bassGenre.timbres.bass,
        chords: chordsGenre.timbres.chords,
        lead: leadGenre.timbres.lead,
        choir: dominant.timbres.choir,
        atmos: atmosGenre.timbres.atmos
      },
      fx: {
        reverb: Number(reverbSum.toFixed(2)),
        delay: Number(delaySum.toFixed(2)),
        cutoff: Math.round(cutoffSum),
        warmth: Number(warmthSum.toFixed(2)),
        choirBlend: Number(choirSum.toFixed(2))
      }
    };
  }

  Suite.NOTE_NAMES = NOTE_NAMES;
  Suite.SCALES = SCALES;
  Suite.GENRES = GENRES;
  Suite.FUSION_PRESETS = FUSION_PRESETS;
  Suite.normalizeWeights = normalizeWeights;
  Suite.fuseGenres = fuseGenres;
})(window);
