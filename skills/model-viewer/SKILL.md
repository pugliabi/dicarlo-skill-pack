---
name: model-viewer
description: Turn semantic model files (TMDL, or an OSI / Ossie YAML file) into a single self-contained HTML page that shows the tables, columns, measures and relationships as a browsable diagram, without opening Power BI and without any data. Use this whenever someone hands you a model file or folder and wants to understand, review, share or document it, says "show me this model", "what's in this TMDL", or cannot open the file in Power BI Desktop.
---

# Model viewer

Someone sends a model definition and you cannot, or should not, load it with data just to see what is in it. A model is text. Read the text and draw it. The result is one HTML file anyone can open in a browser, email, or keep beside the model as documentation.

## Workflow

1. **For a model saved as TMDL, run the script.** `python scripts/model_to_html.py <Name>.SemanticModel --out <Name>.model.html` reads the whole model folder (tables, columns, measures, relationships, roles, partitions) and writes the page described below. It prints the counts it found. Use it instead of writing the page by hand: it is tested, and it keeps data out of the page by construction.
2. **For OSI or Ossie YAML there is no script.** Read datasets, fields, relationships and metrics from the file and build the same page yourself. Parse the structure; do not pattern-match on the first few lines.
3. **If you build by hand, classify tables first.** A table on the many side of relationships is a fact; on the one side, a dimension. Mark the date table, disconnected tables and calculation groups. Put everything inline: markup, styles, script and the model as embedded JSON. No external libraries, fonts or network calls, so it opens offline and can be shared safely.
4. **Open the page and check it** against the counts the script printed: every table and relationship in the files appears, and the inactive and both-direction relationships look different from the rest. Counting the files yourself is the check; the page agreeing with itself is not.

## What the page must have

- **A diagram.** Facts in the middle, dimensions around them. Relationship lines labelled with cardinality, an arrow for filter direction, **dashed for inactive**, and visibly different for bidirectional or many-to-many, because those are what reviewers look for first.
- **Draggable tables,** so a reader can untangle a crowded layout.
- **A table card** on click: columns with types, hidden ones greyed, keys marked, descriptions shown.
- **A measure list** grouped by display folder, with search. Clicking a measure shows its expression, format and description, and highlights the tables it references on the diagram.
- **Search** across tables, columns and measures.
- **A summary strip:** counts of tables, columns, measures and relationships; how many measures lack descriptions; how many relationships are bidirectional or inactive.
- **Light and dark mode** following the reader's system setting.

## Rules

- **No data, ever.** The page shows structure only. If the files contain inline data (a small table typed into an expression), show that the table exists but not its rows. The script never writes a partition's source text to the page, which is where typed-in rows live, and it names the tables it treated this way. If you edit the page afterwards or build one by hand, hold to the same rule, and search the finished file for a value you know is in the rows.
- **Faithful, not flattering.** Draw what is there, including the messy parts. Do not hide hidden columns; grey them.
- **Do not editorialise on the page.** The summary strip states counts. Opinions about the design belong in your reply, not in the artefact.
- **Large models.** Past about forty tables, start with tables collapsed to their names and let the reader expand. Offer a filter to show one fact and its dimensions at a time.
- **Name the file** after the model and say in the footer which files it was generated from and when.

## In your reply

Give the file, then three or four observations a reviewer would want: the facts and their grain if evident, anything unusual in the relationships, and the description coverage. Keep it short; the page is the deliverable.

## Check before you finish

- The table and relationship counts on the page equal the counts in the files.
- Inactive and bidirectional relationships are visually distinct.
- The file opens with the network disconnected.
- No row-level data appears anywhere in it.
