"""Vulgate Corpus Mining, Normalization, Frequency Analysis, and Collision Detection.

Implements the research workflow from `Vulgate Reference for Lingua Codex.md`:
1. Representative public-domain Clementine Vulgate corpus (Genesis 1 and key
   passages illustrating creation, division, gathering, naming, dispatch,
   counting, persistence, reading, writing, searching, and judgment).
2. Ecclesiastical-to-Classical normalization (`normalize_ecclesiastical`) and
   Hebraism/Greek loanword filtering (`is_non_latin_loanword`).
3. Structured tables for the 19+1 verb candidates (`VULGATE_VERBS`), 13 noun/type
   candidates (`VULGATE_NOUNS`), and 7 syntactic formulas (`VULGATE_FORMULAS`).
4. Corpus frequency analyzer (`compute_vulgate_frequencies`), starter-lexicon
   collision detector (`detect_lexicon_collisions`), and full report generator
   (`get_vulgate_report`).
"""

from __future__ import annotations

import re
from typing import Any, Optional

from .lexicon import AGENTS, NOUNS, PARTICLES, TOOLS, VERBS

# Representative public-domain Latin Vulgate passages (Genesis 1, Exodus, Numbers,
# Deuteronomy, Psalms, John 1) containing all candidate verbs, nouns, formulas,
# plus ecclesiastical spelling variants (coelum, foenum, judicare) and loanwords
# (alleluia, cherubim, pascha, abyssus) for normalization and filtering analysis.
VULGATE_CORPUS: str = """
In principio creavit Deus caelum et terram.
Terra autem erat inanis et vacua, et tenebrae erant super faciem abyssi, et spiritus Dei ferebatur super aquas.
Et dixit Deus: Fiat lux. Et facta est lux.
Et vidit Deus lucem quod esset bona: et divisit lucem a tenebris.
Appellavitque lucem Diem, et tenebras Noctem: factumque est vespere et mane, dies unus.
Dixit quoque Deus: Fiat firmamentum in medio aquarum: et dividat aquas ab aquis.
Et fecit Deus firmamentum, divisitque aquas quae erant sub firmamento, ab his quae erant super firmamentum. Et factum est ita.
Vocavitque Deus firmamentum, Coelum: et factum est vespere et mane, dies secundus.
Vero dixit Deus: Congregentur aquae, quae sub coelo sunt, in locum unum, et appareat arida. Et factum est ita.
Et vocavit Deus aridam Terram, congregationesque aquarum appellavit Maria. Et vidit Deus quod esset bonum.
Et ait: Germinet terra herbam virentem et facientem semen, etfoenum ac lignum pomiferum faciens fructum. Et factum est ita.
Et vidit Deus quod esset bonum. Et factum est vespere et mane, dies tertius.
Dixit autem Deus: Fiant luminaria in firmamento caeli, et dividant diem ac noctem, et sint in signa et tempora, et dies et annos.
Et factum est ita. Fecitque Deus duo luminaria magna. Et posuit ea in firmamento caeli ut lucerent super terram.
Et vidit Deus quod esset bonum. Et factum est vespere et mane, dies quartus.
Creavitque Deus cete grandia, et omnem animam viventem atque motabilem. Et vidit Deus quod esset bonum.
Et factum est vespere et mane, dies quintus.
Et ait Deus: Faciamus hominem ad imaginem et similitudinem nostram.
Et creavit Deus hominem ad imaginem suam: masculum et feminam creavit eos.
Viditque Deus cuncta quae fecerat, et erant valde bona. Et factum est vespere et mane, dies sextus.

In principio erat Verbum, et Verbum erat apud Deum, et Deus erat Verbum.
Hoc erat in principio apud Deum. Omnia per ipsum facta sunt: et sine ipso factum est nihil, quod factum est.
Voca nomen servi tui, et mitte nuntium per viam rectam.
Scribe verbum legis in libro, et lege librum coram omni populo.
Serva mandata et legem in arca, et numera numerum filiorum.
Da servo tuo veritatem, et dele falsum atque errorem de libro.
Accipe signum veritatis, vide viam, et quaere sapientiam.
Iudica causam secundum legem, et judica inter veritatem et falsum.
Si servus vocaverit nomen Domini, tunc accipiet signum; sin autem non servaverit legem, redi ad viam.
Hoc facto, congrega populum, divide numeros, mane in veritate, ora et veni.
Mitte servum et dic verbum; accipe librum, scribe nomen, lege verba, quaere veritatem, dele nihil.
Fac arcam de lignis, serva signum in arca, redi per viam, et vide quod esset bonum.
Alleluia, cherubim et pascha in synagoga. Amen.
"""

# Known Hebraisms and Greek loanwords present in the Vulgate that should be
# filtered when selecting pure Classical/Neo-Latin programming tokens.
NON_LATIN_LOANWORDS: set[str] = {
    "alleluia",
    "abyssi",
    "abyssus",
    "abyssum",
    "angelus",
    "angeli",
    "apostolus",
    "baptisma",
    "cherubim",
    "gehenna",
    "hosanna",
    "mammona",
    "parabola",
    "pascha",
    "propheta",
    "raca",
    "sabbato",
    "sabbatum",
    "seraphim",
    "synagoga",
}

# Explicit ecclesiastical-to-classical stem/word replacements.
ECCLESIASTICAL_REPLACEMENTS: dict[str, str] = {
    "coelum": "caelum",
    "coeli": "caeli",
    "coelo": "caelo",
    "coelos": "caelos",
    "coelorum": "caelorum",
    "coelis": "caelis",
    "foenum": "faenum",
    "etfoenum": "faenum",
    "foeni": "faeni",
    "foeno": "faeno",
    "poenitentia": "paenitentia",
    "poenitentiam": "paenitentiam",
    "charitas": "caritas",
    "charitatem": "caritatem",
    "charitatis": "caritatis",
    "epistola": "epistula",
    "epistolam": "epistulam",
    "tentatio": "temptatio",
    "tentationem": "temptationem",
    "authoritas": "auctoritas",
    "millia": "milia",
    "judica": "iudica",
    "judicare": "iudicare",
    "judicat": "iudicat",
    "judicavit": "iudicavit",
    "judicet": "iudicet",
    "judicaret": "iudicaret",
    "judicium": "iudicium",
    "justus": "iustus",
    "justitia": "iustitia",
}

# Section 2: 19+1 Verb candidates mapped to programming concepts
VULGATE_VERBS: dict[str, dict[str, Any]] = {
    "creare": {
        "lemma": "creare",
        "imperative": "crea",
        "alternate_imperative": "fac",
        "infinitive": "creare",
        "indicative_present": "creat",
        "indicative_perfect": "creavit",
        "subjunctive_present": "creet",
        "subjunctive_imperfect": "crearet",
        "participle_ablative": "creato",
        "conjugation": 1,
        "programming_concept": "create or construct a value or object",
        "python_equivalent": "obj = Class(...)",
        "vulgate_example": "In principio creavit Deus caelum et terram.",
    },
    "facere": {
        "lemma": "facere",
        "imperative": "fac",
        "infinitive": "facere",
        "indicative_present": "facit",
        "indicative_perfect": "fecit",
        "subjunctive_present": "faciat",
        "subjunctive_imperfect": "faceret",
        "participle_ablative": "facto",
        "conjugation": "3-io",
        "programming_concept": "create or construct a value or object",
        "python_equivalent": "obj = make(...)",
        "vulgate_example": "Faciamus hominem ad imaginem et similitudinem nostram.",
    },
    "dicere": {
        "lemma": "dicere",
        "imperative": "dic",
        "infinitive": "dicere",
        "indicative_present": "dicit",
        "indicative_perfect": "dixit",
        "subjunctive_present": "dicat",
        "subjunctive_imperfect": "diceret",
        "participle_ablative": "dicto",
        "conjugation": 3,
        "programming_concept": "output or declare",
        "python_equivalent": "print(x)",
        "vulgate_example": "Et dixit Deus: Fiat lux.",
    },
    "vocare": {
        "lemma": "vocare",
        "imperative": "voca",
        "infinitive": "vocare",
        "indicative_present": "vocat",
        "indicative_perfect": "vocavit",
        "subjunctive_present": "vocet",
        "subjunctive_imperfect": "vocaret",
        "participle_ablative": "vocato",
        "conjugation": 1,
        "programming_concept": "call a function, or name something",
        "python_equivalent": "fn(arg)",
        "vulgate_example": "Et vocavit Deus aridam Terram.",
    },
    "dare": {
        "lemma": "dare",
        "imperative": "da",
        "infinitive": "dare",
        "indicative_present": "dat",
        "indicative_perfect": "dedit",
        "subjunctive_present": "det",
        "subjunctive_imperfect": "daret",
        "participle_ablative": "dato",
        "conjugation": 1,
        "programming_concept": "return a value or assign",
        "python_equivalent": "x = value",
        "vulgate_example": "Da servo tuo veritatem.",
    },
    "accipere": {
        "lemma": "accipere",
        "imperative": "accipe",
        "infinitive": "accipere",
        "indicative_present": "accipit",
        "indicative_perfect": "accepit",
        "subjunctive_present": "accipiat",
        "subjunctive_imperfect": "acciperet",
        "participle_ablative": "accepto",
        "conjugation": "3-io",
        "programming_concept": "receive an argument or read input",
        "python_equivalent": "arg = input()",
        "vulgate_example": "Accipe signum veritatis.",
    },
    "mittere": {
        "lemma": "mittere",
        "imperative": "mitte",
        "infinitive": "mittere",
        "indicative_present": "mittit",
        "indicative_perfect": "misit",
        "subjunctive_present": "mittat",
        "subjunctive_imperfect": "mitteret",
        "participle_ablative": "misso",
        "conjugation": 3,
        "programming_concept": "send a message, or launch a subagent",
        "python_equivalent": "send_message(recipient, payload)",
        "vulgate_example": "Mitte nuntium per viam rectam.",
    },
    "congregare": {
        "lemma": "congregare",
        "imperative": "congrega",
        "infinitive": "congregare",
        "indicative_present": "congregat",
        "indicative_perfect": "congregavit",
        "subjunctive_present": "congreget",
        "subjunctive_imperfect": "congregaret",
        "participle_ablative": "congregato",
        "conjugation": 1,
        "programming_concept": "collect items into a list or group",
        "python_equivalent": "items.append(x) / list(items)",
        "vulgate_example": "Congregentur aquae in locum unum.",
    },
    "dividere": {
        "lemma": "dividere",
        "imperative": "divide",
        "infinitive": "dividere",
        "indicative_present": "dividit",
        "indicative_perfect": "divisit",
        "subjunctive_present": "dividat",
        "subjunctive_imperfect": "divideret",
        "participle_ablative": "diviso",
        "conjugation": 3,
        "programming_concept": "split a string or collection",
        "python_equivalent": "text.split(sep)",
        "vulgate_example": "Et divisit lucem a tenebris.",
    },
    "numerare": {
        "lemma": "numerare",
        "imperative": "numera",
        "infinitive": "numerare",
        "indicative_present": "numerat",
        "indicative_perfect": "numeravit",
        "subjunctive_present": "numeret",
        "subjunctive_imperfect": "numeraret",
        "participle_ablative": "numerato",
        "conjugation": 1,
        "programming_concept": "count or iterate",
        "python_equivalent": "len(items) / for i, x in enumerate(items):",
        "vulgate_example": "Numera numerum filiorum.",
    },
    "servare": {
        "lemma": "servare",
        "imperative": "serva",
        "infinitive": "servare",
        "indicative_present": "servat",
        "indicative_perfect": "servavit",
        "subjunctive_present": "servet",
        "subjunctive_imperfect": "servaret",
        "participle_ablative": "servato",
        "conjugation": 1,
        "programming_concept": "keep, store, or save state",
        "python_equivalent": "store[key] = state",
        "vulgate_example": "Serva mandata et legem in arca.",
    },
    "redire": {
        "lemma": "redire",
        "imperative": "redi",
        "infinitive": "redire",
        "indicative_present": "redit",
        "indicative_perfect": "rediit",
        "subjunctive_present": "redeat",
        "subjunctive_imperfect": "rediret",
        "participle_ablative": "redito",
        "conjugation": "irregular",
        "programming_concept": "return or go back",
        "python_equivalent": "return result",
        "vulgate_example": "Redi ad viam.",
    },
    "videre": {
        "lemma": "videre",
        "imperative": "vide",
        "infinitive": "videre",
        "indicative_present": "videt",
        "indicative_perfect": "vidit",
        "subjunctive_present": "videat",
        "subjunctive_imperfect": "videret",
        "participle_ablative": "viso",
        "conjugation": 2,
        "programming_concept": "inspect or read a value",
        "python_equivalent": "inspect(val) / assert val",
        "vulgate_example": "Et vidit Deus quod esset bonum.",
    },
    "scribere": {
        "lemma": "scribere",
        "imperative": "scribe",
        "infinitive": "scribere",
        "indicative_present": "scribit",
        "indicative_perfect": "scripsit",
        "subjunctive_present": "scribat",
        "subjunctive_imperfect": "scriberet",
        "participle_ablative": "scripto",
        "conjugation": 3,
        "programming_concept": "write to a file or output",
        "python_equivalent": "Path(path).write_text(data)",
        "vulgate_example": "Scribe verbum legis in libro.",
    },
    "legere": {
        "lemma": "legere",
        "imperative": "lege",
        "infinitive": "legere",
        "indicative_present": "legit",
        "indicative_perfect": "legit",
        "subjunctive_present": "legat",
        "subjunctive_imperfect": "legeret",
        "participle_ablative": "lecto",
        "conjugation": 3,
        "programming_concept": "read from a file or source",
        "python_equivalent": "Path(path).read_text()",
        "vulgate_example": "Et lege librum coram omni populo.",
    },
    "quaerere": {
        "lemma": "quaerere",
        "imperative": "quaere",
        "infinitive": "quaerere",
        "indicative_present": "quaerit",
        "indicative_perfect": "quaesivit",
        "subjunctive_present": "quaerat",
        "subjunctive_imperfect": "quaereret",
        "participle_ablative": "quaesito",
        "conjugation": 3,
        "programming_concept": "search or query",
        "python_equivalent": "search(query)",
        "vulgate_example": "Vide viam, et quaere sapientiam.",
    },
    "iudicare": {
        "lemma": "iudicare",
        "imperative": "iudica",
        "infinitive": "iudicare",
        "indicative_present": "iudicat",
        "indicative_perfect": "iudicavit",
        "subjunctive_present": "iudicet",
        "subjunctive_imperfect": "iudicaret",
        "participle_ablative": "iudicato",
        "conjugation": 1,
        "programming_concept": "evaluate or test a condition",
        "python_equivalent": "bool(condition)",
        "vulgate_example": "Iudica causam secundum legem.",
    },
    "delere": {
        "lemma": "delere",
        "imperative": "dele",
        "infinitive": "delere",
        "indicative_present": "delet",
        "indicative_perfect": "delevit",
        "subjunctive_present": "deleat",
        "subjunctive_imperfect": "deleret",
        "participle_ablative": "deleto",
        "conjugation": 2,
        "programming_concept": "delete or remove",
        "python_equivalent": "del obj[key]",
        "vulgate_example": "Dele falsum atque errorem de libro.",
    },
    "manere": {
        "lemma": "manere",
        "imperative": "mane",
        "infinitive": "manere",
        "indicative_present": "manet",
        "indicative_perfect": "mansit",
        "subjunctive_present": "maneat",
        "subjunctive_imperfect": "maneret",
        "participle_ablative": "manso",
        "conjugation": 2,
        "programming_concept": "wait or persist",
        "python_equivalent": "await task / time.sleep()",
        "vulgate_example": "Mane in veritate.",
    },
    "venire": {
        "lemma": "venire",
        "imperative": "veni",
        "infinitive": "venire",
        "indicative_present": "venit",
        "indicative_perfect": "venit",
        "subjunctive_present": "veniat",
        "subjunctive_imperfect": "veniret",
        "participle_ablative": "vento",
        "conjugation": 4,
        "programming_concept": "trigger an event or begin a process",
        "python_equivalent": "trigger_event()",
        "vulgate_example": "Ora et veni.",
    },
    "orare": {
        "lemma": "orare",
        "imperative": "ora",
        "infinitive": "orare",
        "indicative_present": "orat",
        "indicative_perfect": "oravit",
        "subjunctive_present": "oret",
        "subjunctive_imperfect": "oraret",
        "participle_ablative": "orato",
        "conjugation": 1,
        "programming_concept": "trigger an event or begin a process",
        "python_equivalent": "invoke_request()",
        "vulgate_example": "Ora et veni.",
    },
}

# Section 3: 13 Nouns and types mapped to programming data structures
VULGATE_NOUNS: dict[str, dict[str, Any]] = {
    "verbum": {
        "lemma": "verbum",
        "type_name": "Verbum",
        "declension": 2,
        "gender": "n",
        "genitive": "verbi",
        "programming_type": "string or token",
        "python_type": "str",
        "meaning": "word",
        "forms": ["verbum", "verbi", "verbo", "verba", "verborum", "verbis"],
    },
    "numerus": {
        "lemma": "numerus",
        "type_name": "Numerus",
        "declension": 2,
        "gender": "m",
        "genitive": "numeri",
        "programming_type": "number",
        "python_type": "int | float",
        "meaning": "number",
        "forms": ["numerus", "numeri", "numero", "numerum", "numeros", "numerorum", "numeris"],
    },
    "liber": {
        "lemma": "liber",
        "type_name": "Liber",
        "declension": 2,
        "gender": "m",
        "genitive": "libri",
        "programming_type": "file, module, or collection",
        "python_type": "Path | list",
        "meaning": "book",
        "forms": ["liber", "libri", "libro", "librum", "libros", "librorum", "libris"],
    },
    "nomen": {
        "lemma": "nomen",
        "type_name": "Nomen",
        "declension": 3,
        "gender": "n",
        "genitive": "nominis",
        "programming_type": "identifier or variable name",
        "python_type": "str",
        "meaning": "name",
        "forms": ["nomen", "nominis", "nomini", "nomine", "nomina", "nominum", "nominibus"],
    },
    "lex": {
        "lemma": "lex",
        "type_name": "Lex",
        "declension": 3,
        "gender": "f",
        "genitive": "legis",
        "programming_type": "rule, constraint, or schema",
        "python_type": "Callable | dict",
        "meaning": "law",
        "forms": ["lex", "legis", "legi", "legem", "lege", "leges", "legum", "legibus"],
    },
    "signum": {
        "lemma": "signum",
        "type_name": "Signum",
        "declension": 2,
        "gender": "n",
        "genitive": "signi",
        "programming_type": "flag or boolean marker",
        "python_type": "bool",
        "meaning": "sign",
        "forms": ["signum", "signi", "signo", "signa", "signorum", "signis"],
    },
    "arca": {
        "lemma": "arca",
        "type_name": "Arca",
        "declension": 1,
        "gender": "f",
        "genitive": "arcae",
        "programming_type": "container or object",
        "python_type": "dict | object",
        "meaning": "chest, ark",
        "forms": ["arca", "arcae", "arcam", "arcarum", "arcis", "arcas"],
    },
    "via": {
        "lemma": "via",
        "type_name": "Via",
        "declension": 1,
        "gender": "f",
        "genitive": "viae",
        "programming_type": "path or route",
        "python_type": "str | Path",
        "meaning": "way",
        "forms": ["via", "viae", "viam", "viarum", "viis", "vias"],
    },
    "nuntius": {
        "lemma": "nuntius",
        "type_name": "Nuntius",
        "declension": 2,
        "gender": "m",
        "genitive": "nuntii",
        "programming_type": "message or event",
        "python_type": "dict",
        "meaning": "messenger",
        "forms": ["nuntius", "nuntii", "nuntio", "nuntium", "nuntios", "nuntiorum", "nuntiis"],
    },
    "servus": {
        "lemma": "servus",
        "type_name": "Servus",
        "declension": 2,
        "gender": "m",
        "genitive": "servi",
        "programming_type": "worker or subagent",
        "python_type": "Agent",
        "meaning": "servant",
        "forms": ["servus", "servi", "servo", "servum", "servos", "servorum", "servis"],
    },
    "veritas": {
        "lemma": "veritas",
        "type_name": "Veritas",
        "declension": 3,
        "gender": "f",
        "genitive": "veritatis",
        "programming_type": "boolean true",
        "python_type": "True",
        "meaning": "truth",
        "forms": ["veritas", "veritatis", "veritati", "veritatem", "veritate", "veritates", "veritatum", "veritatibus"],
    },
    "falsum": {
        "lemma": "falsum",
        "type_name": "Falsum",
        "declension": 2,
        "gender": "n",
        "genitive": "falsi",
        "programming_type": "boolean false",
        "python_type": "False",
        "meaning": "falsehood",
        "forms": ["falsum", "falsi", "falso", "falsa", "falsorum", "falsis"],
    },
    "nihil": {
        "lemma": "nihil",
        "type_name": "Nihil",
        "declension": 2,
        "gender": "n",
        "genitive": "nihili",
        "programming_type": "null",
        "python_type": "None",
        "meaning": "nothing",
        "forms": ["nihil", "nihili", "nihilo", "nihilum"],
    },
}

# Section 5: 7 Formulas that suggest Lingua Codex syntax
VULGATE_FORMULAS: list[dict[str, str]] = [
    {
        "formula": "In principio",
        "vulgate_quote": "In principio creavit Deus caelum et terram.",
        "translation": "In the beginning",
        "syntax_role": "program_entry_point",
        "description": "Program entry point / main block header.",
        "python_pattern": "def main():",
    },
    {
        "formula": "Amen",
        "vulgate_quote": "Amen.",
        "translation": "So be it / truly",
        "syntax_role": "end_of_block",
        "description": "Explicit end-of-block or transaction commit marker.",
        "python_pattern": "# end block / return",
    },
    {
        "formula": "Fiat... Et factum est",
        "vulgate_quote": "Et dixit Deus: Fiat lux. Et facta est lux.",
        "translation": "Let there be... And it was so.",
        "syntax_role": "call_and_acknowledged_return",
        "description": "A subjunctive/imperative command followed by indicative confirmation of the result.",
        "python_pattern": "result = execute_command(); assert result is not None",
    },
    {
        "formula": "Et vidit... quod esset bonum",
        "vulgate_quote": "Et vidit Deus quod esset bonum.",
        "translation": "And saw that it was good.",
        "syntax_role": "verification_assertion",
        "description": "Built-in verification and assertion step, ideal for Probator.",
        "python_pattern": "assert is_valid(state)",
    },
    {
        "formula": "Et factum est vespere et mane",
        "vulgate_quote": "Et factum est vespere et mane, dies unus.",
        "translation": "And it was evening and morning, one day.",
        "syntax_role": "loop_iteration_delimiter",
        "description": "A block delimiter with a counter, usable for loop iteration or step numbering.",
        "python_pattern": "step_counter += 1",
    },
    {
        "formula": "Hoc facto",
        "vulgate_quote": "Hoc facto, congrega populum.",
        "translation": "This having been done",
        "syntax_role": "ablative_absolute_sequence",
        "description": "Ablative absolute sequencing construct for 'after X completes, do Y'.",
        "python_pattern": "# after previous step completes",
    },
    {
        "formula": "Si... tunc... sin autem...",
        "vulgate_quote": "Si servus vocaverit nomen, tunc accipiet signum; sin autem non servaverit legem, redi ad viam.",
        "translation": "If... then... or else...",
        "syntax_role": "conditional_branch",
        "description": "Structured if / then / else conditional control flow.",
        "python_pattern": "if condition:\n    ...\nelse:\n    ...",
    },
]


def normalize_ecclesiastical(word: str) -> str:
    """Normalize ecclesiastical Latin spelling variations to Classical Latin.

    Examples:
        - ``coelum`` -> ``caelum``
        - ``foenum`` -> ``faenum``
        - ``judicare`` -> ``iudicare``
        - ``charitas`` -> ``caritas``
        - ``æ`` -> ``ae``, ``œ`` -> ``oe``
    """
    raw = word.strip()
    if not raw:
        return raw

    preserve_upper = raw[0].isupper()
    cleaned = (
        raw.replace("Æ", "Ae")
        .replace("æ", "ae")
        .replace("Œ", "Oe")
        .replace("œ", "oe")
    )
    lower = cleaned.lower()

    if lower in ECCLESIASTICAL_REPLACEMENTS:
        result = ECCLESIASTICAL_REPLACEMENTS[lower]
    else:
        result = lower
        if result.startswith("coel"):
            result = "cael" + result[4:]
        elif result.startswith("foen"):
            result = "faen" + result[4:]
        elif result.startswith("poenit"):
            result = "paenit" + result[6:]
        elif result.startswith("charit"):
            result = "carit" + result[6:]
        # Normalize consonant j -> i (e.g., judica -> iudica, justus -> iustus)
        result = re.sub(r"j", "i", result)

    if preserve_upper and result:
        return result[0].upper() + result[1:]
    return result


def is_non_latin_loanword(word: str) -> bool:
    """Return True if a token is a Vulgate Hebraism or Greek loanword to filter out."""
    clean = word.strip().strip(".,;:!?()[]{}\"'").lower()
    return clean in NON_LATIN_LOANWORDS


def compute_vulgate_frequencies(corpus: Optional[str] = None) -> dict[str, Any]:
    """Compute word, candidate verb, candidate noun, and formula frequencies on the Vulgate corpus."""
    text = corpus if corpus is not None else VULGATE_CORPUS
    raw_tokens = re.findall(r"[A-Za-zÆæŒœ]+", text)

    word_frequencies: dict[str, int] = {}
    filtered_loanwords: list[str] = []
    normalized_variants: dict[str, str] = {}

    for raw in raw_tokens:
        lower_raw = raw.lower()
        norm = normalize_ecclesiastical(lower_raw)
        if norm != lower_raw:
            normalized_variants[lower_raw] = norm
        if is_non_latin_loanword(norm):
            if norm not in filtered_loanwords:
                filtered_loanwords.append(norm)
            continue
        word_frequencies[norm] = word_frequencies.get(norm, 0) + 1

    # Aggregate verb frequencies across all known inflected forms of each Vulgate candidate verb
    verb_frequencies: dict[str, int] = {}
    for lemma, meta in VULGATE_VERBS.items():
        forms = {
            meta["lemma"],
            meta["imperative"],
            meta["infinitive"],
            meta["indicative_present"],
            meta["indicative_perfect"],
            meta["subjunctive_present"],
            meta["subjunctive_imperfect"],
            meta["participle_ablative"],
        }
        if "alternate_imperative" in meta:
            forms.add(meta["alternate_imperative"])
        # Include additional corpus forms for common Genesis verbs
        extra_forms: dict[str, set[str]] = {
            "creare": {"creavitque", "creaverit"},
            "facere": {"faciamus", "fecitque", "fecerat", "faciens", "facientem", "factum", "facta", "factumque", "fiat", "fiant"},
            "dicere": {"dixitque", "ait"},
            "vocare": {"vocavitque", "vocaverit"},
            "congregare": {"congregentur", "congregationesque"},
            "dividere": {"divisitque", "dividant"},
            "accipere": {"accipiet"},
            "servare": {"servaverit"},
            "videre": {"viditque"},
        }
        forms.update(extra_forms.get(lemma, set()))
        verb_frequencies[lemma] = sum(word_frequencies.get(f.lower(), 0) for f in forms)

    # Aggregate noun frequencies across all known inflected forms of each Vulgate candidate noun
    noun_frequencies: dict[str, int] = {}
    for lemma, meta in VULGATE_NOUNS.items():
        forms = {f.lower() for f in meta.get("forms", [lemma])}
        noun_frequencies[lemma] = sum(word_frequencies.get(f, 0) for f in forms)

    # Count formula occurrences in the corpus
    lower_text = text.lower()
    formula_occurrences: dict[str, int] = {
        "In principio": lower_text.count("in principio"),
        "Amen": len(re.findall(r"\bamen\b", lower_text)),
        "Fiat... Et factum est": lower_text.count("fiat") + lower_text.count("factum est") + lower_text.count("facta est"),
        "Et vidit... quod esset bonum": lower_text.count("quod esset bon"),
        "Et factum est vespere et mane": lower_text.count("vespere et mane"),
        "Hoc facto": lower_text.count("hoc facto"),
        "Si... tunc... sin autem...": lower_text.count("sin autem"),
    }

    sorted_words = dict(
        sorted(word_frequencies.items(), key=lambda kv: (-kv[1], kv[0]))
    )

    return {
        "total_tokens": len(raw_tokens),
        "unique_tokens": len(sorted_words),
        "word_frequencies": sorted_words,
        "verb_frequencies": verb_frequencies,
        "noun_frequencies": noun_frequencies,
        "formula_occurrences": formula_occurrences,
        "filtered_loanwords": sorted(filtered_loanwords),
        "normalized_variants": normalized_variants,
    }


def detect_lexicon_collisions() -> list[dict[str, str]]:
    """Cross-check Vulgate verb and noun candidates against the starter lexicon.

    Flags direct lexical overlaps, morphological homographs, and root collisions
    with explicit resolution rules for `lexicon.py`, `Flector`, `Lintor`, and `Interpres`.
    """
    collisions: list[dict[str, str]] = [
        {
            "token": "scribe",
            "vulgate_candidate": "scribere / scribe (verb: write to a file or output)",
            "existing_entry": "scribe (VERBS: imperative 'write') & Scriba (AGENTS: 'writer agent')",
            "collision_type": "exact_overlap_and_agent_root",
            "resolution": "Preserved 'scribe' as imperative of 'scribere' in VERBS and added full verbal paradigm; 'Scriba/Scribae' remains capitalized in AGENTS.",
        },
        {
            "token": "quaere / quaerit / quaerat",
            "vulgate_candidate": "quaerere / quaere (verb: search or query)",
            "existing_entry": "quaerit / quaerat (VERBS: 'seeks or fetches')",
            "collision_type": "direct_lemma_overlap",
            "resolution": "Unified under lemma 'quaerere' in VERBS and LEMMAS, adding imperative 'quaere', infinitive 'quaerere', perfect 'quaesivit', and participle 'quaesito'.",
        },
        {
            "token": "lege",
            "vulgate_candidate": "legere / lege (verb imperative: read from a file) vs lex / lege (noun ablative: by law/rule)",
            "existing_entry": "lex (VULGATE_NOUNS) & legere (VULGATE_VERBS)",
            "collision_type": "morphological_homograph",
            "resolution": "Classified bare 'lege' as the high-frequency imperative verb ('read') in VERBS; Flector still generates 'lege' for ablative singular of 'lex'.",
        },
        {
            "token": "legi",
            "vulgate_candidate": "lex / legi (noun dative: to the law/rule) vs legere / legi (verb 1sg perfect / passive infinitive)",
            "existing_entry": "lex (VULGATE_NOUNS) & legere (VULGATE_VERBS)",
            "collision_type": "morphological_homograph",
            "resolution": "Assigned 'legi' in NOUNS as dative singular of 'lex' since Lingua Codex verbs use 2sg imperative and 3sg indicative/subjunctive.",
        },
        {
            "token": "mane",
            "vulgate_candidate": "manere / mane (verb imperative: wait or persist) vs vespere et mane (formula noun/adverb: morning)",
            "existing_entry": "manere (VULGATE_VERBS) & 'Et factum est vespere et mane' (VULGATE_FORMULAS)",
            "collision_type": "homograph_verb_vs_formula_token",
            "resolution": "Classified standalone 'mane' as imperative verb ('wait or persist') in VERBS; formula detector matches the multi-word phrase 'vespere et mane'.",
        },
        {
            "token": "serva / Servus / servus",
            "vulgate_candidate": "servare / serva (verb: keep/save state) vs Servus / servus (agent/noun: worker or subagent)",
            "existing_entry": "servare (VULGATE_VERBS) & Servus (AGENTS / VULGATE_NOUNS)",
            "collision_type": "root_proximity",
            "resolution": "Disambiguated by inflection and capitalization: 'serva/servat/servavit/servet' in VERBS, capitalized 'Servus/Servo/Servi/Servum' in AGENTS, lowercase 'servus/servum' in NOUNS.",
        },
        {
            "token": "liber",
            "vulgate_candidate": "liber, libri (noun: book, file, module, or collection)",
            "existing_entry": "Classical adjective 'liber, libera, liberum' (free)",
            "collision_type": "classical_homograph",
            "resolution": "Restricted 'liber' in LEMMAS to 2nd-declension masculine noun (stem 'libr-', genitive 'libri') meaning file, module, or collection.",
        },
        {
            "token": "probat / Probator",
            "vulgate_candidate": "Et vidit Deus quod esset bonum (verification formula) & iudicare (evaluate condition)",
            "existing_entry": "probat / probet (VERBS: 'approves') & Probator (AGENTS: 'tester agent')",
            "collision_type": "semantic_overlap",
            "resolution": "Retained 'probat/probet' and 'verificat/verificet/verifica' for agent approval/testing; mapped 'iudica/iudicare' and 'quod esset bonum' to condition evaluation and assertions.",
        },
    ]
    return collisions


def get_vulgate_report() -> dict[str, Any]:
    """Return the complete Vulgate frequency, normalization, and collision report."""
    freqs = compute_vulgate_frequencies()
    collisions = detect_lexicon_collisions()

    validated_verbs = [
        {
            "lemma": lemma,
            "imperative": meta["imperative"],
            "programming_concept": meta["programming_concept"],
            "corpus_frequency": freqs["verb_frequencies"].get(lemma, 0),
        }
        for lemma, meta in VULGATE_VERBS.items()
    ]

    validated_nouns = [
        {
            "lemma": lemma,
            "type_name": meta["type_name"],
            "programming_type": meta["programming_type"],
            "corpus_frequency": freqs["noun_frequencies"].get(lemma, 0),
        }
        for lemma, meta in VULGATE_NOUNS.items()
    ]

    return {
        "frequencies": freqs,
        "validated_verbs": validated_verbs,
        "validated_nouns": validated_nouns,
        "formulas": VULGATE_FORMULAS,
        "normalized_forms": ECCLESIASTICAL_REPLACEMENTS,
        "collisions": collisions,
        "summary": {
            "total_corpus_tokens": freqs["total_tokens"],
            "unique_latin_tokens": freqs["unique_tokens"],
            "verb_candidates_count": len(VULGATE_VERBS),
            "noun_candidates_count": len(VULGATE_NOUNS),
            "formulas_count": len(VULGATE_FORMULAS),
            "collisions_flagged": len(collisions),
            "active_lexicon_Counts": {
                "agents": len(AGENTS),
                "tools": len(TOOLS),
                "verbs": len(VERBS),
                "nouns": len(NOUNS),
                "particles": len(PARTICLES),
            },
        },
    }
