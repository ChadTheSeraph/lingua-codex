# Vulgate Reference for Lingua Codex

Purpose: a guide for Explorator on how the Latin Vulgate (Jerome's Latin Bible, late 4th century) can feed the design of Lingua Codex. The Vulgate is a large, public-domain body of real, consistent Latin, which makes it a good corpus for vocabulary and sentence patterns. Note: the Septuagint is the Greek Old Testament, so it is not a Latin source; the Vulgate is the right reference here.

## 1. Why the Vulgate fits

- It is huge and freely available, so Explorator can mine it for word frequency.
- Its Latin is plain and repetitive. Short imperative and declarative sentences dominate, which maps well to commands and statements in code.
- Vocabulary is concrete: creating, dividing, gathering, naming, sending, counting, keeping, returning. These are close to programming operations.
- Formulaic phrasing ("Et dixit... et factum est") gives natural templates for conditional and sequence structures.

## 2. Verb candidates mapped to programming concepts

Use the imperative (second person singular) for commands and the infinitive for declarations. Suggested mappings:

- Creare / Fac: create or construct a value or object (Genesis: "Faciamus", "creavit").
- Dic / Dicere: output or declare ("dixit" opens countless statements).
- Voca / Vocare: call a function, or name something ("vocavit nomen", he called the name).
- Da / Dare: return a value or assign.
- Accipe / Accipere: receive an argument or read input.
- Mitte / Mittere: send a message, or launch a subagent ("mitte" is the classic send/dispatch verb).
- Congrega / Congregare: collect items into a list or group.
- Divide / Dividere: split a string or collection ("divisit lucem a tenebris").
- Numera / Numerare: count or iterate ("numerus", the book of Numbers).
- Serva / Servare: keep, store, or save state.
- Redi / Redire: return or go back.
- Vide / Videre: inspect or read a value ("vidit quod esset bonum").
- Scribe / Scribere: write to a file or output.
- Lege / Legere: read from a file or source.
- Quaere / Quaerere: search or query.
- Iudica / Iudicare: evaluate or test a condition.
- Dele / Delere: delete or remove.
- Mane / Manere: wait or persist.
- Ora and Veni / Venire: trigger an event or begin a process.

## 3. Nouns and types

- Verbum (word): string or token.
- Numerus: number.
- Liber (book): file, module, or collection.
- Nomen (name): identifier or variable name.
- Lex (law): rule, constraint, or schema.
- Signum (sign): flag or boolean marker.
- Arca (chest, ark): container or object.
- Via (way): path or route.
- Nuntius (messenger): message or event.
- Servus (servant): worker or subagent, which fits the Explorator, Faber, Scriba naming already in use.
- Veritas / Falsum: true and false.
- Nihil: null.

## 4. Grammar patterns worth borrowing

- Mood as meaning: imperative for commands, indicative for facts or assertions, subjunctive for conditions and hypotheticals ("si... esset"), infinitive for declarations of intent. This gives free, built-in distinctions that other languages mark with keywords.
- Case endings as roles: nominative for the subject or actor, accusative for the object being acted on, dative for the recipient, ablative for the means or source. Because endings carry the role, word order can be flexible, so arguments can be named by ending instead of position.
- Tense as control flow: present for immediate execution, future for deferred or scheduled work, perfect for completed state (useful for reporting results back, as the agents already do), imperfect for ongoing or looping processes.
- Participles for pipelines: a participle phrase can chain one operation into the next, much like method chaining.
- Ablative absolute (for example, "hoc facto", this having been done): a compact construction for "after X completes, do Y." This is a strong candidate for the language's sequencing syntax.

## 5. Formulas that suggest syntax

- "Et dixit Deus: Fiat lux. Et facta est lux." (And God said: let there be light. And there was light.) This is a command followed by confirmation of the result, a natural pattern for call and acknowledged return.
- "Et vidit Deus quod esset bonum." (And God saw that it was good.) A built-in verify step, ideal for Probator's test and verification role.
- "Et factum est vespere et mane, dies unus." (And it was evening and morning, one day.) A block delimiter with a counter, usable for loop iteration or step numbering.
- "In principio" (in the beginning) as a program entry point.
- "Amen" as an explicit end-of-block or commit marker.
- "Si... tunc... sin autem..." for if, then, else.

## 6. Suggested workflow for Explorator

1. Pull the Vulgate text from a public-domain source and compute verb and noun frequency.
2. Cross-check the candidate lists above against actual frequency, and keep high-frequency, unambiguous words.
3. Prefer classical or very common forms to avoid ecclesiastical-only vocabulary that might confuse a model.
4. Flag any collisions with words already in lexicon.py.
5. Report back in Lingua Codex with a proposed expanded lexicon.

## 7. Cautions

- Vulgate Latin includes Hebraisms and Greek loanwords, so filter for pure Latin where a clean token is needed.
- Ecclesiastical spelling varies (for example, "caelum" versus "coelum"), so normalize before matching.
- Some verbs carry heavy religious meaning, so check that the mapping reads sensibly as a programming term and not just poetically.
