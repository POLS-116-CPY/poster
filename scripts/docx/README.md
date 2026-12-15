# Word edition

`poster.docx` is an A4 document version of the print poster, rebuilt from `print/zenkai.html`:

```bash
python scripts/build_print.py
mkdir -p /tmp/docx
python scripts/docx/extract.py print/zenkai.html /tmp/docx/blocks.json          # text, tables, figure slots
node scripts/docx/figs.cjs "$PWD/print/zenkai.html" /tmp/docx > /tmp/docx/sizes.json   # figures to PNG (playwright)
node scripts/docx/build.cjs /tmp/docx/blocks.json /tmp/docx poster.docx          # docx (npm package docx)
python scripts/docx/fixbdr.py poster.docx                                         # border order the schema requires
```

Numbers come only from `print/zenkai.html`, which `verify_evidence.py` checks; the Word builder adds figure and table captions but no numbers.
