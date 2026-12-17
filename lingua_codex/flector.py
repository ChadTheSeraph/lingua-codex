"""Lingua Codex Conjugation and Declension Engine (`Flector`).

Generates the exact Classical and Vulgate Latin inflected ending for any noun
across all 5 declensions (singular/plural, 6 cases) and any verb across all
4 conjugations (including 3rd -io, deponents, and irregular verbs like `esse`,
`ire`, `ferre`, `velle`, `dare`, `facere`, `dicere`, `redire`, `fieri`).
Also powers `Lintor`'s automatic morphological fix suggestions.
"""

from __future__ import annotations

from typing import Any, Optional

from . import lexicon as _lexicon

VALID_CASES: tuple[str, ...] = (
    "nominative",
    "genitive",
    "dative",
    "accusative",
    "ablative",
    "vocative",
)

VALID_MOODS: tuple[str, ...] = (
    "imperative",
    "indicative",
    "subjunctive",
    "infinitive",
    "participle",
)

VALID_NUMBERS: tuple[str, ...] = ("singular", "plural")
VALID_TENSES: tuple[str, ...] = ("present", "imperfect", "future", "perfect")

# Comprehensive built-in lemma registry covering all starter, agent, tool, and Vulgate words.
# Merged dynamically with `lingua_codex.lexicon.LEMMAS` whenever available.
BUILTIN_LEMMAS: dict[str, dict[str, Any]] = {
    # --- Agents & Roles (Nouns) ---
    "magister": {"pos": "noun", "declension": 2, "gender": "m", "stem": "magistr", "nom_sg": "Magister", "meaning": "supervisor agent"},
    "explorator": {"pos": "noun", "declension": 3, "gender": "m", "stem": "explorator", "nom_sg": "Explorator", "meaning": "researcher agent"},
    "scriba": {"pos": "noun", "declension": 1, "gender": "m", "stem": "scrib", "nom_sg": "Scriba", "meaning": "writer agent"},
    "faber": {"pos": "noun", "declension": 2, "gender": "m", "stem": "fabr", "nom_sg": "Faber", "meaning": "builder agent"},
    "probator": {"pos": "noun", "declension": 3, "gender": "m", "stem": "probator", "nom_sg": "Probator", "meaning": "tester agent"},
    "flector": {"pos": "noun", "declension": 3, "gender": "m", "stem": "flector", "nom_sg": "Flector", "meaning": "inflection engine"},
    "lintor": {"pos": "noun", "declension": 3, "gender": "m", "stem": "lintor", "nom_sg": "Lintor", "meaning": "validator / linter"},
    "interpres": {"pos": "noun", "declension": 3, "gender": "m", "stem": "interpret", "nom_sg": "Interpres", "meaning": "bidirectional translator"},
    "pictor": {"pos": "noun", "declension": 3, "gender": "m", "stem": "pictor", "nom_sg": "Pictor", "meaning": "painter agent"},
    "servus": {"pos": "noun", "declension": 2, "gender": "m", "stem": "serv", "nom_sg": "servus", "meaning": "worker or subagent"},
    "nuntius": {"pos": "noun", "declension": 2, "gender": "m", "stem": "nunti", "nom_sg": "nuntius", "meaning": "messenger or message"},
    "deus": {"pos": "noun", "declension": 2, "gender": "m", "stem": "de", "nom_sg": "Deus", "meaning": "creator / authority in Vulgate formulas"},
    # --- Starter & Tool Nouns ---
    "fons": {"pos": "noun", "declension": 3, "gender": "m", "stem": "font", "i_stem": True, "nom_sg": "fons", "meaning": "source"},
    "summa": {"pos": "noun", "declension": 1, "gender": "f", "stem": "summ", "nom_sg": "summa", "meaning": "summary"},
    "summum": {"pos": "noun", "declension": 2, "gender": "n", "stem": "summ", "nom_sg": "summum", "meaning": "utmost or maximum"},
    "thema": {"pos": "noun", "declension": 3, "gender": "n", "stem": "themat", "nom_sg": "thema", "meaning": "topic"},
    "error": {"pos": "noun", "declension": 3, "gender": "m", "stem": "error", "nom_sg": "error", "meaning": "error"},
    "datum": {"pos": "noun", "declension": 2, "gender": "n", "stem": "dat", "nom_sg": "datum", "meaning": "data point"},
    "res": {"pos": "noun", "declension": 5, "gender": "f", "stem": "r", "nom_sg": "res", "meaning": "task or operation"},
    "lexicon": {"pos": "noun", "declension": 2, "gender": "n", "stem": "lexic", "nom_sg": "lexicon", "meaning": "lexicon module"},
    "machina": {"pos": "noun", "declension": 1, "gender": "f", "stem": "machin", "nom_sg": "machina", "meaning": "engine"},
    "tabula": {"pos": "noun", "declension": 1, "gender": "f", "stem": "tabul", "nom_sg": "tabula", "meaning": "visual studio / table"},
    "probatio": {"pos": "noun", "declension": 3, "gender": "f", "stem": "probation", "nom_sg": "probatio", "meaning": "test or verification"},
    "opus": {"pos": "noun", "declension": 3, "gender": "n", "stem": "oper", "nom_sg": "opus", "meaning": "work or program"},
    "programma": {"pos": "noun", "declension": 3, "gender": "n", "stem": "programmat", "nom_sg": "programma", "meaning": "program"},
    "codex": {"pos": "noun", "declension": 3, "gender": "m", "stem": "codic", "nom_sg": "codex", "meaning": "code or codebase"},
    "python": {"pos": "noun", "declension": 3, "gender": "m", "stem": "python", "nom_sg": "Python", "meaning": "Python runtime tool"},
    "interfacies": {"pos": "noun", "declension": 5, "gender": "f", "stem": "interfaci", "nom_sg": "Interfacies", "meaning": "UI / interface tool"},
    "memoria": {"pos": "noun", "declension": 1, "gender": "f", "stem": "memori", "nom_sg": "Memoria", "meaning": "memory"},
    "interrete": {"pos": "noun", "declension": 3, "gender": "n", "stem": "interret", "i_stem": True, "nom_sg": "Interrete", "meaning": "the web tool"},
    "synthesis": {"pos": "noun", "declension": 3, "gender": "f", "stem": "synthes", "greek_acc": "Synthesin", "nom_sg": "Synthesis", "meaning": "summarizer tool"},
    # --- Vulgate Nouns & Types ---
    "verbum": {"pos": "noun", "declension": 2, "gender": "n", "stem": "verb", "nom_sg": "verbum", "meaning": "string or token"},
    "numerus": {"pos": "noun", "declension": 2, "gender": "m", "stem": "numer", "nom_sg": "numerus", "meaning": "number"},
    "liber": {"pos": "noun", "declension": 2, "gender": "m", "stem": "libr", "nom_sg": "liber", "meaning": "file, module, or collection"},
    "nomen": {"pos": "noun", "declension": 3, "gender": "n", "stem": "nomin", "nom_sg": "nomen", "meaning": "identifier or variable name"},
    "lex": {"pos": "noun", "declension": 3, "gender": "f", "stem": "leg", "nom_sg": "lex", "meaning": "rule, constraint, or schema"},
    "signum": {"pos": "noun", "declension": 2, "gender": "n", "stem": "sign", "nom_sg": "signum", "meaning": "flag or boolean marker"},
    "arca": {"pos": "noun", "declension": 1, "gender": "f", "stem": "arc", "nom_sg": "arca", "meaning": "container or object"},
    "via": {"pos": "noun", "declension": 1, "gender": "f", "stem": "vi", "nom_sg": "via", "meaning": "path or route"},
    "veritas": {"pos": "noun", "declension": 3, "gender": "f", "stem": "veritat", "nom_sg": "veritas", "meaning": "true (boolean truth)"},
    "falsum": {"pos": "noun", "declension": 2, "gender": "n", "stem": "fals", "nom_sg": "falsum", "meaning": "false (boolean falsehood)"},
    "nihil": {"pos": "noun", "declension": "indeclinable", "gender": "n", "stem": "nihil", "nom_sg": "nihil", "meaning": "null"},
    "lux": {"pos": "noun", "declension": 3, "gender": "f", "stem": "luc", "nom_sg": "lux", "meaning": "light / output signal"},
    "tenebra": {"pos": "noun", "declension": 1, "gender": "f", "stem": "tenebr", "nom_sg": "tenebra", "meaning": "darkness / unparsed noise"},
    "principium": {"pos": "noun", "declension": 2, "gender": "n", "stem": "principi", "nom_sg": "principium", "meaning": "beginning / entry point"},
    "dies": {"pos": "noun", "declension": 5, "gender": "m", "stem": "di", "nom_sg": "dies", "meaning": "day / loop iteration"},
    "cursus": {"pos": "noun", "declension": 4, "gender": "m", "stem": "curs", "nom_sg": "cursus", "meaning": "course or workflow run"},
    "status": {"pos": "noun", "declension": 4, "gender": "m", "stem": "stat", "nom_sg": "status", "meaning": "state or status"},
    "fructus": {"pos": "noun", "declension": 4, "gender": "m", "stem": "fruct", "nom_sg": "fructus", "meaning": "result or fruit"},
    "cornu": {"pos": "noun", "declension": 4, "gender": "n", "stem": "corn", "nom_sg": "cornu", "meaning": "horn / branch"},
    "exemplum": {"pos": "noun", "declension": 2, "gender": "n", "stem": "exempl", "nom_sg": "exemplum", "meaning": "example or test case"},
    "instrumentum": {"pos": "noun", "declension": 2, "gender": "n", "stem": "instrument", "nom_sg": "instrumentum", "meaning": "tool or instrument"},
    "modulus": {"pos": "noun", "declension": 2, "gender": "m", "stem": "modul", "nom_sg": "modulus", "meaning": "module"},
    "vulgata": {"pos": "noun", "declension": 1, "gender": "f", "stem": "vulgat", "nom_sg": "Vulgata", "meaning": "the Latin Vulgate"},
    # --- Sacred Geometry Nouns & Adjectives ---
    "flos": {"pos": "noun", "declension": 3, "gender": "m", "stem": "flor", "nom_sg": "flos", "meaning": "Flower of Life (FlosVitae)"},
    "semen": {"pos": "noun", "declension": 3, "gender": "n", "stem": "semin", "nom_sg": "semen", "meaning": "Seed of Life (SemenVitae)"},
    "cubus": {"pos": "noun", "declension": 2, "gender": "m", "stem": "cub", "nom_sg": "cubus", "meaning": "Metatron's Cube (CubusMetatronis)"},
    "mandala": {"pos": "noun", "declension": 1, "gender": "f", "stem": "mandal", "nom_sg": "mandala", "meaning": "Sri Yantra Mandala (SriYantra)"},
    "stella": {"pos": "noun", "declension": 1, "gender": "f", "stem": "stell", "nom_sg": "stella", "meaning": "Star Tetrahedron (StellaOctangula)"},
    "arbor": {"pos": "noun", "declension": 3, "gender": "f", "stem": "arbor", "nom_sg": "arbor", "meaning": "Tree of Life (ArborVitae)"},
    "torus": {"pos": "noun", "declension": 2, "gender": "m", "stem": "tor", "nom_sg": "torus", "meaning": "Sacred Torus (TorusSacer)"},
    "vesica": {"pos": "noun", "declension": 1, "gender": "f", "stem": "vesic", "nom_sg": "vesica", "meaning": "Vesica Piscis (VesicaPiscis)"},
    "stratum": {"pos": "noun", "declension": 2, "gender": "n", "stem": "strat", "nom_sg": "stratum", "meaning": "geometry layer"},
    "fundamentum": {"pos": "noun", "declension": 2, "gender": "n", "stem": "fundament", "nom_sg": "fundamentum", "meaning": "canvas foundation"},
    "craticula": {"pos": "noun", "declension": 1, "gender": "f", "stem": "craticul", "nom_sg": "craticula", "meaning": "Golden Ratio grid"},
    "color": {"pos": "noun", "declension": 3, "gender": "m", "stem": "color", "nom_sg": "color", "meaning": "pigment color"},
    "magnitudo": {"pos": "noun", "declension": 3, "gender": "f", "stem": "magnitudin", "nom_sg": "magnitudo", "meaning": "radius size"},
    "ordo": {"pos": "noun", "declension": 3, "gender": "m", "stem": "ordin", "nom_sg": "ordo", "meaning": "recursion order"},
    "angulus": {"pos": "noun", "declension": 2, "gender": "m", "stem": "angul", "nom_sg": "angulus", "meaning": "rotation angle"},
    "linea": {"pos": "noun", "declension": 1, "gender": "f", "stem": "line", "nom_sg": "linea", "meaning": "stroke line"},
    "lumen": {"pos": "noun", "declension": 3, "gender": "n", "stem": "lumin", "nom_sg": "lumen", "meaning": "luminous opacity"},
    "circinus": {"pos": "noun", "declension": 2, "gender": "m", "stem": "circin", "nom_sg": "Circinus", "meaning": "compass tool"},
    "regula": {"pos": "noun", "declension": 1, "gender": "f", "stem": "regul", "nom_sg": "Regula", "meaning": "straightedge rule tool"},
    "pennicillus": {"pos": "noun", "declension": 2, "gender": "m", "stem": "pennicill", "nom_sg": "Pennicillus", "meaning": "painter's brush tool"},
    "sectio": {"pos": "noun", "declension": 3, "gender": "f", "stem": "section", "nom_sg": "Sectio", "meaning": "Golden Ratio divider tool"},
    "rotatio": {"pos": "noun", "declension": 3, "gender": "f", "stem": "rotation", "nom_sg": "Rotatio", "meaning": "astrolabe rotator tool"},
    "scala": {"pos": "noun", "declension": 1, "gender": "f", "stem": "scal", "nom_sg": "Scala", "meaning": "proportional scale tool"},
    "fulgor": {"pos": "noun", "declension": 3, "gender": "m", "stem": "fulgor", "nom_sg": "Fulgor", "meaning": "luminous additive glow tool"},
    "umbra": {"pos": "noun", "declension": 1, "gender": "f", "stem": "umbr", "nom_sg": "Umbra", "meaning": "shadow multiply blend tool"},
    "tegumentum": {"pos": "noun", "declension": 2, "gender": "n", "stem": "tegument", "nom_sg": "Tegumentum", "meaning": "screen overlay blend tool"},
    "differentia": {"pos": "noun", "declension": 1, "gender": "f", "stem": "differenti", "nom_sg": "Differentia", "meaning": "interference difference blend tool"},
    "primus": {"pos": "noun", "declension": 2, "gender": "m", "stem": "prim", "nom_sg": "primus", "meaning": "first"},
    "secundus": {"pos": "noun", "declension": 2, "gender": "m", "stem": "secund", "nom_sg": "secundus", "meaning": "second"},
    "tertius": {"pos": "noun", "declension": 2, "gender": "m", "stem": "terti", "nom_sg": "tertius", "meaning": "third"},
    "quartus": {"pos": "noun", "declension": 2, "gender": "m", "stem": "quart", "nom_sg": "quartus", "meaning": "fourth"},
    "quintus": {"pos": "noun", "declension": 2, "gender": "m", "stem": "quint", "nom_sg": "quintus", "meaning": "fifth"},
    "sextus": {"pos": "noun", "declension": 2, "gender": "m", "stem": "sext", "nom_sg": "sextus", "meaning": "sixth"},
    "nullus": {"pos": "noun", "declension": 2, "gender": "m", "stem": "null", "nom_sg": "nullus", "meaning": "none / zero"},
    "aureus": {"pos": "noun", "declension": 2, "gender": "m", "stem": "aure", "nom_sg": "aureus", "meaning": "golden"},
    "caeruleus": {"pos": "noun", "declension": 2, "gender": "m", "stem": "caerule", "nom_sg": "caeruleus", "meaning": "celestial cyan"},
    "purpureus": {"pos": "noun", "declension": 2, "gender": "m", "stem": "purpure", "nom_sg": "purpureus", "meaning": "aether violet"},
    "smaragdinus": {"pos": "noun", "declension": 2, "gender": "m", "stem": "smaragdin", "nom_sg": "smaragdinus", "meaning": "hermetic emerald"},
    "ruber": {"pos": "noun", "declension": 2, "gender": "m", "stem": "rubr", "nom_sg": "ruber", "meaning": "alchemical rose"},
    "argenteus": {"pos": "noun", "declension": 2, "gender": "m", "stem": "argente", "nom_sg": "argenteus", "meaning": "lunar silver"},
    "cupreus": {"pos": "noun", "declension": 2, "gender": "m", "stem": "cupre", "nom_sg": "cupreus", "meaning": "solar copper"},
    "obscurus": {"pos": "noun", "declension": 2, "gender": "m", "stem": "obscur", "nom_sg": "obscurus", "meaning": "deep obsidian"},
    "maximus": {"pos": "noun", "declension": 2, "gender": "m", "stem": "maxim", "nom_sg": "maximus", "meaning": "vast scale"},
    "magnus": {"pos": "noun", "declension": 2, "gender": "m", "stem": "magn", "nom_sg": "magnus", "meaning": "grand scale"},
    "medius": {"pos": "noun", "declension": 2, "gender": "m", "stem": "medi", "nom_sg": "medius", "meaning": "medium scale"},
    "parvus": {"pos": "noun", "declension": 2, "gender": "m", "stem": "parv", "nom_sg": "parvus", "meaning": "compact scale"},
    "minimus": {"pos": "noun", "declension": 2, "gender": "m", "stem": "minim", "nom_sg": "minimus", "meaning": "inner seed scale"},
    "crassus": {"pos": "noun", "declension": 2, "gender": "m", "stem": "crass", "nom_sg": "crassus", "meaning": "bold stroke"},
    "densus": {"pos": "noun", "declension": 2, "gender": "m", "stem": "dens", "nom_sg": "densus", "meaning": "dense stroke"},
    "plenus": {"pos": "noun", "declension": 2, "gender": "m", "stem": "plen", "nom_sg": "plenus", "meaning": "full opacity"},
    "clarus": {"pos": "noun", "declension": 2, "gender": "m", "stem": "clar", "nom_sg": "clarus", "meaning": "clear opacity"},
    "occultus": {"pos": "noun", "declension": 2, "gender": "m", "stem": "occult", "nom_sg": "occultus", "meaning": "hidden"},
    "sacer": {"pos": "noun", "declension": 2, "gender": "m", "stem": "sacr", "nom_sg": "sacer", "meaning": "sacred"},
    "subtilis": {"pos": "noun", "declension": 3, "gender": "m", "stem": "subtil", "i_stem": True, "nom_sg": "subtilis", "meaning": "fine stroke"},
    "tenuis": {"pos": "noun", "declension": 3, "gender": "m", "stem": "tenu", "i_stem": True, "nom_sg": "tenuis", "meaning": "slender stroke"},
    # --- Starter & Vulgate Verbs ---
    "creare": {"pos": "verb", "conjugation": 1, "stem": "cre", "perf_stem": "creav", "supine_stem": "creat", "meaning": "create or construct"},
    "probare": {"pos": "verb", "conjugation": 1, "stem": "prob", "perf_stem": "probav", "supine_stem": "probat", "meaning": "approve"},
    "nuntiare": {"pos": "verb", "conjugation": 1, "stem": "nunti", "perf_stem": "nuntiav", "supine_stem": "nuntiat", "meaning": "report"},
    "verificare": {"pos": "verb", "conjugation": 1, "stem": "verific", "perf_stem": "verificav", "supine_stem": "verificat", "meaning": "verify"},
    "vocare": {"pos": "verb", "conjugation": 1, "stem": "voc", "perf_stem": "vocav", "supine_stem": "vocat", "meaning": "call a function or name"},
    "congregare": {"pos": "verb", "conjugation": 1, "stem": "congreg", "perf_stem": "congregav", "supine_stem": "congregat", "meaning": "collect into a list or group"},
    "numerare": {"pos": "verb", "conjugation": 1, "stem": "numer", "perf_stem": "numerav", "supine_stem": "numerat", "meaning": "count or iterate"},
    "servare": {"pos": "verb", "conjugation": 1, "stem": "serv", "perf_stem": "servav", "supine_stem": "servat", "meaning": "keep, store, or save state"},
    "iudicare": {"pos": "verb", "conjugation": 1, "stem": "iudic", "perf_stem": "iudicav", "supine_stem": "iudicat", "meaning": "evaluate or test a condition"},
    "orare": {"pos": "verb", "conjugation": 1, "stem": "or", "perf_stem": "orav", "supine_stem": "orat", "meaning": "trigger an event or request"},
    "dare": {"pos": "verb", "conjugation": 1, "stem": "d", "perf_stem": "ded", "supine_stem": "dat", "irregular": "dare", "meaning": "return a value or assign"},
    "conari": {"pos": "verb", "conjugation": 1, "stem": "con", "perf_stem": "conat", "supine_stem": "conat", "deponent": True, "meaning": "try or attempt"},
    "videre": {"pos": "verb", "conjugation": 2, "stem": "vid", "perf_stem": "vid", "supine_stem": "vis", "meaning": "inspect or read a value"},
    "delere": {"pos": "verb", "conjugation": 2, "stem": "del", "perf_stem": "delev", "supine_stem": "delet", "meaning": "delete or remove"},
    "manere": {"pos": "verb", "conjugation": 2, "stem": "man", "perf_stem": "mans", "supine_stem": "mans", "meaning": "wait or persist"},
    "colligere": {"pos": "verb", "conjugation": 3, "stem": "collig", "perf_stem": "colleg", "supine_stem": "collect", "meaning": "gather"},
    "redigere": {"pos": "verb", "conjugation": 3, "stem": "redig", "perf_stem": "redeg", "supine_stem": "redact", "meaning": "condense or reduce"},
    "tradere": {"pos": "verb", "conjugation": 3, "stem": "trad", "perf_stem": "tradid", "supine_stem": "tradit", "meaning": "hand over"},
    "reddere": {"pos": "verb", "conjugation": 3, "stem": "redd", "perf_stem": "reddid", "supine_stem": "reddit", "meaning": "return"},
    "quaerere": {"pos": "verb", "conjugation": 3, "stem": "quaer", "perf_stem": "quaesiv", "supine_stem": "quaesit", "meaning": "search or query"},
    "succedere": {"pos": "verb", "conjugation": 3, "stem": "succed", "perf_stem": "success", "supine_stem": "success", "meaning": "succeed"},
    "convertere": {"pos": "verb", "conjugation": 3, "stem": "convert", "perf_stem": "convert", "supine_stem": "convers", "meaning": "convert"},
    "cadere": {"pos": "verb", "conjugation": 3, "stem": "cad", "perf_stem": "cecid", "supine_stem": "cas", "meaning": "fall or fail"},
    "scribere": {"pos": "verb", "conjugation": 3, "stem": "scrib", "perf_stem": "scrips", "supine_stem": "script", "meaning": "write to a file or output"},
    "legere": {"pos": "verb", "conjugation": 3, "stem": "leg", "perf_stem": "leg", "supine_stem": "lect", "meaning": "read from a file or source"},
    "mittere": {"pos": "verb", "conjugation": 3, "stem": "mitt", "perf_stem": "mis", "supine_stem": "miss", "meaning": "send a message or launch a subagent"},
    "dividere": {"pos": "verb", "conjugation": 3, "stem": "divid", "perf_stem": "divis", "supine_stem": "divis", "meaning": "split a string or collection"},
    "dicere": {"pos": "verb", "conjugation": 3, "stem": "dic", "perf_stem": "dix", "supine_stem": "dict", "apocopated_imp": "dic", "meaning": "output or declare"},
    "ducere": {"pos": "verb", "conjugation": 3, "stem": "duc", "perf_stem": "dux", "supine_stem": "duct", "apocopated_imp": "duc", "meaning": "lead or guide"},
    "exstruere": {"pos": "verb", "conjugation": 3, "stem": "exstru", "perf_stem": "exstrux", "supine_stem": "exstruct", "meaning": "build or construct"},
    "facere": {"pos": "verb", "conjugation": "3-io", "stem": "fac", "perf_stem": "fec", "supine_stem": "fact", "apocopated_imp": "fac", "meaning": "make, create, or do"},
    "accipere": {"pos": "verb", "conjugation": "3-io", "stem": "accip", "perf_stem": "accep", "supine_stem": "accept", "meaning": "receive an argument or read input"},
    "incipere": {"pos": "verb", "conjugation": "3-io", "stem": "incip", "perf_stem": "incep", "supine_stem": "incept", "meaning": "begin"},
    "deficere": {"pos": "verb", "conjugation": "3-io", "stem": "defic", "perf_stem": "defec", "supine_stem": "defect", "meaning": "fail"},
    "invenire": {"pos": "verb", "conjugation": 4, "stem": "inven", "perf_stem": "inven", "supine_stem": "invent", "meaning": "find"},
    "vestire": {"pos": "verb", "conjugation": 4, "stem": "vest", "perf_stem": "vestiv", "supine_stem": "vestit", "meaning": "wrap or clothe"},
    "venire": {"pos": "verb", "conjugation": 4, "stem": "ven", "perf_stem": "ven", "supine_stem": "vent", "meaning": "come or begin a process"},
    # --- Sacred Geometry Verbs ---
    "delineare": {"pos": "verb", "conjugation": 1, "stem": "deline", "perf_stem": "delineav", "supine_stem": "delineat", "meaning": "draw or delineate"},
    "pingere": {"pos": "verb", "conjugation": 3, "stem": "ping", "perf_stem": "pinx", "supine_stem": "pict", "meaning": "paint or color"},
    "vertere": {"pos": "verb", "conjugation": 3, "stem": "vert", "perf_stem": "vert", "supine_stem": "vers", "meaning": "rotate or turn"},
    "scalare": {"pos": "verb", "conjugation": 1, "stem": "scal", "perf_stem": "scalav", "supine_stem": "scalat", "meaning": "scale or resize"},
    "ornare": {"pos": "verb", "conjugation": 1, "stem": "orn", "perf_stem": "ornav", "supine_stem": "ornat", "meaning": "adorn or refine"},
    "inscribere": {"pos": "verb", "conjugation": 3, "stem": "inscrib", "perf_stem": "inscrips", "supine_stem": "inscript", "meaning": "inscribe"},
    "componere": {"pos": "verb", "conjugation": 3, "stem": "compon", "perf_stem": "composu", "supine_stem": "composit", "meaning": "composite or arrange"},
    # --- Irregular Verbs ---
    "esse": {"pos": "verb", "conjugation": "irregular", "irregular": "esse", "meaning": "be"},
    "ire": {"pos": "verb", "conjugation": "irregular", "irregular": "ire", "meaning": "go"},
    "redire": {"pos": "verb", "conjugation": "irregular", "irregular": "redire", "meaning": "return or go back"},
    "ferre": {"pos": "verb", "conjugation": "irregular", "irregular": "ferre", "meaning": "bear or carry"},
    "velle": {"pos": "verb", "conjugation": "irregular", "irregular": "velle", "meaning": "will or wish"},
    "fieri": {"pos": "verb", "conjugation": "irregular", "irregular": "fieri", "meaning": "become or be made"},
}


# Irregular conjugation table: lemma -> mood -> tense -> number -> person -> form
IRREGULAR_VERBS: dict[str, dict[str, Any]] = {
    "esse": {
        "imperative": {
            "present": {"singular": {2: "es", 3: "esto"}, "plural": {2: "este", 3: "sunto"}},
        },
        "indicative": {
            "present": {
                "singular": {1: "sum", 2: "es", 3: "est"},
                "plural": {1: "sumus", 2: "estis", 3: "sunt"},
            },
            "imperfect": {
                "singular": {1: "eram", 2: "eras", 3: "erat"},
                "plural": {1: "eramus", 2: "eratis", 3: "erant"},
            },
            "future": {
                "singular": {1: "ero", 2: "eris", 3: "erit"},
                "plural": {1: "erimus", 2: "eritis", 3: "erunt"},
            },
            "perfect": {
                "singular": {1: "fui", 2: "fuisti", 3: "fuit"},
                "plural": {1: "fuimus", 2: "fuistis", 3: "fuerunt"},
            },
        },
        "subjunctive": {
            "present": {
                "singular": {1: "sim", 2: "sis", 3: "sit"},
                "plural": {1: "simus", 2: "sitis", 3: "sint"},
            },
            "imperfect": {
                "singular": {1: "essem", 2: "esses", 3: "esset"},
                "plural": {1: "essemus", 2: "essetis", 3: "essent"},
            },
            "perfect": {
                "singular": {1: "fuerim", 2: "fueris", 3: "fuerit"},
                "plural": {1: "fuerimus", 2: "fueritis", 3: "fuerint"},
            },
        },
        "infinitive": {"present": "esse", "perfect": "fuisse"},
        "participle": {"present": "ens", "future": "futurus"},
    },
    "ire": {
        "imperative": {
            "present": {"singular": {2: "i"}, "plural": {2: "ite"}},
        },
        "indicative": {
            "present": {
                "singular": {1: "eo", 2: "is", 3: "it"},
                "plural": {1: "imus", 2: "itis", 3: "eunt"},
            },
            "imperfect": {
                "singular": {1: "ibam", 2: "ibas", 3: "ibat"},
                "plural": {1: "ibamus", 2: "ibatis", 3: "ibant"},
            },
            "future": {
                "singular": {1: "ibo", 2: "ibis", 3: "ibit"},
                "plural": {1: "ibimus", 2: "ibitis", 3: "ibunt"},
            },
            "perfect": {
                "singular": {1: "ii", 2: "isti", 3: "iit"},
                "plural": {1: "iimus", 2: "istis", 3: "ierunt"},
            },
        },
        "subjunctive": {
            "present": {
                "singular": {1: "eam", 2: "eas", 3: "eat"},
                "plural": {1: "eamus", 2: "eatis", 3: "eant"},
            },
            "imperfect": {
                "singular": {1: "irem", 2: "ires", 3: "iret"},
                "plural": {1: "iremus", 2: "iretis", 3: "irent"},
            },
            "perfect": {
                "singular": {1: "ierim", 2: "ieris", 3: "ierit"},
                "plural": {1: "ierimus", 2: "ieritis", 3: "ierint"},
            },
        },
        "infinitive": {"present": "ire", "perfect": "iisse"},
        "participle": {"present": "iens", "perfect": "itus"},
    },
    "redire": {
        "imperative": {
            "present": {"singular": {2: "redi"}, "plural": {2: "redite"}},
        },
        "indicative": {
            "present": {
                "singular": {1: "redeo", 2: "redis", 3: "redit"},
                "plural": {1: "redimus", 2: "reditis", 3: "redeunt"},
            },
            "imperfect": {
                "singular": {1: "redibam", 2: "redibas", 3: "redibat"},
                "plural": {1: "redibamus", 2: "redibatis", 3: "redibant"},
            },
            "future": {
                "singular": {1: "redibo", 2: "redibis", 3: "redibit"},
                "plural": {1: "redibimus", 2: "redibitis", 3: "redibunt"},
            },
            "perfect": {
                "singular": {1: "redii", 2: "rediisti", 3: "rediit"},
                "plural": {1: "rediimus", 2: "rediistis", 3: "redierunt"},
            },
        },
        "subjunctive": {
            "present": {
                "singular": {1: "redeam", 2: "redeas", 3: "redeat"},
                "plural": {1: "redeamus", 2: "redeatis", 3: "redeant"},
            },
            "imperfect": {
                "singular": {1: "redirem", 2: "redires", 3: "rediret"},
                "plural": {1: "rediremus", 2: "rediretis", 3: "redirent"},
            },
            "perfect": {
                "singular": {1: "redierim", 2: "redieris", 3: "redierit"},
                "plural": {1: "redierimus", 2: "redieritis", 3: "redierint"},
            },
        },
        "infinitive": {"present": "redire", "perfect": "rediisse"},
        "participle": {"present": "rediens", "perfect": "reditus"},
    },
    "ferre": {
        "imperative": {
            "present": {"singular": {2: "fer"}, "plural": {2: "ferte"}},
        },
        "indicative": {
            "present": {
                "singular": {1: "fero", 2: "fers", 3: "fert"},
                "plural": {1: "ferimus", 2: "fertis", 3: "ferunt"},
            },
            "imperfect": {
                "singular": {1: "ferebam", 2: "ferebas", 3: "ferebat"},
                "plural": {1: "ferebamus", 2: "ferebatis", 3: "ferebant"},
            },
            "future": {
                "singular": {1: "feram", 2: "feres", 3: "feret"},
                "plural": {1: "feremus", 2: "feretis", 3: "ferent"},
            },
            "perfect": {
                "singular": {1: "tuli", 2: "tulisti", 3: "tulit"},
                "plural": {1: "tulimus", 2: "tulistis", 3: "tulerunt"},
            },
        },
        "subjunctive": {
            "present": {
                "singular": {1: "feram", 2: "feras", 3: "ferat"},
                "plural": {1: "feramus", 2: "feratis", 3: "ferant"},
            },
            "imperfect": {
                "singular": {1: "ferrem", 2: "ferres", 3: "ferret"},
                "plural": {1: "ferremus", 2: "ferretis", 3: "ferrent"},
            },
            "perfect": {
                "singular": {1: "tulerim", 2: "tuleris", 3: "tulerit"},
                "plural": {1: "tulerimus", 2: "tuleritis", 3: "tulerint"},
            },
        },
        "infinitive": {"present": "ferre", "perfect": "tulisse"},
        "participle": {"present": "ferens", "perfect": "latus"},
    },
    "velle": {
        "imperative": {
            "present": {"singular": {2: "velis"}, "plural": {2: "velitis"}},
        },
        "indicative": {
            "present": {
                "singular": {1: "volo", 2: "vis", 3: "vult"},
                "plural": {1: "volumus", 2: "vultis", 3: "volunt"},
            },
            "imperfect": {
                "singular": {1: "volebam", 2: "volebas", 3: "volebat"},
                "plural": {1: "volebamus", 2: "volebatis", 3: "volebant"},
            },
            "future": {
                "singular": {1: "volam", 2: "voles", 3: "volet"},
                "plural": {1: "volemus", 2: "voletis", 3: "volent"},
            },
            "perfect": {
                "singular": {1: "volui", 2: "voluisti", 3: "voluit"},
                "plural": {1: "voluimus", 2: "voluistis", 3: "voluerunt"},
            },
        },
        "subjunctive": {
            "present": {
                "singular": {1: "velim", 2: "velis", 3: "velit"},
                "plural": {1: "velimus", 2: "velitis", 3: "velint"},
            },
            "imperfect": {
                "singular": {1: "vellem", 2: "velles", 3: "vellet"},
                "plural": {1: "vellemus", 2: "velletis", 3: "vellent"},
            },
            "perfect": {
                "singular": {1: "voluerim", 2: "volueris", 3: "voluerit"},
                "plural": {1: "voluerimus", 2: "volueritis", 3: "voluerint"},
            },
        },
        "infinitive": {"present": "velle", "perfect": "voluisse"},
        "participle": {"present": "volens"},
    },
    "fieri": {
        "imperative": {
            "present": {"singular": {2: "fi"}, "plural": {2: "fite"}},
        },
        "indicative": {
            "present": {
                "singular": {1: "fio", 2: "fis", 3: "fit"},
                "plural": {1: "fimus", 2: "fitis", 3: "fiunt"},
            },
            "imperfect": {
                "singular": {1: "fiebam", 2: "fiebas", 3: "fiebat"},
                "plural": {1: "fiebamus", 2: "fiebatis", 3: "fiebant"},
            },
            "future": {
                "singular": {1: "fiam", 2: "fies", 3: "fiet"},
                "plural": {1: "fiemus", 2: "fietis", 3: "fient"},
            },
            "perfect": {
                "singular": {1: "factus sum", 2: "factus es", 3: "factum est"},
                "plural": {1: "facti sumus", 2: "facti estis", 3: "facta sunt"},
            },
        },
        "subjunctive": {
            "present": {
                "singular": {1: "fiam", 2: "fias", 3: "fiat"},
                "plural": {1: "fiamus", 2: "fiatis", 3: "fiant"},
            },
            "imperfect": {
                "singular": {1: "fierem", 2: "fieres", 3: "fieret"},
                "plural": {1: "fieremus", 2: "fieretis", 3: "fierent"},
            },
            "perfect": {
                "singular": {1: "factus sim", 2: "factus sis", 3: "factum sit"},
                "plural": {1: "facti simus", 2: "facti sitis", 3: "facta sint"},
            },
        },
        "infinitive": {"present": "fieri", "perfect": "factum esse"},
        "participle": {"present": "fiens", "perfect": "factus"},
    },
}


_CACHED_LEMMAS: Optional[dict[str, dict[str, Any]]] = None
_REVERSE_IDENTITY_INDEX: Optional[dict[str, dict[str, Any]]] = None


def get_lemmas() -> dict[str, dict[str, Any]]:
    """Return the unified lemma dictionary merging `BUILTIN_LEMMAS` and `lexicon.LEMMAS`."""
    global _CACHED_LEMMAS
    if _CACHED_LEMMAS is not None:
        return _CACHED_LEMMAS

    merged = {k.lower(): dict(v) for k, v in BUILTIN_LEMMAS.items()}
    ext_lemmas = getattr(_lexicon, "LEMMAS", None)
    if isinstance(ext_lemmas, dict):
        for k, v in ext_lemmas.items():
            key_lower = k.lower()
            if key_lower in merged and isinstance(v, dict):
                merged[key_lower].update(v)
            elif isinstance(v, dict):
                merged[key_lower] = dict(v)
    _CACHED_LEMMAS = merged
    return _CACHED_LEMMAS


def _infer_noun_meta(lemma: str) -> dict[str, Any]:
    """Infer declension, gender, and stem for an arbitrary Latin noun lemma."""
    lemmas = get_lemmas()
    low = lemma.strip().lower()
    if low in lemmas and lemmas[low].get("pos") == "noun":
        return dict(lemmas[low])

    # Morphological stem & declension inference for unknown Latin nouns
    if low.endswith("ae") and len(low) > 3:
        return {"pos": "noun", "declension": 1, "gender": "f", "stem": low[:-2], "nom_sg": lemma}
    if low.endswith("a"):
        return {"pos": "noun", "declension": 1, "gender": "f", "stem": low[:-1], "nom_sg": lemma}
    if low.endswith("us"):
        return {"pos": "noun", "declension": 2, "gender": "m", "stem": low[:-2], "nom_sg": lemma}
    if low.endswith("um"):
        return {"pos": "noun", "declension": 2, "gender": "n", "stem": low[:-2], "nom_sg": lemma}
    if low.endswith("er"):
        stem = low[:-2] + "r" if len(low) > 4 else low
        return {"pos": "noun", "declension": 2, "gender": "m", "stem": stem, "nom_sg": lemma}
    if low.endswith("u"):
        return {"pos": "noun", "declension": 4, "gender": "n", "stem": low[:-1], "nom_sg": lemma}
    if low.endswith("es") and low in {"res", "dies", "spes", "fides", "facies", "series", "species"}:
        return {"pos": "noun", "declension": 5, "gender": "f", "stem": low[:-2], "nom_sg": lemma}
    if low.endswith("io"):
        return {"pos": "noun", "declension": 3, "gender": "f", "stem": low + "n", "nom_sg": lemma}
    if low.endswith("tas"):
        return {"pos": "noun", "declension": 3, "gender": "f", "stem": low[:-1] + "t", "nom_sg": lemma}
    if low.endswith("or"):
        return {"pos": "noun", "declension": 3, "gender": "m", "stem": low, "nom_sg": lemma}
    if low.endswith("men"):
        return {"pos": "noun", "declension": 3, "gender": "n", "stem": low[:-3] + "min", "nom_sg": lemma}
    if low.endswith("x"):
        return {"pos": "noun", "declension": 3, "gender": "f", "stem": low[:-1] + "c", "nom_sg": lemma}
    return {"pos": "noun", "declension": 3, "gender": "m", "stem": low, "nom_sg": lemma}


def inflect_noun(
    lemma: str,
    case: str = "accusative",
    number: str = "singular",
    declension: Optional[int | str] = None,
    gender: Optional[str] = None,
) -> dict[str, Any]:
    """Generate the inflected form for any Latin noun across all 5 declensions.

    Args:
        lemma: Dictionary headword (e.g., `"liber"`, `"machina"`, `"fons"`, `"cursus"`, `"res"`).
        case: One of `"nominative"`, `"genitive"`, `"dative"`, `"accusative"`, `"ablative"`, `"vocative"`.
        number: Either `"singular"` or `"plural"`.
        declension: Optional override (`1`, `2`, `3`, `4`, `5`, or `"indeclinable"`).
        gender: Optional override (`"m"`, `"f"`, `"n"`).

    Returns:
        `{"lemma": str, "form": str, "declension": int|str, "gender": str, "case": str, "number": str, "ending": str, "rule": str}`
    """
    norm_case = case.strip().lower()
    norm_num = number.strip().lower()
    if norm_case not in VALID_CASES:
        raise ValueError(f"Invalid case '{case}'. Must be one of {VALID_CASES}.")
    if norm_num not in VALID_NUMBERS:
        raise ValueError(f"Invalid number '{number}'. Must be one of {VALID_NUMBERS}.")

    meta = _infer_noun_meta(lemma)
    decl = declension if declension is not None else meta.get("declension", 3)
    gen = (gender or meta.get("gender", "m")).lower()
    stem = str(meta.get("stem", lemma.lower()))
    nom_sg = str(meta.get("nom_sg", lemma))
    preserve_cap = lemma[:1].isupper()

    if decl == "indeclinable" or lemma.strip().lower() == "nihil":
        form = lemma.strip()
        return {
            "lemma": lemma,
            "form": form,
            "declension": "indeclinable",
            "gender": gen,
            "case": norm_case,
            "number": norm_num,
            "ending": "",
            "rule": f"Indeclinable noun '{lemma}' remains '{form}' in all cases.",
        }

    decl_int = int(decl)
    ending = ""
    form = ""

    if decl_int == 1:
        endings = {
            "singular": {
                "nominative": "a",
                "genitive": "ae",
                "dative": "ae",
                "accusative": "am",
                "ablative": "a",
                "vocative": "a",
            },
            "plural": {
                "nominative": "ae",
                "genitive": "arum",
                "dative": "is",
                "accusative": "as",
                "ablative": "is",
                "vocative": "ae",
            },
        }
        ending = endings[norm_num][norm_case]
        form = stem + ending

    elif decl_int == 2:
        if gen == "n":
            endings = {
                "singular": {
                    "nominative": "on" if nom_sg.lower().endswith("on") else "um",
                    "genitive": "i",
                    "dative": "o",
                    "accusative": "on" if nom_sg.lower().endswith("on") else "um",
                    "ablative": "o",
                    "vocative": "on" if nom_sg.lower().endswith("on") else "um",
                },
                "plural": {
                    "nominative": "a",
                    "genitive": "orum",
                    "dative": "is",
                    "accusative": "a",
                    "ablative": "is",
                    "vocative": "a",
                },
            }
            ending = endings[norm_num][norm_case]
            form = stem + ending
        else:
            is_er = nom_sg.lower().endswith("er")
            endings = {
                "singular": {
                    "nominative": "" if is_er else "us",
                    "genitive": "i",
                    "dative": "o",
                    "accusative": "um",
                    "ablative": "o",
                    "vocative": "" if is_er else "e",
                },
                "plural": {
                    "nominative": "i",
                    "genitive": "orum",
                    "dative": "is",
                    "accusative": "os",
                    "ablative": "is",
                    "vocative": "i",
                },
            }
            ending = endings[norm_num][norm_case]
            form = nom_sg.lower() if (norm_num == "singular" and norm_case in ("nominative", "vocative") and is_er) else (stem + ending)

    elif decl_int == 3:
        i_stem = bool(meta.get("i_stem", False))
        if gen == "n":
            if norm_num == "singular" and norm_case in ("nominative", "accusative", "vocative"):
                ending = ""
                form = nom_sg.lower()
            elif norm_num == "singular":
                endings_sg = {
                    "genitive": "is",
                    "dative": "i",
                    "ablative": "e" if not nom_sg.lower().endswith("rete") else "e",
                }
                ending = endings_sg[norm_case]
                form = stem + ending
            else:
                pl_nom_acc = "ia" if i_stem else "a"
                pl_gen = "ium" if i_stem else "um"
                endings_pl = {
                    "nominative": pl_nom_acc,
                    "genitive": pl_gen,
                    "dative": "ibus",
                    "accusative": pl_nom_acc,
                    "ablative": "ibus",
                    "vocative": pl_nom_acc,
                }
                ending = endings_pl[norm_case]
                form = stem + ending
        else:
            if norm_num == "singular" and norm_case in ("nominative", "vocative"):
                ending = ""
                form = nom_sg.lower()
            elif norm_num == "singular" and norm_case == "accusative" and meta.get("greek_acc"):
                ending = "in"
                form = str(meta["greek_acc"]).lower()
            elif norm_num == "singular":
                endings_sg = {
                    "genitive": "is",
                    "dative": "i",
                    "accusative": "em",
                    "ablative": "e",
                }
                ending = endings_sg[norm_case]
                form = stem + ending
            else:
                endings_pl = {
                    "nominative": "es",
                    "genitive": "ium" if i_stem else "um",
                    "dative": "ibus",
                    "accusative": "es",
                    "ablative": "ibus",
                    "vocative": "es",
                }
                ending = endings_pl[norm_case]
                form = stem + ending

    elif decl_int == 4:
        if gen == "n":
            endings = {
                "singular": {
                    "nominative": "u",
                    "genitive": "us",
                    "dative": "u",
                    "accusative": "u",
                    "ablative": "u",
                    "vocative": "u",
                },
                "plural": {
                    "nominative": "ua",
                    "genitive": "uum",
                    "dative": "ibus",
                    "accusative": "ua",
                    "ablative": "ibus",
                    "vocative": "ua",
                },
            }
        else:
            endings = {
                "singular": {
                    "nominative": "us",
                    "genitive": "us",
                    "dative": "ui",
                    "accusative": "um",
                    "ablative": "u",
                    "vocative": "us",
                },
                "plural": {
                    "nominative": "us",
                    "genitive": "uum",
                    "dative": "ibus",
                    "accusative": "us",
                    "ablative": "ibus",
                    "vocative": "us",
                },
            }
        ending = endings[norm_num][norm_case]
        form = stem + ending

    elif decl_int == 5:
        endings = {
            "singular": {
                "nominative": "es",
                "genitive": "ei",
                "dative": "ei",
                "accusative": "em",
                "ablative": "e",
                "vocative": "es",
            },
            "plural": {
                "nominative": "es",
                "genitive": "erum",
                "dative": "ebus",
                "accusative": "es",
                "ablative": "ebus",
                "vocative": "es",
            },
        }
        ending = endings[norm_num][norm_case]
        form = stem + ending

    else:
        raise ValueError(f"Unsupported declension '{decl}'. Must be 1..5 or 'indeclinable'.")

    if preserve_cap and form:
        form = form[0].upper() + form[1:]

    ending_display = f"-{ending}" if ending else "(zero/stem)"
    rule = (
        f"Declension {decl_int} ({gen}.) {norm_case} {norm_num}: "
        f"stem '{stem}-' + ending '{ending_display}' -> '{form}'."
    )
    return {
        "lemma": lemma,
        "form": form,
        "declension": decl_int,
        "gender": gen,
        "case": norm_case,
        "number": norm_num,
        "ending": ending_display,
        "rule": rule,
    }


def _infer_verb_meta(lemma: str) -> dict[str, Any]:
    """Infer conjugation class and stems for any Latin verb lemma."""
    lemmas = get_lemmas()
    low = lemma.strip().lower()
    if low in lemmas and lemmas[low].get("pos") == "verb":
        return dict(lemmas[low])

    if low in IRREGULAR_VERBS:
        return {"pos": "verb", "conjugation": "irregular", "irregular": low, "stem": low}

    if low.endswith("ari"):
        stem = low[:-3]
        return {
            "pos": "verb",
            "conjugation": 1,
            "stem": stem,
            "perf_stem": stem + "at",
            "supine_stem": stem + "at",
            "deponent": True,
        }
    if low.endswith("are"):
        stem = low[:-3]
        return {
            "pos": "verb",
            "conjugation": 1,
            "stem": stem,
            "perf_stem": stem + "av",
            "supine_stem": stem + "at",
        }
    if low.endswith("ire"):
        stem = low[:-3]
        return {
            "pos": "verb",
            "conjugation": 4,
            "stem": stem,
            "perf_stem": stem + "iv",
            "supine_stem": stem + "it",
        }
    if low.endswith("ere"):
        stem = low[:-3]
        # Default to 3rd conjugation unless known 2nd conjugation
        if low in {"videre", "delere", "manere", "habere", "monere", "tenere", "docere", "movere"}:
            return {
                "pos": "verb",
                "conjugation": 2,
                "stem": stem,
                "perf_stem": stem + "u",
                "supine_stem": stem + "it",
            }
        return {
            "pos": "verb",
            "conjugation": 3,
            "stem": stem,
            "perf_stem": stem + "s",
            "supine_stem": stem + "t",
        }

    return {
        "pos": "verb",
        "conjugation": 1,
        "stem": low,
        "perf_stem": low + "av",
        "supine_stem": low + "at",
    }


def inflect_verb(
    lemma: str,
    mood: str = "imperative",
    number: str = "singular",
    person: int = 2,
    tense: str = "present",
    conjugation: Optional[int | str] = None,
) -> dict[str, Any]:
    """Generate the inflected form for any Latin verb across all 4 conjugations and irregulars.

    Args:
        lemma: Present active infinitive (e.g., `"scribere"`, `"creare"`, `"videre"`, `"invenire"`, `"esse"`).
        mood: One of `"imperative"`, `"indicative"`, `"subjunctive"`, `"infinitive"`, `"participle"`.
        number: `"singular"` or `"plural"`.
        person: `1`, `2`, or `3` (defaults to `2` for imperative, or `3` if agent-driven).
        tense: `"present"`, `"imperfect"`, `"future"`, or `"perfect"`.
        conjugation: Optional override (`1`, `2`, `3`, `"3-io"`, `4`, `"irregular"`).

    Returns:
        `{"lemma": str, "form": str, "conjugation": int|str, "mood": str, "tense": str, "person": int, "number": str, "ending": str, "rule": str}`
    """
    norm_mood = mood.strip().lower()
    norm_num = number.strip().lower()
    norm_tense = tense.strip().lower()
    if norm_mood not in VALID_MOODS:
        raise ValueError(f"Invalid mood '{mood}'. Must be one of {VALID_MOODS}.")
    if norm_num not in VALID_NUMBERS:
        raise ValueError(f"Invalid number '{number}'. Must be one of {VALID_NUMBERS}.")
    if norm_tense not in VALID_TENSES:
        raise ValueError(f"Invalid tense '{tense}'. Must be one of {VALID_TENSES}.")
    if person not in (1, 2, 3):
        raise ValueError(f"Invalid person '{person}'. Must be 1, 2, or 3.")

    preserve_cap = lemma[:1].isupper()
    meta = _infer_verb_meta(lemma)
    conj = conjugation if conjugation is not None else meta.get("conjugation", 3)
    irreg_key = meta.get("irregular")

    # 1. Check irregular table first
    if irreg_key and irreg_key in IRREGULAR_VERBS:
        irreg_entry = IRREGULAR_VERBS[irreg_key]
        if norm_mood in ("infinitive", "participle"):
            tense_map = irreg_entry.get(norm_mood, {})
            form = str(tense_map.get(norm_tense) or tense_map.get("present") or lemma.lower())
        else:
            mood_map = irreg_entry.get(norm_mood, {})
            tense_map = mood_map.get(norm_tense) or mood_map.get("present", {})
            num_map = tense_map.get(norm_num, {})
            form = str(num_map.get(person) or num_map.get(2) or num_map.get(3) or lemma.lower())
        if preserve_cap and form:
            form = form[0].upper() + form[1:]
        return {
            "lemma": lemma,
            "form": form,
            "conjugation": "irregular",
            "mood": norm_mood,
            "tense": norm_tense,
            "person": person,
            "number": norm_num,
            "ending": "(irregular)",
            "rule": f"Irregular verb '{lemma.lower()}' ({norm_mood} {norm_tense} {person}p {norm_num}) -> '{form}'.",
        }

    stem = str(meta.get("stem", lemma.lower()[:-3]))
    perf_stem = str(meta.get("perf_stem", stem + "v"))
    supine_stem = str(meta.get("supine_stem", stem + "t"))
    is_deponent = bool(meta.get("deponent", False))

    # 2. Deponent verb handling (e.g., `conari`)
    if is_deponent:
        if norm_mood == "infinitive":
            form = stem + "ari"
            ending = "-ari"
        elif norm_mood == "participle":
            form = (supine_stem + "us") if norm_tense == "perfect" else (stem + "ans")
            ending = "-us" if norm_tense == "perfect" else "-ans"
        elif norm_mood == "imperative":
            ending = "are" if norm_num == "singular" else "amini"
            form = stem + ending
            ending = "-" + ending
        elif norm_mood == "indicative":
            endings = {
                "singular": {1: "or", 2: "aris", 3: "atur"},
                "plural": {1: "amur", 2: "amini", 3: "antur"},
            }
            e = endings[norm_num][person]
            form = stem + e
            ending = "-" + e
        else:  # subjunctive
            endings = {
                "singular": {1: "er", 2: "eris", 3: "etur"},
                "plural": {1: "emur", 2: "emini", 3: "entur"},
            }
            e = endings[norm_num][person]
            form = stem + e
            ending = "-" + e

        if preserve_cap and form:
            form = form[0].upper() + form[1:]
        return {
            "lemma": lemma,
            "form": form,
            "conjugation": f"{conj} (deponent)",
            "mood": norm_mood,
            "tense": norm_tense,
            "person": person,
            "number": norm_num,
            "ending": ending,
            "rule": f"Deponent conjugation {conj} ({norm_mood} {norm_tense} {person}p {norm_num}): stem '{stem}-' + '{ending}' -> '{form}'.",
        }

    # 3. Infinitive and Participle moods
    if norm_mood == "infinitive":
        if norm_tense == "perfect":
            ending = "isse"
            form = perf_stem + ending
        else:
            inf_endings = {1: "are", 2: "ere", 3: "ere", "3-io": "ere", 4: "ire"}
            ending = inf_endings.get(conj, "ere")
            form = stem + ending
        if preserve_cap and form:
            form = form[0].upper() + form[1:]
        return {
            "lemma": lemma,
            "form": form,
            "conjugation": conj,
            "mood": norm_mood,
            "tense": norm_tense,
            "person": person,
            "number": norm_num,
            "ending": f"-{ending}",
            "rule": f"Conjugation {conj} {norm_tense} infinitive -> '{form}'.",
        }

    if norm_mood == "participle":
        if norm_tense == "perfect":
            ending = "us" if norm_num == "singular" else "i"
            form = supine_stem + ending
        elif norm_tense == "future":
            ending = "urus" if norm_num == "singular" else "uri"
            form = supine_stem + ending
        else:
            part_map = {1: "ans", 2: "ens", 3: "ens", "3-io": "iens", 4: "iens"}
            part_pl = {1: "antes", 2: "entes", 3: "entes", "3-io": "ientes", 4: "ientes"}
            ending = part_map.get(conj, "ens") if norm_num == "singular" else part_pl.get(conj, "entes")
            form = stem + ending
        if preserve_cap and form:
            form = form[0].upper() + form[1:]
        return {
            "lemma": lemma,
            "form": form,
            "conjugation": conj,
            "mood": norm_mood,
            "tense": norm_tense,
            "person": person,
            "number": norm_num,
            "ending": f"-{ending}",
            "rule": f"Conjugation {conj} {norm_tense} participle ({norm_num}) -> '{form}'.",
        }

    # 4. Imperative mood
    if norm_mood == "imperative":
        apocopated = meta.get("apocopated_imp")
        if norm_num == "singular" and person == 2 and apocopated:
            form = str(apocopated)
            ending = "(apocopated)"
            rule_text = f"Classical apocopated 2nd singular imperative of '{lemma.lower()}' -> '{form}'."
        else:
            imp_endings: dict[int | str, dict[str, str]] = {
                1: {"singular": "a", "plural": "ate"},
                2: {"singular": "e", "plural": "ete"},
                3: {"singular": "e", "plural": "ite"},
                "3-io": {"singular": "e", "plural": "ite"},
                4: {"singular": "i", "plural": "ite"},
            }
            raw_end = imp_endings.get(conj, imp_endings[3])[norm_num]
            ending = f"-{raw_end}"
            form = stem + raw_end
            rule_text = f"Conjugation {conj} imperative {norm_num}: stem '{stem}-' + '{ending}' -> '{form}'."
        if preserve_cap and form:
            form = form[0].upper() + form[1:]
        return {
            "lemma": lemma,
            "form": form,
            "conjugation": conj,
            "mood": norm_mood,
            "tense": "present",
            "person": person,
            "number": norm_num,
            "ending": ending,
            "rule": rule_text,
        }

    # 5. Perfect tense (Indicative and Subjunctive share `perf_stem`)
    if norm_tense == "perfect":
        if norm_mood == "indicative":
            perf_ind = {
                "singular": {1: "i", 2: "isti", 3: "it"},
                "plural": {1: "imus", 2: "istis", 3: "erunt"},
            }
            raw_end = perf_ind[norm_num][person]
        else:
            perf_subj = {
                "singular": {1: "erim", 2: "eris", 3: "erit"},
                "plural": {1: "erimus", 2: "eritis", 3: "erint"},
            }
            raw_end = perf_subj[norm_num][person]
        form = perf_stem + raw_end
        if preserve_cap and form:
            form = form[0].upper() + form[1:]
        return {
            "lemma": lemma,
            "form": form,
            "conjugation": conj,
            "mood": norm_mood,
            "tense": norm_tense,
            "person": person,
            "number": norm_num,
            "ending": f"-{raw_end}",
            "rule": f"Conjugation {conj} perfect {norm_mood} ({person}p {norm_num}): perfect stem '{perf_stem}-' + '-{raw_end}' -> '{form}'.",
        }

    # 6. Imperfect tense
    if norm_tense == "imperfect":
        if norm_mood == "indicative":
            impf_theme = {1: "aba", 2: "eba", 3: "eba", "3-io": "ieba", 4: "ieba"}[conj]
            pers_end = {
                "singular": {1: "m", 2: "s", 3: "t"},
                "plural": {1: "mus", 2: "tis", 3: "nt"},
            }[norm_num][person]
            raw_end = impf_theme + pers_end
            form = stem + raw_end
        else:
            # Imperfect subjunctive = present infinitive + personal endings (-m, -s, -t, -mus, -tis, -nt)
            inf_base = lemma.strip().lower()
            pers_end = {
                "singular": {1: "m", 2: "s", 3: "t"},
                "plural": {1: "mus", 2: "tis", 3: "nt"},
            }[norm_num][person]
            raw_end = pers_end
            form = inf_base + pers_end
        if preserve_cap and form:
            form = form[0].upper() + form[1:]
        return {
            "lemma": lemma,
            "form": form,
            "conjugation": conj,
            "mood": norm_mood,
            "tense": norm_tense,
            "person": person,
            "number": norm_num,
            "ending": f"-{raw_end}",
            "rule": f"Conjugation {conj} imperfect {norm_mood} ({person}p {norm_num}) -> '{form}'.",
        }

    # 7. Future tense (Indicative)
    if norm_tense == "future" and norm_mood == "indicative":
        if conj in (1, 2):
            vow = "a" if conj == 1 else "e"
            fut_end = {
                "singular": {1: f"{vow}bo", 2: f"{vow}bis", 3: f"{vow}bit"},
                "plural": {1: f"{vow}bimus", 2: f"{vow}bitis", 3: f"{vow}bunt"},
            }[norm_num][person]
        else:
            prefix = "i" if conj in ("3-io", 4) else ""
            fut_end = {
                "singular": {1: f"{prefix}am", 2: f"{prefix}es", 3: f"{prefix}et"},
                "plural": {1: f"{prefix}emus", 2: f"{prefix}etis", 3: f"{prefix}ent"},
            }[norm_num][person]
        form = stem + fut_end
        if preserve_cap and form:
            form = form[0].upper() + form[1:]
        return {
            "lemma": lemma,
            "form": form,
            "conjugation": conj,
            "mood": norm_mood,
            "tense": norm_tense,
            "person": person,
            "number": norm_num,
            "ending": f"-{fut_end}",
            "rule": f"Conjugation {conj} future indicative ({person}p {norm_num}): stem '{stem}-' + '-{fut_end}' -> '{form}'.",
        }

    # 8. Present Indicative vs Present Subjunctive
    if norm_mood == "indicative":
        ind_table: dict[int | str, dict[str, dict[int, str]]] = {
            1: {
                "singular": {1: "o", 2: "as", 3: "at"},
                "plural": {1: "amus", 2: "atis", 3: "ant"},
            },
            2: {
                "singular": {1: "eo", 2: "es", 3: "et"},
                "plural": {1: "emus", 2: "etis", 3: "ent"},
            },
            3: {
                "singular": {1: "o", 2: "is", 3: "it"},
                "plural": {1: "imus", 2: "itis", 3: "unt"},
            },
            "3-io": {
                "singular": {1: "io", 2: "is", 3: "it"},
                "plural": {1: "imus", 2: "itis", 3: "iunt"},
            },
            4: {
                "singular": {1: "io", 2: "is", 3: "it"},
                "plural": {1: "imus", 2: "itis", 3: "iunt"},
            },
        }
        raw_end = ind_table.get(conj, ind_table[3])[norm_num][person]
    else:
        # Present Subjunctive ("We fear a liar": 1st conj -e-, 2nd -ea-, 3rd -a-, 3rd-io/4th -ia-)
        subj_table: dict[int | str, dict[str, dict[int, str]]] = {
            1: {
                "singular": {1: "em", 2: "es", 3: "et"},
                "plural": {1: "emus", 2: "etis", 3: "ent"},
            },
            2: {
                "singular": {1: "eam", 2: "eas", 3: "eat"},
                "plural": {1: "eamus", 2: "eatis", 3: "eant"},
            },
            3: {
                "singular": {1: "am", 2: "as", 3: "at"},
                "plural": {1: "amus", 2: "atis", 3: "ant"},
            },
            "3-io": {
                "singular": {1: "iam", 2: "ias", 3: "iat"},
                "plural": {1: "iamus", 2: "iatis", 3: "iant"},
            },
            4: {
                "singular": {1: "iam", 2: "ias", 3: "iat"},
                "plural": {1: "iamus", 2: "iatis", 3: "iant"},
            },
        }
        raw_end = subj_table.get(conj, subj_table[3])[norm_num][person]

    form = stem + raw_end
    if preserve_cap and form:
        form = form[0].upper() + form[1:]

    return {
        "lemma": lemma,
        "form": form,
        "conjugation": conj,
        "mood": norm_mood,
        "tense": "present",
        "person": person,
        "number": norm_num,
        "ending": f"-{raw_end}",
        "rule": f"Conjugation {conj} present {norm_mood} ({person}p {norm_num}): stem '{stem}-' + '-{raw_end}' -> '{form}'.",
    }


def inflect(
    lemma: str,
    *,
    case: Optional[str] = None,
    mood: Optional[str] = None,
    number: str = "singular",
    person: int = 2,
    tense: str = "present",
) -> dict[str, Any]:
    """Auto-dispatch a lemma to `inflect_noun` or `inflect_verb`."""
    lemmas = get_lemmas()
    low = lemma.strip().lower()

    if case is not None and mood is None:
        return inflect_noun(lemma, case=case, number=number)
    if mood is not None and case is None:
        return inflect_verb(lemma, mood=mood, number=number, person=person, tense=tense)

    if low in lemmas:
        if lemmas[low].get("pos") == "verb":
            return inflect_verb(
                lemma,
                mood=mood or "imperative",
                number=number,
                person=person,
                tense=tense,
            )
        return inflect_noun(lemma, case=case or "accusative", number=number)

    if low in IRREGULAR_VERBS or low.endswith(("are", "ere", "ire", "ari")):
        return inflect_verb(
            lemma,
            mood=mood or "imperative",
            number=number,
            person=person,
            tense=tense,
        )
    return inflect_noun(lemma, case=case or "accusative", number=number)


def _get_reverse_identity_index() -> dict[str, dict[str, Any]]:
    """Build (once) and return an O(1) lowercase surface-form -> identity dictionary."""
    global _REVERSE_IDENTITY_INDEX
    if _REVERSE_IDENTITY_INDEX is not None:
        return _REVERSE_IDENTITY_INDEX

    idx: dict[str, dict[str, Any]] = {}

    # 1. Pre-populate from reverse-inflected lemmas (lowest priority so explicit lexicon wins)
    lemmas = get_lemmas()
    for lemma_key, meta in lemmas.items():
        if meta.get("pos") == "verb":
            for m in ("imperative", "indicative", "subjunctive"):
                if m in ("indicative", "subjunctive"):
                    for num in ("singular", "plural"):
                        for t in ("future", "imperfect", "perfect"):
                            if m == "subjunctive" and t == "future":
                                continue
                            res = inflect_verb(lemma_key, mood=m, number=num, person=3, tense=t)
                            idx.setdefault(
                                res["form"].lower(),
                                {
                                    "pos": "verb",
                                    "lemma": lemma_key,
                                    "mood": m,
                                    "person": 3,
                                    "number": num,
                                    "tense": t,
                                },
                            )
                persons = (2,) if m == "imperative" else (3, 1, 2)
                for num in ("singular", "plural"):
                    for p in persons:
                        res = inflect_verb(lemma_key, mood=m, number=num, person=p, tense="present")
                        idx.setdefault(
                            res["form"].lower(),
                            {
                                "pos": "verb",
                                "lemma": lemma_key,
                                "mood": m,
                                "person": p,
                                "number": num,
                            },
                        )
            idx.setdefault(
                lemma_key.lower(),
                {
                    "pos": "verb",
                    "lemma": lemma_key,
                    "mood": "infinitive",
                    "person": 3,
                    "number": "singular",
                },
            )
        elif meta.get("pos") == "noun":
            canonical_lemma = str(meta.get("nom_sg", lemma_key))
            for num in ("singular", "plural"):
                for c in VALID_CASES:
                    res = inflect_noun(canonical_lemma, case=c, number=num)
                    idx.setdefault(
                        res["form"].lower(),
                        {
                            "pos": "noun",
                            "lemma": canonical_lemma,
                            "case": c,
                            "number": num,
                        },
                    )

    # 2. Override with explicit lexicon tables in exact precedence order: VERBS > AGENTS > TOOLS > NOUNS
    for surf, ninfo in getattr(_lexicon, "NOUNS", {}).items():
        low_s = surf.lower()
        num = (
            "plural"
            if low_s
            in {
                "fontes", "themata", "tenebrae", "exempla", "libros",
                "summas", "errores", "erroribus", "duplicata", "duplicatis",
                "textuum", "leges", "verba", "nomina", "signa", "libri",
            }
            else "singular"
        )
        idx.setdefault(
            low_s,
            {
                "pos": "noun",
                "lemma": str(ninfo.get("lemma", surf)),
                "case": str(ninfo.get("case", "accusative")),
                "number": num,
            },
        )
        # Ensure first-seen NOUNS entry wins over reverse-inflected lemma defaults
        if low_s not in {k.lower() for k in getattr(_lexicon, "VERBS", {})}:
            idx[low_s] = {
                "pos": "noun",
                "lemma": str(ninfo.get("lemma", surf)),
                "case": str(ninfo.get("case", "accusative")),
                "number": num,
            }

    for surf, pinfo in getattr(_lexicon, "PARTICLES", {}).items():
        if pinfo.get("case") is not None and surf.lower() not in {"principio", "hoc", "bonum", "bona", "vespere", "dies", "unus"}:
            idx[surf.lower()] = {
                "pos": "particle",
                "lemma": str(pinfo.get("canonical", surf)),
                "case": str(pinfo["case"]),
                "number": "singular",
            }

    for surf, tinfo in getattr(_lexicon, "TOOLS", {}).items():
        idx[surf.lower()] = {
            "pos": "noun",
            "lemma": str(tinfo.get("canonical", surf)),
            "case": str(tinfo.get("case", "accusative")),
            "number": "singular",
        }

    for surf, ainfo in getattr(_lexicon, "AGENTS", {}).items():
        idx[surf.lower()] = {
            "pos": "noun",
            "lemma": str(ainfo.get("canonical", surf)),
            "case": str(ainfo.get("case", "nominative")),
            "number": "singular",
        }

    for surf, vinfo in getattr(_lexicon, "VERBS", {}).items():
        idx[surf.lower()] = {
            "pos": "verb",
            "lemma": str(vinfo.get("lemma", surf.lower())),
            "mood": str(vinfo.get("mood", "indicative")),
            "person": 2 if vinfo.get("mood") == "imperative" else 3,
            "number": "singular",
        }

    _REVERSE_IDENTITY_INDEX = idx
    return _REVERSE_IDENTITY_INDEX


def resolve_token_identity(token: str) -> Optional[dict[str, Any]]:
    """Resolve an inflected surface token back to its lemma, POS, mood/case, and number in O(1) time."""
    clean = token.strip().strip(".,;:!?()[]{}\"'")
    if not clean:
        return None
    hit = _get_reverse_identity_index().get(clean.lower())
    if hit is None:
        return None
    res = dict(hit)
    res["token"] = clean
    return res


def suggest_fix_for_token(
    token: str,
    expected_mood: Optional[str] = None,
    expected_case: Optional[str] = None,
    number: Optional[str] = None,
    person: Optional[int] = None,
) -> Optional[dict[str, Any]]:
    """Suggest the corrected Latin inflected form for an offending token.

    Example:
        `suggest_fix_for_token("scribit", expected_mood="imperative")`
        -> `{"offending": "scribit", "expected_form": "scribe", "lemma": "scribere",
             "current_mood": "indicative", "expected_mood": "imperative", "rule": ...}`
    """
    clean = token.strip().strip(".,;:!?()[]{}\"'")
    identity = resolve_token_identity(clean)

    if expected_mood is not None:
        lemma: Optional[str] = None
        current_mood = "unknown"
        target_num = number or "singular"
        target_person = person if person is not None else (2 if expected_mood == "imperative" else 3)

        if identity and identity.get("pos") == "verb":
            lemma = str(identity["lemma"])
            current_mood = str(identity.get("mood", "unknown"))
            if number is None:
                target_num = str(identity.get("number", "singular"))
        else:
            # Heuristic stem extraction for unknown verbs
            low = clean.lower()
            if low.endswith("it"):
                lemma = low[:-2] + "ere"
                current_mood = "indicative"
            elif low.endswith("at"):
                lemma = low[:-2] + "are"
                current_mood = "indicative"
            elif low.endswith("et"):
                lemma = low[:-2] + "ere"
                current_mood = "subjunctive"
            elif low.endswith(("are", "ere", "ire")):
                lemma = low
                current_mood = "infinitive"

        if lemma:
            inflected = inflect_verb(
                lemma,
                mood=expected_mood,
                number=target_num,
                person=target_person,
            )
            expected_form = inflected["form"]
            if clean[:1].isupper() and expected_form:
                expected_form = expected_form[0].upper() + expected_form[1:]
            elif clean[:1].islower() and expected_form:
                expected_form = expected_form.lower()
            return {
                "offending": clean,
                "expected_form": expected_form,
                "lemma": lemma,
                "current_mood": current_mood,
                "expected_mood": expected_mood,
                "rule": inflected["rule"],
            }

    if expected_case is not None:
        lemma = None
        current_case = "unknown"
        target_num = number or "singular"

        if identity and identity.get("pos") == "noun":
            lemma = str(identity["lemma"])
            current_case = str(identity.get("case", "unknown"))
            if number is None:
                target_num = str(identity.get("number", "singular"))
        else:
            lemma = clean

        if lemma:
            inflected = inflect_noun(lemma, case=expected_case, number=target_num)
            expected_form = inflected["form"]
            if clean[:1].isupper() and expected_form:
                expected_form = expected_form[0].upper() + expected_form[1:]
            elif clean[:1].islower() and expected_form:
                expected_form = expected_form.lower()
            return {
                "offending": clean,
                "expected_form": expected_form,
                "lemma": lemma,
                "current_case": current_case,
                "expected_case": expected_case,
                "rule": inflected["rule"],
            }

    return None
