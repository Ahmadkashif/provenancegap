# provenancegap: spec

**User.** A museum's provenance researcher or registrar with thousands of ownership texts and time to look into only a few.

**Core idea.** Museums write ownership histories in a fairly regular style. A semicolon means that a work passed straight to the next holder. A full stop means that the link is not known. Read the text that way, work out which years have a dated holder, and mark what a person should look up. Never say that a work was stolen.

## Acceptance criteria

1. A text becomes an ordered chain with names, places, dates, the way each holder got the work, and whether the link is direct.
2. Full stops in names and titles, life dates, lot numbers and bracket notes do not create holders or dates.
3. A year from 1933 to 1945 is marked when no unbroken, dated run of holders covers it. A work made later, or already in the museum by 1932, is not marked.
4. An ancient work with no dated fact before 1971 is marked.
5. No names are marked by default. If the user passes their own list, each full name is found whatever its case, spacing or accents. A shared surname is not enough. No list comes with the tool.
6. No output says that a work was stolen or that a person did wrong. Each mark says what is missing or what to read.
7. The reader is scored on hand-labelled texts kept apart from the rules, and compared with a simple split and a plain search for years.

## Out of scope

- Looking up owners in lost art databases.
- Deciding whether a claim is valid.
- Texts in languages other than English.
